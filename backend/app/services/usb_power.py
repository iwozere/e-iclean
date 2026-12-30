"""Mitigate Windows USB selective suspend during transfers (spec §5.4).

Uses `powercfg` (bundled with every Windows install) rather than calling the Power
Management APIs directly - matches the "powercfg equivalent" phrasing in the spec,
with no extra native dependency. Falls back to a logged no-op if `powercfg` isn't
available (e.g. local dev on a non-Windows machine) rather than failing the transfer.

NOTE: powercfg has no "get value" switch - `/Q` (query) is the only way to read a
setting, and its output must be parsed. This was confirmed by running the previous
(wrong) `-getacvalueindex`/`-getdcvalueindex` flags against a real Windows install and
observing "Invalid Parameters" - powercfg only supports /SetAcValueIndex and
/SetDcValueIndex for writing, there is no matching Get switch.

This changes a Windows setting, so it only happens with the user's consent (Microsoft Store policy 10.2.8).
"""
import re
import subprocess

from app.services.settings_service import get_setting
from app.utils.logger import setup_logger

_logger = setup_logger(__name__)

_USB_SELECTIVE_SUSPEND_SUBGROUP = "2a737441-1930-4402-8d77-b2bebba308a3"
_USB_SELECTIVE_SUSPEND_SETTING = "48e6b7a6-50f5-4782-a5d4-53bb8f07e226"

# Setting that holds the user's answer: "yes", "no", or missing if they have not been asked.
USB_CONSENT_KEY = "usb_power_saving_off"

_previous_ac_value: str | None = None
_previous_dc_value: str | None = None


def apply_usb_consent() -> None:
    """Turn USB selective suspend off if the user agreed to it, and otherwise back to what it was."""
    if get_setting(USB_CONSENT_KEY) == "yes":
        disable_usb_selective_suspend()
    else:
        restore_usb_selective_suspend()


def disable_usb_selective_suspend() -> None:
    """Disable USB selective suspend for the active power scheme, remembering the
    previous values so `restore_usb_selective_suspend` can put them back. No-op if it is disabled already."""
    global _previous_ac_value, _previous_dc_value
    if _previous_ac_value is not None:
        return
    try:
        _previous_ac_value, _previous_dc_value = _query_current_values()
        _set_value("AC", "0")
        _set_value("DC", "0")
        _apply()
        _logger.info("usb_power: selective suspend disabled for this session")
    except (OSError, subprocess.SubprocessError):
        _logger.warning("usb_power: could not toggle USB selective suspend (powercfg unavailable?)")


def restore_usb_selective_suspend() -> None:
    """Restore whatever USB selective suspend setting was in effect before
    `disable_usb_selective_suspend()` was called. No-op if that was never called."""
    global _previous_ac_value, _previous_dc_value
    if _previous_ac_value is None or _previous_dc_value is None:
        return
    try:
        _set_value("AC", _previous_ac_value)
        _set_value("DC", _previous_dc_value)
        _apply()
        _previous_ac_value = _previous_dc_value = None
        _logger.info("usb_power: selective suspend setting restored")
    except (OSError, subprocess.SubprocessError):
        _logger.warning("usb_power: could not restore USB selective suspend setting")


def _query_current_values() -> tuple[str, str]:
    out = subprocess.check_output(
        ["powercfg", "/Q", "SCHEME_CURRENT", _USB_SELECTIVE_SUSPEND_SUBGROUP, _USB_SELECTIVE_SUSPEND_SETTING],
    )
    return _parse_current_values(out)


def _parse_current_values(powercfg_output: bytes) -> tuple[str, str]:
    """
    Return the AC and the DC value from the output of `powercfg /Q`.

    The labels are in the language of Windows and in its old encoding, not UTF-8, so only the numbers are used: the
    current AC and DC values are the only hexadecimal ones, in this order.
    """
    values = re.findall(rb":\s*0x([0-9A-Fa-f]+)\s*$", powercfg_output, re.MULTILINE)
    if len(values) != 2:
        raise OSError("could not parse the current values from powercfg output")
    return str(int(values[0], 16)), str(int(values[1], 16))


def _set_value(mode: str, value: str) -> None:
    flag = "/SETACVALUEINDEX" if mode == "AC" else "/SETDCVALUEINDEX"
    subprocess.check_call(
        ["powercfg", flag, "SCHEME_CURRENT", _USB_SELECTIVE_SUSPEND_SUBGROUP, _USB_SELECTIVE_SUSPEND_SETTING, value]
    )


def _apply() -> None:
    subprocess.check_call(["powercfg", "/S", "SCHEME_CURRENT"])
