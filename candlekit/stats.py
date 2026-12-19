"""Bus error counters and load.

Some gs_usb firmware STALLs the error-counter request. That is not a
fatal condition, so it degrades to ``StatsUnavailable`` and callers fall
back to counting frames themselves.
"""

from __future__ import annotations

import struct
from typing import Tuple

import usb.core

BREQ_BERR = 3
REQTYPE_IN = 0xC1


class StatsUnavailable(RuntimeError):
    """The adapter firmware does not answer the error-counter request."""


def _channel(bus) -> int:
    """Best-effort channel index for the ``wIndex`` field."""

    value = getattr(bus, "channel_info", 0)
    if isinstance(value, int):
        return value
    return getattr(bus, "channel", 0) or 0


def error_counters(bus) -> Tuple[int, int]:
    """Return ``(rx_errors, tx_errors)`` for the adapter behind ``bus``."""

    device = getattr(getattr(bus, "gs_usb", None), "gs_usb", None)
    if device is None:
        raise StatsUnavailable("bus is not a gs_usb bus")
    try:
        raw = device.ctrl_transfer(REQTYPE_IN, BREQ_BERR, 0, _channel(bus), 4)
    except usb.core.USBError as exc:
        raise StatsUnavailable("error counters unavailable: %s" % exc) from exc
    if len(raw) < 2:
        raise StatsUnavailable("short error-counter reply")
    rxerr, txerr = struct.unpack("<BB", bytes(raw[:2]))
    return rxerr, txerr


def bus_load(bits_per_second: float, bitrate: int) -> float:
    """Return load as a fraction of ``bitrate``."""

    if bitrate <= 0:
        raise ValueError("bitrate must be positive")
    return bits_per_second / bitrate


def frame_bits(payload_len: int) -> int:
    """Bits on the wire for a standard frame with ``payload_len`` bytes."""

    return 47 + 8 * payload_len
