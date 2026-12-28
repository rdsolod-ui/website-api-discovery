"""Build deterministic archives from an explicitly listed set of files."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile, ZipInfo, ZIP_STORED

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins" / "catalog"
NAME = "website-api-discovery"
SKILL = PLUGIN / "skills" / NAME
VERSION = json.loads((PLUGIN / ".claude-plugin/plugin.json").read_bytes())["version"]
SKILL_FILES = [
    "SKILL.md", "agents/openai.yaml", "LICENSE", "references/guide.md",
    "scripts/catalog.py", "scripts/sources.py", "scripts/watch.cjs", "scripts/history.py",
    "references/monitoring.md", "references/demo/before.json", "references/demo/after.json",
    *["references/demo/" + name + ".json" for name in ("recipe", "screen", "page1", "page2")],
]


def pack(target, files):
    with ZipFile(target, "x", compression=ZIP_STORED) as archive:
        for name, data in sorted(files.items()):
            info = ZipInfo(name, (2026, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data)
    with ZipFile(target) as archive:
        assert archive.testzip() is None and set(archive.namelist()) == set(files)
        assert all(archive.read(n) == content for n, content in files.items())


def build(dest):
    dest.mkdir(parents=True, exist_ok=False)
    src = {n: (SKILL / n).read_bytes() for n in SKILL_FILES}
    assert src["LICENSE"] == (ROOT / "LICENSE").read_bytes()
    pack(dest / f"{NAME}-{VERSION}.zip", {NAME + "/" + n: data for n, data in src.items()})
    plugin = {f"skills/{NAME}/{n}": data for n, data in src.items()}
    for path in (".claude-plugin/plugin.json", ".claude-plugin/icon.png", "README.md", "LICENSE"):
        plugin[path] = (PLUGIN / path).read_bytes()
    pack(dest / f"catalog-check-{VERSION}.zip", plugin)
    pack(dest / f"catalog-{VERSION}.pyz", {"__main__.py": src["scripts/catalog.py"],
                                           "sources.py": src["scripts/sources.py"],
                                           "LICENSE": src["LICENSE"]})
    sums = [f"{sha256(p.read_bytes()).hexdigest()}  {p.name}\n" for p in sorted(dest.iterdir())]
    (dest / "SHA256SUMS").write_bytes("".join(sums).encode("ascii"))
    print("".join(sums), end="")


if __name__ == "__main__":
    build(Path(sys.argv[1]))
