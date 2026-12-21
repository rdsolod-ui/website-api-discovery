"""Offline behavioral tests. Only synthetic inputs, including ZIP/XML fragments."""
import contextlib
import copy
import io
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[1] / "plugins/catalog/skills/website-api-discovery"
sys.path.insert(0, str(SKILL / "scripts"))
import catalog
import sources

DEMO = SKILL / "references" / "demo"
FILES = [DEMO / "page1.json", DEMO / "page2.json"]
RECIPE = DEMO / "recipe.json"
SCREEN = DEMO / "screen.json"


class CatalogChecks(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.spec = json.loads(RECIPE.read_text())
        self.screen = json.loads(SCREEN.read_text())
        net = patch.object(sources.socket, "getaddrinfo", side_effect=AssertionError("network"))
        net.start()
        self.addCleanup(net.stop)

    def changed(self, text):
        local = self.base / "input"
        local.write_text(text, encoding="utf-8")
        return [FILES[0], local]

    def invoke(self, *extra):
        output, error = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(error):
            code = catalog.main([str(RECIPE), *map(str, extra)])
        return code, output.getvalue(), error.getvalue()

    def test_plugin_has_standalone_license(self):
        plugin = SKILL.parents[1]
        manifest = json.loads((plugin / ".claude-plugin/plugin.json").read_bytes())
        self.assertEqual(manifest["license"], "MIT")
        self.assertEqual((plugin / "LICENSE").read_bytes(), (SKILL / "LICENSE").read_bytes())

    def test_offline_demo(self):
        got = catalog.compare(self.spec, FILES, screen=self.screen)
        self.assertEqual(got["status"], "matched")
        self.assertEqual([p["rows"] for p in got["pages"]], [2, 1])
        self.assertEqual([x["price"] for x in got["items"]], ["9.5", "12", "15.25"])

    def test_candidate_and_delta(self):
        before = catalog.compare(self.spec, FILES, screen=self.screen)
        new = self.changed('{"items":[{"sku":"C-30","price":"16.10","unrelated":"omit-me"}]}')
        result = catalog.compare(self.spec, new, previous=before)
        self.assertNotIn("omit-me", str(result))
        self.assertEqual(result["status"], "candidate")
        self.assertEqual(result["changes"], [{"id": "C-30", "before": "15.25", "after": "16.1"}])
        with self.assertRaisesRegex(sources.Stop, "incompatible_baseline"):
            catalog.compare(self.spec, new, previous=result)
        with self.assertRaisesRegex(sources.Stop, "incompatible_baseline"):
            catalog.compare(dict(self.spec, unit="box"), new, previous=before)

    def test_half_up_requires_explicit_opt_in_and_keeps_precision(self):
        screen = copy.deepcopy(self.screen)
        screen[0]["price"] = "10"
        screen[2]["price"] = "15"
        with self.assertRaisesRegex(sources.Stop, "price_mismatch_at_positions:1,3"):
            catalog.compare(self.spec, FILES, screen=screen)
        report = catalog.compare(self.spec, FILES, screen=screen, display_decimals=0)
        self.assertEqual(report["status"], "display_match")
        self.assertEqual(len(report["rounded"]), 2)
        self.assertEqual(report["items"][0]["price"], "9.5")
        screen[0]["price"] = "9"
        with self.assertRaisesRegex(sources.Stop, "price_mismatch"):
            catalog.compare(self.spec, FILES, screen=screen, display_decimals=0)

    def test_failed_run_cannot_replace_prior_output(self):
        out = self.base / "run"
        args = ["--input", FILES[0], "--input", FILES[1], "--screen", SCREEN, "--out", out]
        self.assertEqual(self.invoke(*args)[0], 0)
        before = {p.name: p.read_bytes() for p in out.iterdir()}
        self.assertEqual(set(before), {"items.csv", "report.json"})
        self.assertIn("choose_new_output", self.invoke(*args)[2])
        self.assertEqual(before, {p.name: p.read_bytes() for p in out.iterdir()})
        bad = self.changed('{"items":[{"sku":"C-30","price":99}]}')
        new = self.base / "next"
        result = self.invoke("--input", bad[0], "--input", bad[1], "--screen", SCREEN, "--out", new)
        self.assertEqual(result[0], 2)
        self.assertFalse(new.exists())

    def test_no_partial_or_duplicate_screen(self):
        for rows in [self.screen[:2], self.screen + self.screen[:1], []]:
            with self.subTest(rows=rows), self.assertRaises(sources.Stop):
                catalog.compare(self.spec, FILES, screen=rows)

    def test_bad_pages_and_keys(self):
        for body, reason in [
            ('{"items":[]}', "empty_page"),
            ('{"items":[{"sku":"A-10","price":12}]}', "duplicate_selected_id"),
            ('{"items":[{"sku":"other","price":16}]}', "missing_ids"),
            ('{"items":[{"sku":"C-30","Price":15}]}', "columns_changed"),
            ('{"items":[],"items":[]}', "duplicate_json_key"),
            ('{"rows":[]}', "json_path_changed"),
        ]:
            with self.subTest(body=body), self.assertRaisesRegex(sources.Stop, reason):
                catalog.compare(self.spec, self.changed(body))
        with self.assertRaisesRegex(sources.Stop, "repeated_page"):
            catalog.compare(self.spec, [FILES[0], FILES[0]])
        with self.assertRaisesRegex(sources.Stop, "page_count"):
            catalog.compare(self.spec, FILES[:1])

    def test_price_rules(self):
        for value in ("", "from 12", "NaN", "-3", "0", "12,00", True, None, "1.00001"):
            with self.subTest(value=value), self.assertRaises(sources.Stop):
                catalog.amount(value)

    def test_diagnostics_omit_source_values(self):
        private = self.changed('{"items":[{"sku":"C-30","price":"private-marker"}]}')
        code, out, err = self.invoke("--input", private[0], "--input", private[1])
        self.assertEqual((code, out), (2, ""))
        self.assertNotIn("private-marker", err)

    def test_recipe_closed_schema(self):
        for kwargs in [dict(token="forbidden"), dict(ids=["=formula"]), dict(unit="+tax"),
                       dict(ids=["A", "A"]), dict(id="sessionId"), dict(paths=["/a"] * 11)]:
            with self.subTest(kwargs=kwargs), self.assertRaises(sources.Stop):
                catalog.validate(dict(self.spec, **kwargs))

    def test_destination_guards(self):
        for host in ["localhost", "127.0.0.1", "user@example.org", "[::1]", "example.org:8443"]:
            with self.subTest(host=host), self.assertRaises(sources.Stop):
                sources.validate_host(host)
        for path in ["//example.org/a", "/../x", "/%2e", "/a?secret=x",
                     "/a?page=foo", "/a?page=1&page=2", "/a#x", "/a\\b"]:
            with self.subTest(path=path), self.assertRaises(sources.Stop):
                sources.validate_path(path)
        with self.assertRaisesRegex(sources.Stop, "host_not_confirmed"):
            sources.download("example.org", "/a", "json", "other.example")

    def test_dns_rejects_any_non_public_answer(self):
        for addr in ["127.0.0.1", "fd00::1", "169.254.169.254", "::ffff:127.0.0.1",
                     "224.0.0.1", "10.1.1.1", "64:ff9b::7f00:1"]:
            answer = [(0, 0, 0, "", (ip, 443)) for ip in ["1.1.1.1", addr]]
            with patch.object(sources.socket, "getaddrinfo", return_value=answer), self.assertRaises(sources.Stop):
                sources.public_ip("example.org")

    def test_anonymous_get_pinned_address(self):
        with patch.object(sources, "public_ip", return_value="1.1.1.1"), \
                patch.object(sources.socket, "create_connection") as connect, \
                patch.object(sources.ssl, "create_default_context") as tls:
            connect.return_value.getpeername.return_value = ("1.1.1.1", 443)
            conn = sources.PublicHTTPS("example.org", context=tls.return_value)
            conn.connect()
            self.assertEqual(connect.call_args.args[0], ("1.1.1.1", 443))
            self.assertEqual(tls.return_value.wrap_socket.call_args.kwargs["server_hostname"], "example.org")

    def test_redirects_and_blocks_stop_once(self):
        for code in (301, 302, 401, 403, 429, 500):
            with patch.object(sources, "PublicHTTPS") as https, self.assertRaises(sources.Stop):
                conn = https.return_value
                conn.getresponse.return_value.status = code
                sources.download("example.org", "/products", "json", "example.org")
            self.assertEqual(conn.request.call_count, 1)
            self.assertEqual(conn.request.call_args.args, ("GET", "/products"))
            self.assertEqual(set(conn.request.call_args.kwargs["headers"]), {"User-Agent", "Accept"})
            conn.close.assert_called_once()

    def test_utf8_csv_and_stable_id(self):
        spec = dict(self.spec, format="csv", ids=["001"], paths=["/a.csv"])
        del spec["rows"]
        csvfile = self.changed("\ufeffsku,price,description\n001,12.50,Деталь\n")[1]
        self.assertEqual(catalog.compare(spec, [csvfile])["items"], [{"id": "001", "price": "12.5"}])

    def test_sheet_header_guard_and_formula_refusal(self):
        def pack(price, header="Price"):
            doc = ('<worksheet><sheetData><row r="1"><c r="A1" t="inlineStr"><is><t>SKU</t></is></c>'
                   f'<c r="B1" t="inlineStr"><is><t>{header}</t></is></c></row>'
                   f'<row r="2"><c r="A2"><v>31</v></c><c r="B2">{price}</c></row></sheetData></worksheet>')
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w") as z:
                z.writestr("xl/worksheets/sheet1.xml", doc)
            return buf.getvalue()

        spec = {"sheet": 1, "header_row": 1, "headers": {"A": "SKU", "B": "Price"}}
        self.assertEqual(list(sources.workbook_rows(pack("<v>14</v>"), spec)), [{"A":"31","B":"14"}])
        for raw in [pack("<f>1+1</f><v>2</v>"), pack("<v>1</v>", "Quantity"), pack("<!---->")]:
            with self.assertRaises(sources.Stop):
                list(sources.workbook_rows(raw, spec))


if __name__ == "__main__":
    unittest.main()
