"""Tests for filesize humanizing."""

from __future__ import annotations

import pytest

import humanize


@pytest.mark.parametrize(
    "test_args, expected",
    [
        ([300], "300 Bytes"),
        (["1000"], "1.0 kB"),
        ([10**3], "1.0 kB"),
        ([10**6], "1.0 MB"),
        ([10**9], "1.0 GB"),
        ([10**12], "1.0 TB"),
        ([10**15], "1.0 PB"),
        ([10**18], "1.0 EB"),
        ([10**21], "1.0 ZB"),
        ([10**24], "1.0 YB"),
        ([10**27], "1.0 RB"),
        ([10**30], "1.0 QB"),
        ([1000**1 * 31], "31.0 kB"),
        ([1000**2 * 32], "32.0 MB"),
        ([1000**3 * 33], "33.0 GB"),
        ([1000**4 * 34], "34.0 TB"),
        ([1000**5 * 35], "35.0 PB"),
        ([1000**6 * 36], "36.0 EB"),
        ([1000**7 * 37], "37.0 ZB"),
        ([1000**8 * 38], "38.0 YB"),
        ([1000**9 * 39], "39.0 RB"),
        ([1000**10 * 40], "40.0 QB"),
        ([300, True], "300 Bytes"),
        ([1024**1 * 31, True], "31.0 KiB"),
        ([1024**2 * 32, True], "32.0 MiB"),
        ([1024**3 * 33, True], "33.0 GiB"),
        ([1024**4 * 34, True], "34.0 TiB"),
        ([1024**5 * 35, True], "35.0 PiB"),
        ([1024**6 * 36, True], "36.0 EiB"),
        ([1024**7 * 37, True], "37.0 ZiB"),
        ([1024**8 * 38, True], "38.0 YiB"),
        ([1024**9 * 39, True], "39.0 RiB"),
        ([1024**10 * 40, True], "40.0 QiB"),
        ([1000**1 * 31, True], "30.3 KiB"),
        ([1000**2 * 32, True], "30.5 MiB"),
        ([1000**3 * 33, True], "30.7 GiB"),
        ([1000**4 * 34, True], "30.9 TiB"),
        ([1000**5 * 35, True], "31.1 PiB"),
        ([1000**6 * 36, True], "31.2 EiB"),
        ([1000**7 * 37, True], "31.3 ZiB"),
        ([1000**8 * 38, True], "31.4 YiB"),
        ([1000**9 * 39, True], "31.5 RiB"),
        ([1000**10 * 40, True], "31.6 QiB"),
        ([1000**1 * 31, False, True], "30.3K"),
        ([1000**2 * 32, False, True], "30.5M"),
        ([1000**3 * 33, False, True], "30.7G"),
        ([1000**4 * 34, False, True], "30.9T"),
        ([1000**5 * 35, False, True], "31.1P"),
        ([1000**6 * 36, False, True], "31.2E"),
        ([1000**7 * 37, False, True], "31.3Z"),
        ([1000**8 * 38, False, True], "31.4Y"),
        ([1000**9 * 39, False, True], "31.5R"),
        ([1000**10 * 40, False, True], "31.6Q"),
        ([300, False, True], "300B"),
        ([3000, False, True], "2.9K"),
        ([3000000, False, True], "2.9M"),
        ([1024, False, True], "1.0K"),
        ([1, False, False], "1 Byte"),
        ([1.0, False, False], "1 Byte"),
        (["1", False, False], "1 Byte"),
        ([3141592, False, False, "%.2f"], "3.14 MB"),
        ([3000, False, True, "%.3f"], "2.930K"),
        ([3000000000, False, True, "%.0f"], "3G"),
        ([10**26 * 30, True, False, "%.3f"], "2.423 RiB"),
        ([1.123456789], "1 Bytes"),
        ([1.123456789 * 10**3], "1.1 kB"),
        ([1.123456789 * 10**6], "1.1 MB"),
        ([1.123456789, False, True], "1B"),
        ([1.123456789 * 10**3, False, True], "1.1K"),
        ([1.123456789 * 10**6, False, True], "1.1M"),
        # Rounding must not leave the mantissa at the base while a larger suffix
        # is available: 999999 is 999.999 kB, which the "%.1f" format rounds to
        # 1000.0 and must carry into 1.0 MB rather than render as "1000.0 kB".
        ([999999], "1.0 MB"),
        ([999999999], "1.0 GB"),
        ([999999999999], "1.0 TB"),
        ([1024**2 - 1, True], "1.0 MiB"),
        ([1024**3 - 1, True], "1.0 GiB"),
        ([1024**2 - 1, False, True], "1.0M"),
    ],
)
def test_naturalsize(test_args: list[int] | list[int | bool], expected: str) -> None:
    assert humanize.naturalsize(*test_args) == expected

    # Retest with negative input
    if isinstance(test_args[0], int):
        test_args[0] *= -1
    else:
        test_args[0] = f"-{test_args[0]}"

    assert humanize.naturalsize(*test_args) == "-" + expected


