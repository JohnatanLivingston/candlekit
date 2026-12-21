import can
import pytest

from candlekit import timing

F_CLOCK = 170_000_000


def test_exact_125k_uses_brp_68():
    result = timing.compute(F_CLOCK, 125_000)
    assert result.brp == 68
    assert result.error < 1e-9
    assert result.bitrate == pytest.approx(125_000)


def test_125k_uses_conventional_segments():
    result = timing.compute(F_CLOCK, 125_000)
    assert (result.tseg1, result.tseg2) == (16, 3)
    assert result.nq == 20


def test_segments_stay_inside_library_bounds():
    for bitrate in (10_000, 20_000, 50_000, 83_333, 125_000, 250_000, 500_000, 1_000_000):
        result = timing.compute(F_CLOCK, bitrate)
        assert 1 <= result.tseg1 <= timing.TSEG1_MAX
        assert 1 <= result.tseg2 <= timing.TSEG2_MAX
        assert result.brp >= 1


def test_sample_point_is_respected():
    result = timing.compute(F_CLOCK, 500_000, sample_point=0.8)
    assert 0.78 <= result.sample_point <= 0.82


def test_build_forces_brp_past_validator():
    result = timing.compute(F_CLOCK, 125_000)
    built = timing.build(result)
    assert built.brp == 68
    assert built._data["brp"] == 68


def test_build_leaves_legal_brp_alone():
    result = timing.compute(F_CLOCK, 500_000)
    assert result.brp <= 64
    built = timing.build(result)
    assert built.brp == result.brp


def test_patch_redirects_rebuild():
    result = timing.compute(F_CLOCK, 125_000)
    with timing.patched(result):
        rebuilt = can.BitTiming.from_sample_point(F_CLOCK, 125_000)
        assert rebuilt.brp == 68


def test_patch_is_restored_afterwards():
    result = timing.compute(F_CLOCK, 125_000)
    with timing.patched(result):
        pass
    after = can.BitTiming.from_sample_point(F_CLOCK, 500_000, 85.0)
    assert after.brp <= 64


def test_rejects_bad_bitrate():
    with pytest.raises(timing.TimingError):
        timing.compute(F_CLOCK, 0)


def test_rejects_bad_sample_point():
    with pytest.raises(timing.TimingError):
        timing.compute(F_CLOCK, 500_000, sample_point=0.99)


def test_patch_accepts_limits_argument():
    result = timing.compute(F_CLOCK, 125_000)
    with timing.patched(result):
        rebuilt = can.BitTiming.from_sample_point(
            F_CLOCK, 125_000, 87.5, limits=can.BitTimingLimits(brp_max=512)
        )
        assert rebuilt.brp == 68
