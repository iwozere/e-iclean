"""Where the data goes, with and without a Microsoft Store package."""
import os
from pathlib import Path

import pytest

from app.utils import app_dirs


def test_no_store_package_when_run_from_source():
    assert app_dirs.store_package() is None


def test_data_dir_is_appdata_outside_the_store(monkeypatch):
    monkeypatch.setenv("APPDATA", "roaming")
    monkeypatch.setattr(app_dirs, "store_package", lambda: None)
    assert app_dirs.default_data_dir() == Path("roaming") / "CableRoll"


def test_data_dir_is_package_folder_in_the_store(monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", "local")
    monkeypatch.setattr(app_dirs, "store_package", lambda: "CableRoll_abc")
    assert app_dirs.default_data_dir() == Path("local") / "Packages" / "CableRoll_abc" / "LocalState"


@pytest.fixture
def appdata(tmp_path, monkeypatch):
    """An %APPDATA% with the data of an E-iClean installation."""
    monkeypatch.setenv("APPDATA", str(tmp_path))
    # Set first, so that monkeypatch also removes what the code sets.
    for name in ("CABLEROLL_APP_DATA_DIR", "CABLEROLL_LOG_DIR"):
        monkeypatch.setenv(name, "")
        monkeypatch.delenv(name)
    (tmp_path / "EiClean").mkdir()
    (tmp_path / "EiClean" / "state.db").write_text("history")
    return tmp_path


def test_former_data_is_moved(appdata):
    app_dirs.move_former_data()
    assert (appdata / "CableRoll" / "state.db").read_text() == "history"
    assert not (appdata / "EiClean").exists()


def test_existing_data_is_not_replaced(appdata):
    (appdata / "CableRoll").mkdir()
    app_dirs.move_former_data()
    assert (appdata / "EiClean" / "state.db").exists()


def test_former_folder_is_used_while_it_cannot_be_moved(appdata, monkeypatch):
    def refuse(*_args):
        raise PermissionError

    monkeypatch.setattr(Path, "rename", refuse)
    app_dirs.move_former_data()
    assert os.environ["CABLEROLL_APP_DATA_DIR"] == str(appdata / "EiClean")
    assert os.environ["CABLEROLL_LOG_DIR"] == str(appdata / "EiClean" / "logs")


def test_store_app_leaves_former_data_alone(appdata, monkeypatch):
    monkeypatch.setattr(app_dirs, "store_package", lambda: "CableRoll_abc")
    app_dirs.move_former_data()
    assert (appdata / "EiClean" / "state.db").exists()
