"""Compact, locale-independent duration formatting."""

from __future__ import annotations

import datetime as dt
import math
from fractions import Fraction

__all__ = ["format_duration"]

# (plural name, seconds, short label, long singular, long plural), descending.
_UNITS: tuple[tuple[str, int, str, str, str], ...] = (
    ("weeks", 604800, "w", "week", "weeks"),
    ("days", 86400, "d", "day", "days"),
    ("hours", 3600, "h", "hour", "hours"),
    ("minutes", 60, "m", "minute", "minutes"),
    ("seconds", 1, "s", "second", "seconds"),
)
_UNIT_INDEX = {unit[0]: i for i, unit in enumerate(_UNITS)}
_STYLES = ("short", "long")
_ROUNDING = ("truncate", "nearest")


def _to_seconds(value: object) -> Fraction:
    """Convert a supported input to an exact number of seconds."""
    if isinstance(value, bool):
        msg = "format_duration() does not accept booleans"
        raise TypeError(msg)
    if isinstance(value, dt.timedelta):
        micros = (value.days * 86400 + value.seconds) * 1_000_000 + value.microseconds
        return Fraction(micros, 1_000_000)
    if isinstance(value, int):
        return Fraction(value)
    if isinstance(value, float):
        if not math.isfinite(value):
            msg = f"value must be finite, got {value!r}"
            raise ValueError(msg)
        return Fraction(value)
    msg = (
        "value must be an int, float or datetime.timedelta, "
        f"got {type(value).__name__}"
    )
    raise TypeError(msg)


def _decompose(total: Fraction, last_index: int) -> list[tuple[int, int]]:
    """Split ``total`` into (unit index, count) pairs for nonzero units.

    Only units from weeks down to ``last_index`` are used; any remainder below
    that unit is ignored.
    """
    components = []
    remaining = total
    for i in range(last_index + 1):
        size = _UNITS[i][1]
        count = math.floor(remaining / size)
        if count:
            components.append((i, count))
            remaining -= count * size
    return components


def _label(index: int, count: int, style: str) -> str:
    _, _, short, singular, plural = _UNITS[index]
    if style == "short":
        return f"{count}{short}"
    return f"{count} {singular if count == 1 else plural}"


def format_duration(
    value: float | dt.timedelta,
    *,
    style: str = "short",
    max_units: int = 2,
    minimum_unit: str = "seconds",
    rounding: str = "truncate",
    separator: str = " ",
) -> str:
    """Format a duration as a compact string such as ``"1d 1h"``.

    Units range from weeks down to seconds; months and years are not used.
    Long-style labels are always English.

    Examples:
        ```pycon
        >>> format_duration(90061)
        '1d 1h'
        >>> format_duration(90061, max_units=4)
        '1d 1h 1m 1s'
        >>> format_duration(3661, style="long")
        '1 hour 1 minute'
        >>> format_duration(-3661)
        '-1h 1m'
        >>> format_duration(59, minimum_unit="minutes", rounding="nearest")
        '1m'
        >>> format_duration(86399, rounding="nearest")
        '1d'

        ```

    Args:
        value: Number of seconds, or a `datetime.timedelta`.
        style: `"short"` (`1h`) or `"long"` (`1 hour`).
        max_units: Maximum number of nonzero components shown (1-5).
        minimum_unit: Smallest unit shown: `"weeks"`, `"days"`, `"hours"`,
            `"minutes"` or `"seconds"`.
        rounding: `"truncate"` drops everything below the last shown unit;
            `"nearest"` rounds half-up to the last shown unit.
        separator: String placed between components.

    Returns:
        The formatted duration.

    Raises:
        TypeError: If `value` is not an int, float or timedelta (booleans and
            strings included).
        ValueError: If an option is invalid or `value` is not finite.
    """
    seconds = _to_seconds(value)

    if not isinstance(style, str) or style not in _STYLES:
        msg = f"style must be one of {_STYLES}, got {style!r}"
        raise ValueError(msg)
    if (
        isinstance(max_units, bool)
        or not isinstance(max_units, int)
        or not 1 <= max_units <= len(_UNITS)
    ):
        msg = f"max_units must be an integer from 1 to {len(_UNITS)}, got {max_units!r}"
        raise ValueError(msg)
    if not isinstance(minimum_unit, str) or minimum_unit not in _UNIT_INDEX:
        msg = f"minimum_unit must be one of {tuple(_UNIT_INDEX)}, got {minimum_unit!r}"
        raise ValueError(msg)
    if not isinstance(rounding, str) or rounding not in _ROUNDING:
        msg = f"rounding must be one of {_ROUNDING}, got {rounding!r}"
        raise ValueError(msg)
    if not isinstance(separator, str):
        msg = f"separator must be a str, got {type(separator).__name__}"
        raise ValueError(msg)

    min_index = _UNIT_INDEX[minimum_unit]
    total = abs(seconds)

    # The rounding unit is the last component that would be shown before
    # rounding, or minimum_unit if nothing nonzero would be shown.
    shown = _decompose(total, min_index)[:max_units]
    round_index = shown[-1][0] if shown else min_index
    step = _UNITS[round_index][1]

    if rounding == "truncate":
        steps = math.floor(total / step)
    else:  # half-up
        steps = math.floor(total / step + Fraction(1, 2))
    rounded = steps * step

    # Recompute after rounding so carries propagate (59m 60s -> 1h), then
    # reapply max_units.
    components = _decompose(Fraction(rounded), min_index)[:max_units]
    if not components:
        return _label(min_index, 0, style)

    result = separator.join(_label(i, count, style) for i, count in components)
    return f"-{result}" if seconds < 0 else result
