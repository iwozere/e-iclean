# Building the Windows app

End users have no Python, so PyInstaller freezes the backend into a folder with an exe, which the Tauri shell starts
over stdio (`docs/ipc_protocol.md`). All scripts run from the repository root and need Python 3.15 and Rust:

| Script | Result |
|---|---|
| `./build-backend.ps1` | `build\cableroll-backend\` and `build\THIRD-PARTY.txt` (licenses of all parts) |
| `./build-installer.ps1` | `dist\installer\CableRoll-Setup-x.y.z.exe` (NSIS, per user, no admin rights) |
| `./build-store.ps1` | `dist\store\CableRoll-x.y.z.msix`, see `docs/microsoft-store.md` |

The last two also build the backend. `-SkipBackend` uses the existing one.

## Release

1. Set the version (AGENTS.md 1.3). `test_versions.py` checks that it is the same everywhere.
2. Push a tag such as `v1.0.0`. `.github/workflows/installer.yml` builds the installer, installs, starts and uninstalls
   it, and creates a **draft** release.
3. Try the installer from the draft with a real iPhone, then publish the draft.

The installer is not signed, so Windows SmartScreen warns about an unknown publisher. The Store version has no such warning.

## How it fits together

- `backend/packaging/cableroll-backend.spec` builds one folder instead of one file. A one-file program unpacks itself into
  the temp folder on every start, and leaves the files there if it is killed.
- It is a console program, because it talks over stdin and stdout. The shell hides the window (`sidecar.rs`).
- `src-tauri/tauri.bundle.conf.json` adds the backend to the installer. It is separate from `tauri.conf.json`, so that
  `cargo tauri dev`, clippy and tests work without a frozen backend.
- `sidecar.rs` starts `cableroll-backend\cableroll-backend.exe` next to `CableRoll.exe`. In development it starts
  `backend/.venv/Scripts/python.exe backend/run.py` instead.
- When the app closes, it closes the backend's stdin and waits up to 5 seconds. Killing the backend right away would leave
  the USB selective suspend setting of Windows changed.
- `python3t.dll` is added by hand: on Python 3.15 `cryptography` needs it, and PyInstaller 6.22.3 does not find it in the
  Python from python.org ([issue](https://github.com/pyinstaller/pyinstaller/issues/9562)).

## Testing

`backend/packaging/test-installer.ps1` installs the newest installer into a temporary folder, starts and closes the app,
and uninstalls it. It refuses to run where CableRoll is installed. There, test a folder:
`-Folder src-tauri\target\release` or `-Folder dist\store\package`.

To talk to the frozen backend directly, use Python's `subprocess.Popen` with stdin kept open. Pipes from Git Bash lose the
output, and .NET's `Process.StandardInput` adds a byte order mark that the backend cannot read.

## Not tested yet

Pairing, transferring and deleting with a real iPhone were only done in development mode, not with the frozen backend.
