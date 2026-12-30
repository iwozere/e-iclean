"""The version is written in several files (AGENTS.md 1.3), which must agree."""
import json
import re
from pathlib import Path

_REPO = Path(__file__).resolve().parents[3]


def test_all_versions_match():
    version = json.loads((_REPO / "src-tauri" / "tauri.conf.json").read_text(encoding="utf-8"))["version"]
    cargo = (_REPO / "src-tauri" / "Cargo.toml").read_text(encoding="utf-8")
    script = (_REPO / "src" / "main.js").read_text(encoding="utf-8")
    page = (_REPO / "src" / "index.html").read_text(encoding="utf-8")
    assert re.findall(r'^version = "(.+)"', cargo, re.MULTILINE) == [version]
    assert re.findall(r'APP_VERSION = "(.+?)"', script) == [version]
    assert re.findall(r"\?v=([\d.]+)", page) == [version, version]
    assert re.findall(r"<footer>CableRoll v(.+?)</footer>", page) == [version]
