"""The per-user data folder, for the installed app and for the Microsoft Store version."""
import ctypes
import os
import sys
from pathlib import Path

_APP_FOLDER = "CableRoll"
# The app was called E-iClean up to version 1.0.1.
_FORMER_APP_FOLDER = "EiClean"
_DATA_DIR_VARIABLE = "CABLEROLL_APP_DATA_DIR"
_LOG_DIR_VARIABLE = "CABLEROLL_LOG_DIR"
_MAX_NAME_LENGTH = 256


def store_package() -> str | None:
    """Return the family name of the Microsoft Store package this process belongs to, or None outside of one."""
    if sys.platform != "win32":
        return None
    length = ctypes.c_uint32(_MAX_NAME_LENGTH)
    name = ctypes.create_unicode_buffer(_MAX_NAME_LENGTH)
    failed = ctypes.WinDLL("kernel32").GetCurrentPackageFamilyName(ctypes.byref(length), name)
    return None if failed else name.value


def default_data_dir() -> Path:
    """
    Return the folder for the database and the logs.

    Windows silently redirects what a Store app writes to %APPDATA%, so paths there would be wrong for the user and
    could show the files of a separately installed CableRoll. The package's own folder is not redirected.
    """
    package = store_package()
    if package:
        return Path(os.environ["LOCALAPPDATA"]) / "Packages" / package / "LocalState"
    return Path(os.environ.get("APPDATA", ".")) / _APP_FOLDER


def move_former_data() -> None:
    """
    Move the database and the logs from the folder of the app's former name, so that the transfer history is kept.

    Must run before the settings and the logger are loaded, because they use the folder. If it cannot be moved, for
    example because the old app is still running, this start uses the old folder and the next one tries again.
    """
    # The Store app has never had the former name, and must not take the data of another installation.
    if store_package() or os.environ.get(_DATA_DIR_VARIABLE):
        return
    current = default_data_dir()
    former = current.with_name(_FORMER_APP_FOLDER)
    if current.exists() or not former.is_dir():
        return
    try:
        former.rename(current)
    except OSError:
        os.environ[_DATA_DIR_VARIABLE] = str(former)
        os.environ.setdefault(_LOG_DIR_VARIABLE, str(former / "logs"))
