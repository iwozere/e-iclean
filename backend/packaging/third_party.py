"""Write the licenses of everything in the Windows build into one file: third_party.py <Cargo.toml> <output>"""
import json
import subprocess
import sys
from collections.abc import Iterable
from importlib.metadata import Distribution, distributions
from pathlib import Path

_LINE = "=" * 78
_LICENSE_FILES = ("LICENSE", "LICENCE", "COPYING", "NOTICE")
_INTRO = """CableRoll is free software under the GNU General Public License, version 3 or later (see LICENSE.txt).
It contains the programs and libraries below, each under its own license.
Source code of CableRoll: https://github.com/CableRoll/cableroll

Python (Python Software Foundation License)
https://docs.python.org/3/license.html
"""


def _describe(name: str, version: str, kind: str, link: str, files: Iterable[Path]) -> str:
    """Return name, version, license and license texts of one library."""
    texts = [file.read_text(encoding="utf-8", errors="replace").strip() for file in files]
    return "\n\n".join([f"{name} {version}\nLicense: {kind}\n{link}".strip(), *texts])


def _python_package(package: Distribution) -> str:
    """Describe an installed Python package."""
    data = package.metadata
    kind = data.get("License-Expression") or (data.get("License") or "see below").strip().splitlines()[0]
    links = [link.split(",", 1)[-1].strip() for link in data.get_all("Project-URL") or []]
    files = [Path(str(package.locate_file(path))) for path in package.files or [] if ".dist-info" in str(path)]
    files = [file for file in files if file.name.upper().startswith(_LICENSE_FILES) and file.is_file()]
    return _describe(data["Name"], package.version, kind, data.get("Home-page") or (links or [""])[0], files)


def _rust_crates(manifest: str) -> list[str]:
    """Describe the Rust libraries that the app is built from."""
    output = subprocess.check_output(
        ["cargo", "metadata", "--format-version", "1", "--locked", "--manifest-path", manifest,
         "--filter-platform", "x86_64-pc-windows-msvc"]
    )
    crates = [crate for crate in json.loads(output)["packages"] if crate["source"]]
    return [
        _describe(
            crate["name"], crate["version"], crate["license"] or "see below", crate["repository"] or "",
            sorted(file for file in Path(crate["manifest_path"]).parent.iterdir()
                   if file.is_file() and file.name.upper().startswith(_LICENSE_FILES)),
        )
        for crate in sorted(crates, key=lambda crate: crate["name"])
    ]


def main() -> None:
    """Write the file."""
    packages = sorted(distributions(), key=lambda package: package.metadata["Name"].lower())
    parts = [_INTRO, *(_python_package(package) for package in packages), *_rust_crates(sys.argv[1])]
    Path(sys.argv[2]).write_text(f"\n\n{_LINE}\n\n".join(parts), encoding="utf-8")


if __name__ == "__main__":
    main()
