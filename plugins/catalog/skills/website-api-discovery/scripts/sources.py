"""Anonymous, bounded reads of reviewed public product feeds. Python 3.11+."""
import csv
import hashlib
import http.client
import io
import ipaddress
import json
import re
import socket
import ssl
import time
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

MAX_BYTES = 5_000_000
MAX_ROWS = 50_000
FORMATS = {
    "json": {"application/json"},
    "csv": {"text/csv", "text/plain"},
    "xlsx": {"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"},
}


class Stop(ValueError):
    """A fixed reason safe to print without dumping source data."""


def check(condition, code):
    if not condition:
        raise Stop(code)


def bounded_read(path, limit=MAX_BYTES):
    check(Path(path).is_file(), "input_not_file")
    with Path(path).open("rb") as source:
        raw = source.read(limit + 1)
    check(len(raw) <= limit, "file_too_large")
    return raw


def parse_json(raw):
    def unique(pairs):
        out = dict(pairs)
        check(len(out) == len(pairs), "duplicate_json_key")
        return out

    def bad_number(_):
        raise Stop("nonfinite_number")

    return json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique,
                      parse_float=str, parse_constant=bad_number)


def validate_host(host):
    check(isinstance(host, str) and len(host) <= 253, "bad_host")
    labels = host.split(".")
    check(len(labels) > 1 and re.fullmatch("[a-z]{2,63}", labels[-1]), "bad_host")
    check(all(re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", x)
              for x in labels), "bad_host")


def validate_path(path):
    # No arbitrary query values, fragments, escapes, absolute URLs or dot segments.
    check(isinstance(path, str) and 1 < len(path) <= 256, "bad_path")
    route, mark, query = path.partition("?")
    check(re.fullmatch(r"/[a-zA-Z0-9._/-]+", route)
          and "//" not in route and not any(x.startswith(".") for x in route.split("/")),
          "bad_path")
    if mark:
        params = query.split("&")
        check(len(params) <= 3 and all(re.fullmatch(
            r"(page|limit|offset|per_page|size)=[0-9]{1,6}", p) for p in params)
            and len({p.split("=")[0] for p in params}) == len(params), "bad_query")


def public_ip(host):
    validate_host(host)
    results = socket.getaddrinfo(host + ".", 443, type=socket.SOCK_STREAM)
    addresses = [ipaddress.ip_address(r[4][0]) for r in results]
    check(addresses and all(
        a.is_global and not (a.is_multicast or a.is_reserved or a.is_loopback
                             or a.is_link_local or a.is_unspecified or a.is_private)
        and (a.version == 4 or not (a.ipv4_mapped or a.sixtofour or a.teredo
                                    or a in ipaddress.ip_network("64:ff9b::/96")))
        for a in addresses), "non_public_destination")
    return str(next((a for a in addresses if a.version == 4), addresses[0]))


class PublicHTTPS(http.client.HTTPSConnection):
    def connect(self):
        # Pin the validated IP while keeping the original Host, SNI and certificate check.
        address = public_ip(self.host)
        raw = socket.create_connection((address, 443), timeout=self.timeout)
        try:
            check(raw.getpeername()[0] == address, "peer_changed")
            self.sock = self._context.wrap_socket(raw, server_hostname=self.host)
        except BaseException:
            raw.close()
            raise


def download(host, path, fmt, allow_host):
    check(host == allow_host, "host_not_confirmed")
    validate_host(host)
    validate_path(path)
    conn = PublicHTTPS(host, timeout=12, context=ssl.create_default_context())
    try:
        conn.request("GET", path, headers={"User-Agent": "WebsiteAPIDiscovery/1.0",
                                           "Accept": ", ".join(sorted(FORMATS[fmt]))})
        response = conn.getresponse()
        check(response.status == 200, "http_" + str(response.status))
        check(response.getheader("Content-Encoding", "identity").lower() == "identity",
              "unexpected_encoding")
        check(response.getheader("Content-Type", "").split(";")[0].strip().lower()
              in FORMATS[fmt], "unexpected_content_type")
        length = response.getheader("Content-Length")
        if length is not None:
            check(0 < int(length) <= MAX_BYTES, "invalid_size")
        body = response.read(MAX_BYTES + 1)
        check(0 < len(body) <= MAX_BYTES and (length is None or len(body) == int(length)),
              "incomplete_or_oversize")
        return body
    finally:
        conn.close()


