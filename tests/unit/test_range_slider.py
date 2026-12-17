"""Unit tests for RangeSlider public-API input validation."""

from __future__ import annotations

import pytest

from RangeSlider.RangeSlider import _RangeSliderBase


def _slider(min_val: float, max_val: float) -> _RangeSliderBase:
    """Build a slider with only the state the validation paths need."""
    slider = object.__new__(_RangeSliderBase)
    slider._min_val = min_val
    slider._max_val = max_val
    return slider


def test_force_values_rejects_wrong_length() -> None:
    slider = _slider(0.0, 10.0)
    with pytest.raises(ValueError, match="exactly two values"):
        slider.forceValues([5.0])


def test_force_values_rejects_out_of_range() -> None:
    slider = _slider(0.0, 10.0)
    with pytest.raises(ValueError, match=r"\[0\.0, 10\.0\]"):
        slider.forceValues([-1.0, 5.0])


def test_force_pos_rejects_wrong_length() -> None:
    slider = _slider(0.0, 10.0)
    with pytest.raises(ValueError, match="exactly two values"):
        slider.forcePos([0.5])


def test_force_pos_rejects_out_of_range() -> None:
    slider = _slider(0.0, 10.0)
    with pytest.raises(ValueError, match=r"\[0, 1\]"):
        slider.forcePos([0.5, 1.5])
