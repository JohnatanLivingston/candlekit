import pytest

from candlekit import stats


def test_frame_bits_standard_frame():
    assert stats.frame_bits(0) == 47
    assert stats.frame_bits(8) == 111


def test_bus_load_is_fraction():
    assert stats.bus_load(12_500, 125_000) == pytest.approx(0.1)


def test_bus_load_rejects_zero_bitrate():
    with pytest.raises(ValueError):
        stats.bus_load(1.0, 0)


class _FakeBus:
    channel_info = 0
    gs_usb = None


def test_error_counters_requires_gs_usb():
    with pytest.raises(stats.StatsUnavailable):
        stats.error_counters(_FakeBus())
