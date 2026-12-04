"""Bits and bytes related humanization."""

from __future__ import annotations

__lazy_modules__ = {"humanize.i18n"}

from humanize.i18n import _gettext as _
from humanize.i18n import _gettext_noop as N_

suffixes = {
    "decimal": (
        N_("kB"),
        N_("MB"),
        N_("GB"),
        N_("TB"),
        N_("PB"),
        N_("EB"),
        N_("ZB"),
        N_("YB"),
        N_("RB"),
        N_("QB"),
    ),
    "binary": (
        N_("KiB"),
        N_("MiB"),
        N_("GiB"),
        N_("TiB"),
        N_("PiB"),
        N_("EiB"),
        N_("ZiB"),
        N_("YiB"),
        N_("RiB"),
        N_("QiB"),
    ),
    "gnu": "KMGTPEZYRQ",
}


_MAX_PRECISION = 6


def _unit_index(unit: object, units: tuple[str, ...], name: str) -> int:
    """Return the index of a unit name (0 is "B"), raising ValueError if unknown."""
    if not isinstance(unit, str) or unit not in units:
        msg = f"Invalid {name} {unit!r}; expected one of: {', '.join(units)}"
        raise ValueError(msg)
    return units.index(unit)


def _strip_zeros(number: str) -> str:
    """Remove trailing fractional zeros (and a bare decimal point) from a number."""
    import re

    if re.fullmatch(r"[-+]?\d+\.\d*", number):
        number = number.rstrip("0").rstrip(".")
    return number


def naturalsize(
    value: float | str,
    binary: bool = False,
    gnu: bool = False,
    format: str = "%.1f",
    *,
    precision: int | None = None,
    min_unit: str = "B",
    max_unit: str | None = None,
    strip_trailing_zeros: bool = False,
) -> str:
    """Format a number of bytes like a human-readable filesize (e.g. 10 kB).

    By default, decimal suffixes (kB, MB) are used.

    Non-GNU modes are compatible with jinja2's `filesizeformat` filter.

    Examples:
        ```pycon
        >>> naturalsize(3000000)
        '3.0 MB'
        >>> naturalsize(300, False, True)
        '300B'
        >>> naturalsize(3000, False, True)
        '2.9K'
        >>> naturalsize(3000, False, True, "%.3f")
        '2.930K'
        >>> naturalsize(3000, True)
        '2.9 KiB'
        >>> naturalsize(10**28)
        '10.0 RB'
        >>> naturalsize(10**34 * 3)
        '30000.0 QB'
        >>> naturalsize(-4096, True)
        '-4.0 KiB'
        >>> naturalsize(1500, precision=2, strip_trailing_zeros=True)
        '1.5 kB'
        >>> naturalsize(500, min_unit="kB", precision=2)
        '0.50 kB'
        >>> naturalsize(1500000, max_unit="kB", precision=1)
        '1500.0 kB'

        ```

    Args:
        value (int, float, str): Integer to convert.
        binary (bool): If `True`, uses binary suffixes (KiB, MiB) with base
            2<sup>10</sup> instead of 10<sup>3</sup>.
        gnu (bool): If `True`, the binary argument is ignored and GNU-style
            (`ls -sh` style) prefixes are used (K, M) with the 2**10 definition.
        format (str): Custom formatter.
        precision (int, None): Number of decimal places (0-6) for scaled values.
            Overrides `format` when given. Booleans are rejected.
        min_unit (str): Smallest unit to use, e.g. `"kB"`, `"KiB"` or `"K"`
            depending on the mode; `"B"` is the byte unit in every mode.
        max_unit (str, None): Largest unit to use (same names as `min_unit`).
            `None` allows every unit.
        strip_trailing_zeros (bool): If `True`, drop fractional zeros and a
            trailing decimal point (`"1.50"` becomes `"1.5"`, `"1.00"` becomes `"1"`).

    Returns:
        str: Human readable representation of a filesize.

    Raises:
        ValueError: If `precision` is not an integer from 0 to 6, a unit name is
            unknown for the selected mode, or `min_unit` is larger than `max_unit`.
    """
    if gnu:
        suffix = suffixes["gnu"]
    elif binary:
        suffix = suffixes["binary"]
    else:
        suffix = suffixes["decimal"]

    if precision is not None:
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
        format = f"%.{precision}f"

    # Unit names are the untranslated identifiers, index 0 being the byte unit.
    units = ("B", *suffix)
    min_exp = _unit_index(min_unit, units, "min_unit")
    max_exp = len(suffix) if max_unit is None else _unit_index(max_unit, units, "max_unit")
    if min_exp > max_exp:
        msg = f"min_unit {min_unit!r} is larger than max_unit {max_unit!r}"
        raise ValueError(msg)

    base = 1024 if (gnu or binary) else 1000
    bytes_ = float(value)
    abs_bytes = abs(bytes_)

    if abs_bytes < base:
        exp = 0
    else:
        from math import log

        exp = int(min(log(abs_bytes, base), len(suffix)))
    exp = min(max(exp, min_exp), max_exp)

    if exp == 0:
        if abs_bytes == 1 and not gnu:
            return _("%d Byte") % int(bytes_)
        return f"{int(bytes_)}B" if gnu else _("%d Bytes") % int(bytes_)

    # The suffix is chosen from the unrounded byte count, but `format` rounds the
    # mantissa afterward; rounding can push it up to `base` (e.g. 999999 is
    # 999.999 kB, which formats to "1000.0 kB"). When that happens and a larger
    # suffix is allowed, step up one suffix so the result reads "1.0 MB".
    if exp < max_exp and abs(float(format % (abs_bytes / (base**exp)))) >= base:
        exp += 1
    number = format % (bytes_ / (base**exp))
    if strip_trailing_zeros:
        number = _strip_zeros(number)
    space = "" if gnu else " "
    ret: str = number + space + _(suffix[exp - 1])
    return ret
