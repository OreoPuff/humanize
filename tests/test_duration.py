"""Tests for format_duration."""

from __future__ import annotations

import datetime as dt
import math

import pytest

import humanize
from humanize import format_duration


@pytest.mark.parametrize(
    ("value", "kwargs", "expected"),
    [
        (90061, {}, "1d 1h"),
        (90061, {"max_units": 4}, "1d 1h 1m 1s"),
        (3661, {"style": "long"}, "1 hour 1 minute"),
        (-3661, {}, "-1h 1m"),
        (0, {}, "0s"),
        (0, {"minimum_unit": "minutes"}, "0m"),
        (59, {"minimum_unit": "minutes"}, "0m"),
        (59, {"minimum_unit": "minutes", "rounding": "nearest"}, "1m"),
        (3599, {"max_units": 1, "rounding": "nearest"}, "1h"),
        (86399, {"max_units": 2, "rounding": "nearest"}, "1d"),
        (3660, {"separator": ", "}, "1h, 1m"),
        (-0.1, {}, "0s"),
    ],
)
def test_spec_examples(value: float, kwargs: dict, expected: str) -> None:
    assert format_duration(value, **kwargs) == expected


def test_exported() -> None:
    assert humanize.format_duration is format_duration
    assert "format_duration" in humanize.__all__


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (604800, "1w"),
        (2 * 604800 + 3 * 86400, "2w 3d"),
        (3600 * 25, "1d 1h"),
        (61, "1m 1s"),
        (1, "1s"),
    ],
)
def test_short_style_and_zero_omission(value: int, expected: str) -> None:
    assert format_duration(value) == expected


def test_zero_units_omitted_and_max_units_counts_nonzero() -> None:
    # 1w 0d 0h 0m 5s: the second nonzero component is seconds.
    assert format_duration(604800 + 5) == "1w 5s"
    assert format_duration(604800 + 5, max_units=1) == "1w"
    assert format_duration(86400 + 60, max_units=5) == "1d 1m"


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (1, "1 second"),
        (2, "2 seconds"),
        (60, "1 minute"),
        (120, "2 minutes"),
        (3600, "1 hour"),
        (7200, "2 hours"),
        (86400, "1 day"),
        (172800, "2 days"),
        (604800, "1 week"),
        (1209600, "2 weeks"),
        (0, "0 seconds"),
        (7322, "2 hours 2 minutes"),
    ],
)
def test_long_style_singular_plural(value: int, expected: str) -> None:
    assert format_duration(value, style="long") == expected


def test_long_style_zero_minimum_unit() -> None:
    assert format_duration(0, style="long", minimum_unit="hours") == "0 hours"


@pytest.mark.parametrize(
    ("value", "kwargs", "expected"),
    [
        (dt.timedelta(days=1, hours=1, minutes=1, seconds=1), {}, "1d 1h"),
        (dt.timedelta(weeks=3, days=2), {"style": "long"}, "3 weeks 2 days"),
        (dt.timedelta(seconds=-3661), {}, "-1h 1m"),
        (dt.timedelta(0), {}, "0s"),
        (dt.timedelta(milliseconds=1500), {}, "1s"),
        (dt.timedelta(milliseconds=1500), {"rounding": "nearest"}, "2s"),
        (dt.timedelta(microseconds=-400_000), {}, "0s"),
        (dt.timedelta(seconds=59, microseconds=500_000), {"rounding": "nearest"}, "1m"),
    ],
)
def test_timedelta(value: dt.timedelta, kwargs: dict, expected: str) -> None:
    assert format_duration(value, **kwargs) == expected


@pytest.mark.parametrize(
    ("value", "kwargs", "expected"),
    [
        (1.9, {}, "1s"),
        (1.5, {"rounding": "nearest"}, "2s"),  # half-up
        (2.5, {"rounding": "nearest"}, "3s"),  # half-up, not banker's
        (1.4999, {"rounding": "nearest"}, "1s"),
        (0.5, {"rounding": "nearest"}, "1s"),
        (0.4, {"rounding": "nearest"}, "0s"),
        (61.7, {"max_units": 2}, "1m 1s"),
        (90.0, {}, "1m 30s"),
    ],
)
def test_fractional_seconds(value: float, kwargs: dict, expected: str) -> None:
    assert format_duration(value, **kwargs) == expected


