# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for the backend. Run build-backend.ps1 instead of using it directly.

One folder, not one file: a one-file program unpacks itself into the temp folder on every start.
"""
import os
import sys

BACKEND = os.path.dirname(SPECPATH)

# cryptography needs python3t.dll. The installer from python.org puts it in a folder that PyInstaller 6.22.3 does not
# search. Remove this with the next PyInstaller: https://github.com/pyinstaller/pyinstaller/issues/9562
_python3t = os.path.join(sys.base_prefix, "abi3t-compat", "python3t.dll")
binaries = [(_python3t, ".")] if os.path.isfile(_python3t) else []

a = Analysis(
    [os.path.join(BACKEND, "run.py")],
    pathex=[BACKEND],
    binaries=binaries,
    # Interactive shells and tests of the libraries, which the backend never starts.
    excludes=["IPython", "jedi", "matplotlib", "pytest", "tkinter", "xonsh"],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="cableroll-backend",
    console=True,  # it talks over stdin and stdout; the app hides the window
    upx=False,
    icon=os.path.join(BACKEND, "..", "src-tauri", "icons", "icon.ico"),
)
coll = COLLECT(exe, a.binaries, a.datas, upx=False, name="cableroll-backend")
