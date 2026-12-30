"""Reading the USB setting from powercfg, which prints in the language of Windows."""
import pytest

from app.ipc import handlers  # noqa: F401  (registers settings.set)
from app.ipc.dispatcher import dispatch
from app.services import usb_power
from app.services.usb_power import _parse_current_values

_ENGLISH = b"""  Possible Setting Index: 001\r
    Current AC Power Setting Index: 0x00000001\r
    Current DC Power Setting Index: 0x00000000\r
"""
_GERMAN = """  Index der möglichen Einstellung: 001\r
    Index der aktuellen Wechselstromeinstellung für Geräte: 0x00000001\r
    Index der aktuellen Gleichstromeinstellung für Geräte: 0x00000000\r
""".encode("cp850")


@pytest.mark.parametrize("output", [_ENGLISH, _GERMAN])
def test_reads_values_in_any_language(output):
    assert _parse_current_values(output) == ("1", "0")


def test_unexpected_output_is_an_error():
    with pytest.raises(OSError):
        _parse_current_values(b"Invalid Parameters\r\n")


@pytest.fixture
def windows(monkeypatch):
    """A stand-in for the Windows setting, which starts as enabled."""
    values = {"AC": "1", "DC": "1"}
    monkeypatch.setattr(usb_power, "_previous_ac_value", None)
    monkeypatch.setattr(usb_power, "_previous_dc_value", None)
    monkeypatch.setattr(usb_power, "_query_current_values", lambda: (values["AC"], values["DC"]))
    monkeypatch.setattr(usb_power, "_set_value", values.__setitem__)
    monkeypatch.setattr(usb_power, "_apply", lambda: None)
    return values


def test_nothing_changes_without_consent(windows):
    usb_power.apply_usb_consent()
    assert windows == {"AC": "1", "DC": "1"}


async def test_consent_applies_at_once_and_can_be_withdrawn(windows):
    for _ in range(2):  # Agreeing twice must not lose the original values.
        await dispatch("settings.set", {"values": {usb_power.USB_CONSENT_KEY: "yes"}})
        assert windows == {"AC": "0", "DC": "0"}
    await dispatch("settings.set", {"values": {usb_power.USB_CONSENT_KEY: "no"}})
    assert windows == {"AC": "1", "DC": "1"}
