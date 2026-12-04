"""Humanizing functions for numeric ranges."""

from __future__ import annotations

from humanize.filesize import naturalsize
from humanize.i18n import decimal_separator
from humanize.number import intcomma, intword

_MODES = ("number", "word", "filesize", "binary")
_MAX_PRECISION = 6
# Below this magnitude `intword` would only produce "thousand", so word mode
# shows the plain comma-separated number instead (e.g. "900,000").
_WORD_THRESHOLD = 1_000_000


def _check_number(name: str, value: object) -> float:
    import math

    if isinstance(value, bool) or not isinstance(value, (int, float)):
        msg = f"{name} must be an int or float, got {type(value).__name__}"
        raise TypeError(msg)
    if not math.isfinite(value):
        msg = f"{name} must be finite, got {value!r}"
        raise ValueError(msg)
    return value


def _format(value: float, mode: str, precision: int) -> str:
    if mode == "number":
        return intcomma(value)
    if mode == "word":
        if abs(value) < _WORD_THRESHOLD:
            return intcomma(value)
        return intword(value, f"%.{precision}f")
    return naturalsize(value, binary=mode == "binary", precision=precision)


def _split_label(formatted: str) -> tuple[str, str] | None:
    """Split "1.5 kB" into ("1.5", "kB"); None if there is no trailing label."""
    import re

    # naturalsize always uses "." while intword uses the locale's separator.
    decimal = "[." + re.escape(decimal_separator()) + "]"
    number = rf"-?\d+(?:{decimal}\d+)?"
    match = re.fullmatch(rf"({number}) (\D.*)", formatted)
    if match is None:
        return None
    return match.group(1), match.group(2)


def naturalrange(
    start: float,
    end: float,
    *,
    mode: str = "number",
    precision: int = 1,
    compact: bool = True,
    separator: str = "–",
) -> str:
    """Format a numeric range like "1.2–3.5 million" or "1.5–2.5 kB".

    Each endpoint is formatted with an existing humanize function, so the
    current locale's separators and translated labels are used.

    Examples:
        ```pycon
        >>> naturalrange(1000, 2000)
        '1,000–2,000'
        >>> naturalrange(1_200_000, 3_500_000, mode="word")
        '1.2–3.5 million'
        >>> naturalrange(1_200_000, 3_500_000, mode="word", compact=False)
        '1.2 million–3.5 million'
        >>> naturalrange(900_000, 1_200_000, mode="word")
        '900,000–1.2 million'
        >>> naturalrange(1500, 2500, mode="filesize")
        '1.5–2.5 kB'
        >>> naturalrange(1024, 2048, mode="binary")
        '1.0–2.0 KiB'
        >>> naturalrange(1000, 1000)
        '1,000'
        >>> naturalrange(-2000, -1000)
        '-2,000–-1,000'
        >>> naturalrange(1000, 2000, separator=" to ")
        '1,000 to 2,000'

        ```

    Args:
        start (int, float): Lower endpoint.
        end (int, float): Upper endpoint; must not be smaller than `start`.
        mode (str): `"number"` (`intcomma`), `"word"` (`intword`; values below
            one million use `intcomma`), `"filesize"` (`naturalsize`) or
            `"binary"` (`naturalsize` with binary suffixes).
        precision (int): Decimal places (0-6) for scaled values in word,
            filesize and binary modes. Ignored in number mode.
        compact (bool): If `True` and both endpoints end in the same label,
            show the label only once, after the second endpoint. Never applies
            to number mode.
        separator (str): Text placed between the two endpoints.

    Returns:
        str: The formatted range, or a single value if `start == end`.

    Raises:
        TypeError: If `start` or `end` is not an int or float (booleans and
            strings included), or `separator` is not a string.
        ValueError: If an endpoint is not finite, `mode` is unsupported,
            `precision` is not an integer from 0 to 6, or `start > end`.
    """
    start = _check_number("start", start)
    end = _check_number("end", end)
    if not isinstance(mode, str) or mode not in _MODES:
        msg = f"Invalid mode {mode!r}; expected one of: {', '.join(_MODES)}"
        raise ValueError(msg)
    if (
        isinstance(precision, bool)
        or not isinstance(precision, int)
        or not 0 <= precision <= _MAX_PRECISION
    ):
        msg = (
            f"precision must be an integer between 0 and {_MAX_PRECISION}, "
            f"got {precision!r}"
        )
        raise ValueError(msg)
    if not isinstance(separator, str):
        msg = f"separator must be a string, got {type(separator).__name__}"
        raise TypeError(msg)
    if start > end:
        msg = f"start ({start!r}) must not be greater than end ({end!r})"
        raise ValueError(msg)

    first = _format(start, mode, precision)
    if start == end:
        return first
    second = _format(end, mode, precision)

    if compact and mode != "number":
        first_parts = _split_label(first)
        second_parts = _split_label(second)
        if first_parts and second_parts and first_parts[1] == second_parts[1]:
            return f"{first_parts[0]}{separator}{second}"

    return f"{first}{separator}{second}"