# --- precision / min_unit / max_unit / strip_trailing_zeros -----------------


@pytest.mark.parametrize(
    "value, kwargs, expected",
    [
        # Examples from the specification
        (1500, {"precision": 2}, "1.50 kB"),
        (1500, {"precision": 2, "strip_trailing_zeros": True}, "1.5 kB"),
        (1000, {"precision": 2, "strip_trailing_zeros": True}, "1 kB"),
        (500, {"min_unit": "kB", "precision": 2}, "0.50 kB"),
        (1500000, {"max_unit": "kB", "precision": 1}, "1500.0 kB"),
        (1536, {"binary": True, "precision": 2}, "1.50 KiB"),
        (-1500, {"precision": 2}, "-1.50 kB"),
        (1500, {"gnu": True, "precision": 2}, "1.46K"),
        # Precision bounds and overriding `format`
        (1234567, {"precision": 0}, "1 MB"),
        (1234567, {"precision": 6}, "1.234567 MB"),
        (1234567, {"format": "%.3f", "precision": 1}, "1.2 MB"),
        (1234567, {"format": "%.3f", "precision": None}, "1.235 MB"),
        # Decimal mode
        (10**9, {"precision": 3}, "1.000 GB"),
        (2500, {"min_unit": "MB", "precision": 4}, "0.0025 MB"),
        (10**12, {"max_unit": "GB", "precision": 0}, "1000 GB"),
        (10**6, {"min_unit": "MB", "max_unit": "MB", "precision": 2}, "1.00 MB"),
        (1500, {"max_unit": "B"}, "1500 Bytes"),
        (1, {"max_unit": "B"}, "1 Byte"),
        (300, {"min_unit": "B", "precision": 2}, "300 Bytes"),
        # Binary mode
        (1024**3 * 5, {"binary": True, "precision": 1}, "5.0 GiB"),
        (512, {"binary": True, "min_unit": "KiB", "precision": 2}, "0.50 KiB"),
        (1024**2 * 3, {"binary": True, "max_unit": "KiB", "precision": 0}, "3072 KiB"),
        (1024**2, {"binary": True, "precision": 2, "strip_trailing_zeros": True}, "1 MiB"),
        # GNU mode
        (512, {"gnu": True, "min_unit": "K", "precision": 1}, "0.5K"),
        (1024**3, {"gnu": True, "max_unit": "M", "precision": 0}, "1024M"),
        (300, {"gnu": True, "precision": 2}, "300B"),
        (1024**2, {"gnu": True, "precision": 3, "strip_trailing_zeros": True}, "1M"),
        (1536, {"gnu": True, "precision": 3, "strip_trailing_zeros": True}, "1.5K"),
        # Zero values
        (0, {}, "0 Bytes"),
        (0, {"precision": 2}, "0 Bytes"),
        (0, {"gnu": True}, "0B"),
        (0, {"min_unit": "kB", "precision": 2}, "0.00 kB"),
        (0, {"min_unit": "kB", "precision": 2, "strip_trailing_zeros": True}, "0 kB"),
        (0, {"binary": True, "min_unit": "MiB", "precision": 1}, "0.0 MiB"),
        # strip_trailing_zeros keeps significant digits and integers intact
        (1050, {"precision": 2, "strip_trailing_zeros": True}, "1.05 kB"),
        (1000, {"precision": 0, "strip_trailing_zeros": True}, "1 kB"),
        (10**5, {"precision": 0, "strip_trailing_zeros": True}, "100 kB"),
        (-1000, {"precision": 2, "strip_trailing_zeros": True}, "-1 kB"),
        # Rounding boundaries: promote only while max_unit allows it
        (999994, {"precision": 2}, "999.99 kB"),
        (999995, {"precision": 2}, "1.00 MB"),
        (999999, {"precision": 1}, "1.0 MB"),
        (999999, {"precision": 1, "max_unit": "kB"}, "1000.0 kB"),
        (-999999, {"precision": 1, "max_unit": "kB"}, "-1000.0 kB"),
        (999999, {"precision": 0, "strip_trailing_zeros": True}, "1 MB"),
        (1024**2 - 1, {"binary": True, "precision": 1}, "1.0 MiB"),
        (1024**2 - 1, {"binary": True, "precision": 1, "max_unit": "KiB"}, "1024.0 KiB"),
        (1024**2 - 1, {"gnu": True, "precision": 1, "max_unit": "K"}, "1024.0K"),
        (999, {"precision": 1, "min_unit": "kB"}, "1.0 kB"),
        (999, {"precision": 1, "min_unit": "kB", "max_unit": "kB"}, "1.0 kB"),
        # Negative values keep their sign with unit limits
        (-500, {"min_unit": "kB", "precision": 2}, "-0.50 kB"),
        (-1500000, {"max_unit": "kB", "precision": 1}, "-1500.0 kB"),
        (-1536, {"binary": True, "precision": 2}, "-1.50 KiB"),
        (-1500, {"gnu": True, "precision": 2}, "-1.46K"),
    ],
)
def test_naturalsize_options(
    value: float, kwargs: dict[str, object], expected: str
) -> None:
    assert humanize.naturalsize(value, **kwargs) == expected  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "kwargs",
    [
        {"precision": -1},
        {"precision": 7},
        {"precision": True},
        {"precision": False},
        {"precision": 1.0},
        {"precision": "2"},
        {"min_unit": "MB", "max_unit": "kB"},
        {"min_unit": "KB"},  # case-sensitive
        {"min_unit": "kb"},
        {"max_unit": "bytes"},
        {"min_unit": ""},
        {"min_unit": None},
        {"min_unit": "KiB"},  # binary unit in decimal mode
        {"binary": True, "min_unit": "kB"},  # decimal unit in binary mode
        {"binary": True, "max_unit": "K"},  # GNU unit in binary mode
        {"gnu": True, "min_unit": "KiB"},  # binary unit in GNU mode
        {"gnu": True, "max_unit": "kB"},
        {"binary": True, "min_unit": "GiB", "max_unit": "MiB"},
        {"gnu": True, "min_unit": "M", "max_unit": "K"},
    ],
)
def test_naturalsize_invalid_options(kwargs: dict[str, object]) -> None:
    with pytest.raises(ValueError):
        humanize.naturalsize(1000, **kwargs)  # type: ignore[arg-type]


def test_naturalsize_new_options_are_keyword_only() -> None:
    with pytest.raises(TypeError):
        humanize.naturalsize(1000, False, False, "%.1f", 2)  # type: ignore[misc]


@pytest.mark.parametrize(
    "args",
    [
        [300],
        [1],
        [3000000],
        [999999],
        [10**34 * 3],
        [3000, True],
        [3000, False, True],
        [3000, False, True, "%.3f"],
        [-4096, True],
        [1.123456789 * 10**3],
    ],
)
def test_naturalsize_defaults_match_explicit_defaults(args: list[object]) -> None:
    """Passing the new parameters at their defaults must not change the output."""
    assert humanize.naturalsize(*args) == humanize.naturalsize(  # type: ignore[arg-type]
        *args,  # type: ignore[arg-type]
        precision=None,
        min_unit="B",
        max_unit=None,
        strip_trailing_zeros=False,
    )
