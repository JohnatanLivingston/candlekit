"""Adapter discovery and opening.

Adapters are addressed by serial. USB bus addresses shift on every
replug, so index-based selection breaks the moment anything is
reconnected.

libusb has to be made discoverable *before* pyusb imports a backend,
hence the bootstrap call sitting between the imports.
"""

from __future__ import annotations

import dataclasses
import os
from typing import List, Optional


def _bootstrap_libusb() -> None:
    """Make a libusb DLL discoverable before pyusb looks for a backend."""

    candidates = []
    try:
        import libusb_package

        candidates.append(os.path.dirname(libusb_package.__file__))
    except ImportError:
        pass

    here = os.path.dirname(os.path.abspath(__file__))
    candidates.extend([os.getcwd(), here, os.path.dirname(here)])

    for path in candidates:
        if not os.path.isdir(path):
            continue
        if hasattr(os, "add_dll_directory"):
            try:
                os.add_dll_directory(path)
            except OSError:
                pass
        os.environ["PATH"] = path + os.pathsep + os.environ.get("PATH", "")


_bootstrap_libusb()

import can  # noqa: E402
import usb.util  # noqa: E402

from . import timing as _timing  # noqa: E402

VID = 0x1D50
PID = 0x606F


@dataclasses.dataclass(frozen=True)
class Adapter:
    serial: str
    index: int
    f_clock: int
    bus: int
    address: int

    def __str__(self) -> str:
        return "%s (bus %d addr %d, f_clock %d)" % (
            self.serial,
            self.bus,
            self.address,
            self.f_clock,
        )


def scan() -> List[Adapter]:
    """Return every attached candleLight adapter, in enumeration order."""

    try:
        import gs_usb.gs_usb as gs
    except ImportError as exc:  # pragma: no cover - dependency guard
        raise RuntimeError("gs_usb is required for adapter access") from exc

    found: List[Adapter] = []
    for index, device in enumerate(gs.GsUsb.scan()):
        try:
            usb.util.dispose_resources(device.gs_usb)
        except Exception:
            pass
        found.append(
            Adapter(
                serial=device.serial_number or "",
                index=index,
                f_clock=getattr(device.device_capability, "fclk_can", 0),
                bus=device.bus,
                address=device.address,
            )
        )
    return found


def find(serial: str) -> Adapter:
    """Return the adapter with ``serial`` or raise ``LookupError``."""

    for adapter in scan():
        if adapter.serial == serial:
            return adapter
    raise LookupError("no adapter with serial %r" % serial)


def open_bus(
    serial: str,
    bitrate: int = 500_000,
    sample_point: float = 0.85,
    channel: int = 0,
    timing: Optional[_timing.Timing] = None,
) -> can.BusABC:
    """Open the named adapter at ``bitrate`` with an exact timing."""

    adapter = find(serial)
    resolved = timing or _timing.compute(adapter.f_clock, bitrate, sample_point)

    with _timing.patched(resolved):
        bus = can.Bus(
            interface="gs_usb",
            channel=channel,
            index=adapter.index,
            serial=adapter.serial,
            bitrate=bitrate,
            timing=_timing.build(resolved),
        )
    bus.ck_timing = resolved  # type: ignore[attr-defined]
    return bus