def workbook_rows(raw, spec):
    """Read literal values on an explicit OOXML worksheet. Never evaluate formulas."""
    with zipfile.ZipFile(io.BytesIO(raw)) as book:
        names = book.namelist()
        check(len(names) == len(set(names)) <= 300 and
              sum(f.file_size for f in book.infolist()) <= 40_000_000, "unsafe_zip")
        check(not any("vbaproject" in n.lower() for n in names), "macro_workbook")

        def xml(part):
            data = book.read("xl/" + part + ".xml")
            check(len(data) <= 20_000_000 and b"<!" not in data and b"\x00" not in data,
                  "unsupported_xml")
            return ET.fromstring(data.decode("utf-8-sig"))

        shared = []
        if "xl/sharedStrings.xml" in names:
            shared = ["".join(t.text or "" for t in si.findall(".//{*}t"))
                      for si in xml("sharedStrings").findall("{*}si")]
        sheet = xml("worksheets/sheet" + str(spec["sheet"]))
        columns = spec["headers"]
        header_seen = False
        last_row = 0
        for row in sheet.findall("./{*}sheetData/{*}row"):
            index = int(row.attrib["r"])
            check(last_row < index <= MAX_ROWS + 100, "row_order")
            last_row = index
            if index < spec["header_row"]:
                continue
            result = {}
            for cell in row.findall("{*}c"):
                match = re.fullmatch(r"([A-Z]{1,3})([0-9]+)", cell.attrib["r"])
                check(match and int(match[2]) == index, "cell_address")
                col = match[1]
                if col not in columns:
                    continue
                check(col not in result, "duplicate_cell")
                check(cell.find("{*}f") is None, "formula_cell")
                kind = cell.get("t", "n")
                check(kind in {"s", "n", "inlineStr", "str"}, "unsupported_cell")
                value = cell.findtext("{*}v", "")
                if kind == "s":
                    check(value.isdecimal() and int(value) < len(shared), "bad_shared_string")
                    value = shared[int(value)]
                elif kind == "inlineStr":
                    value = "".join(t.text or "" for t in cell.findall(".//{*}t"))
                result[col] = value
            if index == spec["header_row"]:
                check(result == columns, "xlsx_header_changed")
                header_seen = True
            elif any(result.values()):
                check(header_seen, "xlsx_header_missing")
                yield result
        check(header_seen, "xlsx_header_missing")


def read_rows(raw, spec):
    if spec["format"] == "xlsx":
        yield from workbook_rows(raw, spec)
    elif spec["format"] == "csv":
        reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
        check(reader.fieldnames and len(set(reader.fieldnames)) == len(reader.fieldnames)
              and None not in reader.fieldnames, "bad_csv_header")
        for row in reader:
            check(None not in row and None not in row.values(), "bad_csv_row")
            yield row
    else:
        data = parse_json(raw)
        for key in spec["rows"]:
            check(type(data) is dict and key in data, "json_path_changed")
            data = data[key]
        check(type(data) is list, "expected_array")
        yield from data


def load_pages(spec, inputs, host):
    check(bool(inputs) != bool(host), "choose_one_source")
    if inputs:
        check(len(inputs) == len(spec["paths"]), "page_count")
    seen = set()
    total = 0
    for i, path in enumerate(spec["paths"]):
        if host and i:
            time.sleep(1)
        raw = bounded_read(inputs[i]) if inputs else download(spec["host"], path, spec["format"], host)
        total += len(raw)
        check(total <= 10_000_000, "batch_too_large")
        # A repeated page can make a truncated feed look complete.
        checksum = hashlib.sha256(raw).hexdigest()
        check(checksum not in seen, "repeated_page")
        seen.add(checksum)
        yield checksum, read_rows(raw, spec)
