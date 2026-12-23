"""Pack Aman for a machine that never sees a network: one zip with everything it needs.

    python scripts/offline_kit.py --system windows --python 3.12

Unzip on the field machine and run start.bat or start.sh. Every package is checked against
its SHA-256 sum there, and installed into the kit's own folder without using the network.
"""

from __future__ import annotations

import argparse
import hashlib
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLATFORMS = {"windows": ["win_amd64"], "linux": ["manylinux2014_x86_64", "manylinux_2_28_x86_64"]}

SETUP = '''"""Check the kit, install it into its own folder, and open the planning room."""
import hashlib, subprocess, sys, venv
from pathlib import Path

HERE = Path(__file__).resolve().parent
WANT = "{python}"
if "%d.%d" % sys.version_info[:2] != WANT:
    sys.exit("This kit needs Python " + WANT + "; this is Python %d.%d." % sys.version_info[:2])
for line in (HERE / "SHA256SUMS").read_text().splitlines():
    total, name = line.split("  ", 1)
    if hashlib.sha256((HERE / name).read_bytes()).hexdigest() != total:
        sys.exit(name + " is damaged or has been changed. Do not use this kit.")
home = HERE / "installed"
run = home / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
if not (home / "ready").exists():
    print("Installing, once. Nothing is downloaded.", flush=True)
    venv.create(home, with_pip=True, clear=True)
    subprocess.check_call([str(run), "-m", "pip", "install", "--quiet", "--no-index",
                           "--find-links", str(HERE / "packages"), "aman-demining"])
    (home / "ready").write_text("yes")
sys.exit(subprocess.call([str(run), "-m", "aman.cli", *(sys.argv[1:] or ["serve"])]))
'''


def pip(*args: str) -> None:
    subprocess.check_call([sys.executable, "-m", "pip", *args, "--quiet"])  # noqa: S603


def build(system: str, python: str, out: Path) -> Path:
    name = f"aman-offline-{system}-py{python.replace('.', '')}"
    with tempfile.TemporaryDirectory() as tmp:
        kit = Path(tmp) / name
        packages = kit / "packages"
        packages.mkdir(parents=True)
        pip("wheel", "--no-deps", "--wheel-dir", str(packages), str(ROOT))
        tags = [x for p in PLATFORMS[system] for x in ("--platform", p)]
        pip(
            "download",
            "--only-binary=:all:",
            "--python-version",
            python,
            *tags,
            "--dest",
            str(packages),
            "numpy>=1.26",
            "scipy>=1.11",
        )
        (kit / "setup_kit.py").write_text(SETUP.replace("{python}", python), encoding="utf-8")
        if system == "windows":
            text = f'@echo off\r\ncd /d "%~dp0"\r\npy -{python} setup_kit.py %*\r\npause\r\n'
            (kit / "start.bat").write_bytes(text.encode())
        else:
            (kit / "start.sh").write_text(
                f'#!/bin/sh\ncd "$(dirname "$0")" && exec python{python} setup_kit.py "$@"\n'
            )
        shutil.copy(ROOT / "LICENSE", kit)
        shutil.copy(ROOT / "docs" / "safety.md", kit / "SAFETY.md")
        files = sorted(p for p in kit.rglob("*") if p.is_file())
        sums = [
            f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(kit).as_posix()}"
            for p in files
        ]
        (kit / "SHA256SUMS").write_text("\n".join(sums) + "\n", encoding="utf-8")
        out.mkdir(parents=True, exist_ok=True)
        target = out / f"{name}.zip"
        with zipfile.ZipFile(target, "w", zipfile.ZIP_STORED) as z:
            for p in sorted(kit.rglob("*")):
                if p.is_file():
                    z.write(p, Path(name) / p.relative_to(kit))
    return target


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("--system", choices=PLATFORMS, required=True)
    p.add_argument("--python", choices=["3.11", "3.12", "3.13"], default="3.12")
    p.add_argument("--out", type=Path, default=ROOT / "dist")
    a = p.parse_args()
    print(build(a.system, a.python, a.out))
