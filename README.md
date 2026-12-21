# candlekit-can

The import name is `candlekit`.

Toolkit for candleLight and gs_usb USB-CAN adapters.

Not a replacement for `python-can-candle`, which drives candleLight hardware. This sits beside it and supplies the parts a bus driver leaves out: arbitrary bitrate timing, serial-first adapter selection, and log output.

Most CAN tooling assumes Linux, and assumes 250 kbit/s or 500 kbit/s. Neither
holds on a bench. This library addresses adapters by serial, computes exact bit
timings for any rate, and logs in formats other tools can read.

## The problem it solves

Setting a non-standard bitrate on these adapters fails twice over:

1. `python-can` caps the BRP at 32 in `from_sample_point`, the ISO minimum range. An adapter clocked at 170 MHz
   needs BRP 68 to reach exactly 125 kbit/s, so the constructor rejects the
   only correct answer.
2. `gs_usb` ignores the `timing` you pass and rebuilds one internally from the
   `bitrate` argument, so patching a timing afterwards has no effect.

`candlekit` computes the timing, builds it past the validator, and patches
`from_sample_point` for the duration of the open so the values actually reach
the hardware.

```python
from candlekit import adapters

bus = adapters.open_bus("002B002132344B1339313038", 125_000)
```

## Install

```
pip install candlekit-can
```

On Windows, install `libusb-package` so a libusb DLL is found without a system
wide driver setup:

```
pip install candlekit[windows]
```

## Requirements

`python-can>=4.7`. `BitTimingLimits` does not exist in earlier releases, and the monkeypatch in `timing.patched` depends on the `from_sample_point` signature.

## Command line

```
candlekit info                          list adapters with serial and clock
candlekit timing 125000                 show the timing for a bitrate
candlekit timing 83333 --sample-point 0.8
candlekit dump <serial> --bitrate 125000 --format asc --out log.asc
candlekit send <serial> 123#DEADBEEF
candlekit loopback <serial> --bitrate 125000
candlekit stats <serial>
```

`dump` writes `candump` by default; `asc` is available for tools that import
Vector ASCII. Both formats keep full precision timestamps.

## Behaviour worth knowing

- Adapters are selected by serial, never by index. USB bus addresses change on
  every replug, so index selection breaks as soon as anything is reconnected.
- `timing` prefers an exact rate, then a BRP inside the library limit, then the
  requested sample point, then the conventional 20 time quanta.
- Some gs_usb firmware STALLs the error-counter request. `stats` raises
  `StatsUnavailable` instead of failing the process, so callers can fall back
  to counting frames.
- Termination is not managed. One 120 ohm terminator per bus, and remember the
  adapter itself usually has a switch.

## Status

Alpha, but the central claim is verified on hardware: an SH-C31A adapter clocked
at 170 MHz opens at 125 kbit/s with BRP 68, 16/3 segments and 20 time quanta,
and receives frames. The STALL fallback in `stats` is confirmed against firmware
that refuses the request.

Covered by tests: the timing search and its bounds, the validator bypass, the
`from_sample_point` patch and its restoration, sample point control, both log
formats, and the load arithmetic.

`dump`, `send` and `loopback` are exercised against hardware: two seconds of
capture logged 249 frames in correct candump syntax, and loopback returned the
sent frame. `stats` is expected to degrade on this firmware and does.

## Licence

MIT.
