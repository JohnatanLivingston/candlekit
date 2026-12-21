# Changelog

## 0.1.1

- Require `python-can>=4.7`. `BitTimingLimits` does not exist in earlier releases.
- `timing.patched` accepts the `limits` argument, so the patch survives a `from_sample_point` call that passes controller limits.
- README: correct the BRP figure. `from_sample_point` caps the BRP at 32, not 64.
- README: add a Requirements section, and a note distinguishing this from `python-can-candle`.
- Repository renamed to `candlekit-can` to match the distribution name.

## 0.1.0

First release. Exact bit timing for candleLight/gs_usb adapters, serial addressing, candump and ASC logging, bus statistics.
