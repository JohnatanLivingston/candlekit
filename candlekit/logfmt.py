"""Message log writers.

Two formats: ``candump`` (can-utils, greppable) and ``asc`` (Vector
ASCII, what most Windows analysis tools import).
"""

from __future__ import annotations

import io
import sys
from typing import IO, Optional

import can

FORMATS = ("candump", "asc")


class LogWriter:
    """Writes CAN messages in a selected text format."""

    def __init__(
        self,
        fmt: str = "candump",
        stream: Optional[IO[str]] = None,
        channel: str = "can0",
    ) -> None:
        if fmt not in FORMATS:
            raise ValueError("unknown format %r, use one of %s" % (fmt, FORMATS))
        self.fmt = fmt
        self.channel = channel
        self.stream = stream if stream is not None else sys.stdout
        self.count = 0
        if fmt == "asc":
            self._write("date %s\n" % _asc_date())
            self._write("base hex  timestamps absolute\n")

    def _write(self, text: str) -> None:
        self.stream.write(text)
        self.stream.flush()

    def write(self, message: can.Message) -> None:
        self.count += 1
        if self.fmt == "candump":
            self._write(
                "(%d.%06d) %s %X#%s\n"
                % (
                    int(message.timestamp),
                    int((message.timestamp % 1) * 1_000_000),
                    self.channel,
                    message.arbitration_id,
                    message.data.hex().upper(),
                )
            )
            return
        self._write(
            "%.6f 1  %X             Rx   d %d %s\n"
            % (
                message.timestamp,
                message.arbitration_id,
                len(message.data),
                " ".join("%02X" % b for b in message.data),
            )
        )


def _asc_date() -> str:
    import datetime

    now = datetime.datetime.now()
    return now.strftime("%a %b %d %I:%M:%S.%f %p %Y")


def open_writer(path: str, fmt: str = "candump", channel: str = "can0") -> LogWriter:
    """Create a ``LogWriter`` writing to ``path``."""

    handle = io.open(path, "w", encoding="utf-8", newline="\n")
    return LogWriter(fmt=fmt, stream=handle, channel=channel)
