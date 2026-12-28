import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[1] / "plugins/catalog/skills/website-api-discovery"
sys.path.insert(0, str(SKILL / "scripts"))
import history


class HistoryTests(unittest.TestCase):
    def setUp(self):
        self.files = [SKILL / "references/demo" / (f + ".json") for f in ("before", "after")]
        self.old, self.new = [json.loads(p.read_bytes()) for p in self.files]

    def test_change_and_provenance(self):
        result = history.compare(self.old, self.new)
        self.assertEqual(result["status"], "preliminary")
        self.assertEqual(result["compared"], 3)
        self.assertEqual([row["pct"] for row in result["changes"]], ["10.00", "-5.00"])
        self.assertEqual(history.delta("32", "33"), ("1", "3.13"))
        self.assertEqual(history.delta("32", "31"), ("-1", "-3.13"))

    def test_drift(self):
        self.new["items"][0]["id"] = "D"
        result = history.compare(self.old, self.new)
        self.assertEqual(result["status"], "review")
        self.assertEqual(result["missing"], ["A"])
        self.assertEqual(result["added"], ["D"])
        self.assertFalse(result["changes"])
        self.assertEqual(result["compared"], 0)

    def test_block_invalid_input(self):
        for field, value in (("unit", "box"), ("basis", "different"), ("source", "elsewhere"),
                             ("at", self.old["at"]), ("at", "2026-03-01"), ("currency", "EUR"),
                             ("evidence", "unsure"), ("items", []), ("items", self.old["items"] * 2),
                             ("items", [{"id": "A", "price": "0"}])):
            with self.subTest(field=field), self.assertRaises(ValueError):
                history.compare(self.old, {**self.new, field: value})

    def test_cli_writes_new_file_only(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / "report.json"
            cmd = [sys.executable, "-B", str(SKILL / "scripts/history.py"), *self.files,
                   "--out", out]
            self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
            content = out.read_bytes()
            self.assertEqual(json.loads(content), history.compare(self.old, self.new))
            self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 2)
            self.assertEqual(content, out.read_bytes())
