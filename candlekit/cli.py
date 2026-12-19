"""Command line entry point."""

from __future__ import annotations

import argparse
import sys
import time

import can

from . import __version__, adapters, logfmt, stats
from . import timing as _timing


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="candlekit",
        description="Toolkit for candleLight/gs_usb USB-CAN adapters.",
    )
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("info", help="list attached adapters")

    p_timing = sub.add_parser("timing", help="show timings for a bitrate")
    p_timing.add_argument("bitrate", type=int)
    p_timing.add_argument("--f-clock", type=int, default=170_000_000)
    p_timing.add_argument("--sample-point", type=float, default=0.85)

    p_dump = sub.add_parser("dump", help="log frames from an adapter")
    p_dump.add_argument("serial")
    p_dump.add_argument("--bitrate", type=int, default=500_000)
    p_dump.add_argument("--format", choices=logfmt.FORMATS, default="candump")
    p_dump.add_argument("--out", default=None)
    p_dump.add_argument("--seconds", type=float, default=None)

    p_send = sub.add_parser("send", help="send a single frame")
    p_send.add_argument("serial")
    p_send.add_argument("frame", help="ID#DATA, for example 123#DEADBEEF")
    p_send.add_argument("--bitrate", type=int, default=500_000)

    p_loop = sub.add_parser("loopback", help="self test one adapter")
    p_loop.add_argument("serial")
    p_loop.add_argument("--bitrate", type=int, default=125_000)

    p_stats = sub.add_parser("stats", help="read error counters")
    p_stats.add_argument("serial")
    p_stats.add_argument("--bitrate", type=int, default=500_000)
    return parser


def _parse_frame(text: str) -> can.Message:
    if "#" not in text:
        raise SystemExit("frame must look like ID#DATA")
    ident, data = text.split("#", 1)
    return can.Message(
        arbitration_id=int(ident, 16),
        data=bytes.fromhex(data),
        is_extended_id=len(ident) > 3,
    )


def cmd_info(_args) -> int:
    found = adapters.scan()
    if not found:
        print("no adapters found")
        return 1
    for adapter in found:
        print(adapter)
    return 0


def cmd_timing(args) -> int:
    best = _timing.compute(args.f_clock, args.bitrate, args.sample_point)
    print("bitrate    %.3f (error %.3f%%)" % (best.bitrate, best.error * 100))
    print("brp        %d" % best.brp)
    print("tq/bit     %d" % best.nq)
    print("tseg1/tseg2     %d/%d" % (best.tseg1, best.tseg2))
    print("sample     %.3f" % best.sample_point)
    if best.brp > 64:
        print("note       brp exceeds the library limit of 64; patch applied")
    return 0


def cmd_dump(args) -> int:
    bus = adapters.open_bus(args.serial, args.bitrate)
    writer = (
        logfmt.open_writer(args.out, args.format)
        if args.out
        else logfmt.LogWriter(args.format)
    )
    deadline = time.time() + args.seconds if args.seconds else None
    try:
        while deadline is None or time.time() < deadline:
            message = bus.recv(timeout=0.5)
            if message is not None:
                writer.write(message)
    except KeyboardInterrupt:
        pass
    finally:
        bus.shutdown()
    print("frames: %d" % writer.count, file=sys.stderr)
    return 0


def cmd_send(args) -> int:
    bus = adapters.open_bus(args.serial, args.bitrate)
    try:
        bus.send(_parse_frame(args.frame))
    finally:
        bus.shutdown()
    print("sent")
    return 0


def cmd_loopback(args) -> int:
    bus = adapters.open_bus(args.serial, args.bitrate)
    try:
        bus.send(can.Message(arbitration_id=0x7FF, data=b"\x55", is_extended_id=False))
        seen = bus.recv(timeout=1.0)
    finally:
        bus.shutdown()
    if seen is None:
        print("no echo")
        return 1
    print("echo %X#%s" % (seen.arbitration_id, seen.data.hex().upper()))
    return 0


def cmd_stats(args) -> int:
    bus = adapters.open_bus(args.serial, args.bitrate)
    try:
        rxerr, txerr = stats.error_counters(bus)
        print("rxerr %d txerr %d" % (rxerr, txerr))
    except stats.StatsUnavailable as exc:
        print("unavailable: %s" % exc)
        return 1
    finally:
        bus.shutdown()
    return 0


COMMANDS = {
    "info": cmd_info,
    "timing": cmd_timing,
    "dump": cmd_dump,
    "send": cmd_send,
    "loopback": cmd_loopback,
    "stats": cmd_stats,
}


def main(argv=None) -> int:
    args = _build_parser().parse_args(argv)
    return COMMANDS[args.command](args)


if __name__ == "__main__":
    raise SystemExit(main())
