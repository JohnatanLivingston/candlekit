"""Bit timing math for candleLight/gs_usb adapters.

Two library behaviours make non-standard bitrates impossible by default:

1. ``python-can`` validates BRP into 1..64, but an adapter clocked at
   170 MHz needs BRP 68 to reach exactly 125 kbit/s.
2. ``gs_usb`` ignores a supplied ``timing`` object and rebuilds one from
   the ``bitrate`` argument alone, so patching the timing after the fact
   has no effect.

This module computes exact timings, builds them past the validator, and
patches the rebuild so the values actually reach the adapter.

A bit is one sync segment plus ``tseg1`` plus ``tseg2``. ``python-can``
allows ``tseg1`` 1..16 and ``tseg2`` 1..8, so the search stays inside
those bounds and never proposes a timing the library would reject.
"""

from __future__ import annotations

import contextlib
import dataclasses
from typing import Iterator

import can

TSEG1_MAX = 16
TSEG2_MAX = 8
NQ_PREFERRED = 20
BRP_MAX = 1024
BRP_LIMIT = 64


@dataclasses.dataclass(frozen=True)
class Timing:
    """A resolved bit timing. ``brp`` may exceed the library limit of 64."""

    f_clock: int
    brp: int
    tseg1: int
    tseg2: int
    sjw: int
    bitrate: float
    error: float

    @property
    def nq(self) -> int:
        """Total time quanta per bit, including the sync segment."""

        return 1 + self.tseg1 + self.tseg2

    @property
    def sample_point(self) -> float:
        return (1 + self.tseg1) / self.nq


class TimingError(ValueError):
    """No legal timing exists for the requested clock and bitrate."""


def compute(f_clock: int, bitrate: int, sample_point: float = 0.85) -> Timing:
    """Resolve a timing for ``bitrate`` on a ``f_clock`` adapter clock.

    Exactness wins first, then a BRP inside the library limit, then the
    requested sample point, then the conventional 20 time quanta.
    """

    if bitrate <= 0:
        raise TimingError("bitrate must be positive")
    if f_clock <= 0:
        raise TimingError("f_clock must be positive")
    if not 0.5 <= sample_point <= 0.95:
        raise TimingError("sample_point outside 0.5..0.95")

    best = None
    for tseg1 in range(1, TSEG1_MAX + 1):
        for tseg2 in range(1, TSEG2_MAX + 1):
            nq = 1 + tseg1 + tseg2
            brp = int(round(f_clock / (bitrate * nq)))
            if not 1 <= brp <= BRP_MAX:
                continue
            actual = f_clock / (brp * nq)
            error = round(abs(actual - bitrate) / bitrate, 9)
            point = (1 + tseg1) / nq
            score = (error, brp > BRP_LIMIT, abs(point - sample_point), abs(nq - NQ_PREFERRED))
            if best is None or score < best[0]:
                best = (score, brp, tseg1, tseg2, actual)

    if best is None:
        raise TimingError(
            "no timing fits %d Hz clock at %d bit/s" % (f_clock, bitrate)
        )

    _, brp, tseg1, tseg2, actual = best
    return Timing(
        f_clock=f_clock,
        brp=brp,
        tseg1=tseg1,
        tseg2=tseg2,
        sjw=1,
        bitrate=actual,
        error=abs(actual - bitrate) / bitrate,
    )


def build(timing: Timing) -> can.BitTiming:
    """Build a ``can.BitTiming``, forcing ``brp`` past the library validator."""

    legal = min(max(timing.brp, 1), BRP_LIMIT)
    obj = can.BitTiming(
        f_clock=timing.f_clock,
        brp=legal,
        tseg1=timing.tseg1,
        tseg2=timing.tseg2,
        sjw=timing.sjw,
    )
    if legal != timing.brp:
        obj._data["brp"] = timing.brp
    return obj


@contextlib.contextmanager
def patched(timing: Timing) -> Iterator[None]:
    """Force every ``from_sample_point`` rebuild to return ``timing``."""

    original = can.BitTiming.from_sample_point.__func__

    def from_sample_point(cls, f_clock, bitrate, sample_point=69.0, limits=None):
        del f_clock, bitrate, sample_point
        return build(timing)

    can.BitTiming.from_sample_point = classmethod(from_sample_point)
    try:
        yield
    finally:
        can.BitTiming.from_sample_point = classmethod(original)