@pytest.mark.parametrize(
    ("value", "kwargs", "expected"),
    [
        (-1, {}, "-1s"),
        (-90061, {"style": "long"}, "-1 day 1 hour"),
        (-90061, {"separator": ", ", "max_units": 3}, "-1d, 1h, 1m"),
        (-0.4, {"rounding": "nearest"}, "0s"),
        (-0.5, {"rounding": "nearest"}, "-1s"),  # half-up on absolute value
        (-1.5, {"rounding": "nearest"}, "-2s"),
        (-59, {"minimum_unit": "minutes"}, "0m"),
        (-59, {"minimum_unit": "minutes", "rounding": "nearest"}, "-1m"),
        (-0.0, {}, "0s"),
    ],
)
def test_negative(value: float, kwargs: dict, expected: str) -> None:
    assert format_duration(value, **kwargs) == expected


@pytest.mark.parametrize(
    ("value", "kwargs", "expected"),
    [
        # seconds carry into minutes, minutes into hours
        (3599.5, {"max_units": 5, "rounding": "nearest"}, "1h"),
        # 1h 59m 30s -> 2h with max_units=2 rounding at minutes
        (7170, {"rounding": "nearest"}, "2h"),
        # 6d 23h 30m -> 1w
        (6 * 86400 + 23 * 3600 + 1800, {"rounding": "nearest"}, "1w"),
        # 1w 6d 12h -> 2w (carry re-applies max_units)
        (604800 + 6 * 86400 + 12 * 3600, {"rounding": "nearest"}, "2w"),
        # rounding down stays put
        (3600 + 29 * 60 + 29, {"max_units": 2, "rounding": "nearest"}, "1h 29m"),
        (3600 + 29 * 60 + 30, {"max_units": 2, "rounding": "nearest"}, "1h 30m"),
        # minimum unit with carry
        (3600 * 23 + 60 * 30, {"minimum_unit": "hours", "rounding": "nearest"}, "1d"),
        # rounding unit comes from the last displayed component (seconds here,
        # since 1w 0d 0h 0m 5s -> second component is seconds)
        (604800 + 5.5, {"rounding": "nearest"}, "1w 6s"),
        # truncation never carries
        (86399, {"max_units": 2}, "23h 59m"),
        (3599, {"max_units": 1}, "59m"),
    ],
)
def test_rounding_carry(value: float, kwargs: dict, expected: str) -> None:
    assert format_duration(value, **kwargs) == expected


@pytest.mark.parametrize(
    ("value", "minimum_unit", "expected"),
    [
        (90061, "seconds", "1d 1h"),
        (90061, "hours", "1d 1h"),
        (90061, "days", "1d"),
        (90061, "weeks", "0w"),
        (3 * 604800 + 86400, "weeks", "3w"),
        (125, "minutes", "2m"),
    ],
)
def test_minimum_unit(value: int, minimum_unit: str, expected: str) -> None:
    assert format_duration(value, minimum_unit=minimum_unit) == expected


@pytest.mark.parametrize("max_units", [1, 2, 3, 4, 5])
def test_max_units_valid(max_units: int) -> None:
    value = 604800 + 86400 + 3600 + 60 + 1
    assert len(format_duration(value, max_units=max_units).split()) == max_units


@pytest.mark.parametrize(
    "kwargs",
    [
        {"style": "medium"},
        {"style": "SHORT"},
        {"style": None},
        {"max_units": 0},
        {"max_units": 6},
        {"max_units": -1},
        {"max_units": True},
        {"max_units": False},
        {"max_units": 2.0},
        {"max_units": "2"},
        {"minimum_unit": "second"},
        {"minimum_unit": "months"},
        {"minimum_unit": "years"},
        {"minimum_unit": "milliseconds"},
        {"minimum_unit": None},
        {"rounding": "ceil"},
        {"rounding": "round"},
        {"rounding": None},
        {"separator": None},
        {"separator": 1},
    ],
)
def test_invalid_configuration(kwargs: dict) -> None:
    with pytest.raises(ValueError):
        format_duration(60, **kwargs)


@pytest.mark.parametrize("value", [math.inf, -math.inf, math.nan])
def test_non_finite(value: float) -> None:
    with pytest.raises(ValueError, match="finite"):
        format_duration(value)


@pytest.mark.parametrize(
    "value", ["60", b"60", True, False, None, [60], 1 + 2j, dt.datetime(2020, 1, 1)]
)
def test_unsupported_types(value: object) -> None:
    with pytest.raises(TypeError):
        format_duration(value)  # type: ignore[arg-type]


def test_keyword_only() -> None:
    with pytest.raises(TypeError):
        format_duration(60, "long")  # type: ignore[misc]
