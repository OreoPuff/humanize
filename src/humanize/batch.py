"""Batch humanization: format many values in one call."""

from __future__ import annotations

from humanize import filesize, number, time

TYPE_CHECKING = False
if TYPE_CHECKING:
    from collections.abc import Callable, Iterable
    from typing import Any

_ERROR_MODES = ("raise", "ignore", "collect")
_ALLOWED_FIELDS = frozenset({"type", "value", "options"})
_REQUIRED_FIELDS = ("type", "value")

# Maps item type to (module, function name). Functions are looked up at call
# time so the existing implementations are always the ones used.
_DISPATCH = {
    "intcomma": (number, "intcomma"),
    "intword": (number, "intword"),
    "ordinal": (number, "ordinal"),
    "naturalsize": (filesize, "naturalsize"),
    "naturaldelta": (time, "naturaldelta"),
    "precisedelta": (time, "precisedelta"),
    "scientific": (number, "scientific"),
    "fractional": (number, "fractional"),
}


def _resolve(item: object) -> tuple[Callable[..., str], object, dict[str, Any]]:
    """Validate an item and return (function, value, options) without mutating it."""
    if not isinstance(item, dict):
        msg = f"item must be a dict, got {type(item).__name__}"
        raise TypeError(msg)

    unknown = [key for key in item if key not in _ALLOWED_FIELDS]
    if unknown:
        msg = f"unknown item field(s): {', '.join(sorted(map(repr, unknown)))}"
        raise ValueError(msg)

    for field in _REQUIRED_FIELDS:
        if field not in item:
            msg = f"item is missing required field {field!r}"
            raise ValueError(msg)

    kind = item["type"]
    if not isinstance(kind, str):
        msg = f"item 'type' must be a str, got {type(kind).__name__}"
        raise TypeError(msg)

    options = item.get("options", {})
    if not isinstance(options, dict):
        msg = f"item 'options' must be a dict, got {type(options).__name__}"
        raise TypeError(msg)
    if not all(isinstance(key, str) for key in options):
        msg = "item 'options' keys must be strings"
        raise TypeError(msg)

    try:
        module, name = _DISPATCH[kind]
    except KeyError:
        supported = ", ".join(_DISPATCH)
        msg = f"unsupported type {kind!r}; expected one of: {supported}"
        raise ValueError(msg) from None

    func: Callable[..., str] = getattr(module, name)
    return func, item["value"], options


def humanize_batch(
    items: Iterable[dict[str, Any]], *, errors: str = "raise"
) -> list[Any]:
    """Humanize many values in one call.

    Each item is a dict with a ``"type"`` (one of ``intcomma``, ``intword``,
    ``ordinal``, ``naturalsize``, ``naturaldelta``, ``precisedelta``,
    ``scientific``, ``fractional``), a ``"value"`` passed as the first positional
    argument, and optional ``"options"`` forwarded as keyword arguments.

    Examples:
        ```pycon
        >>> humanize_batch([
        ...     {"type": "intcomma", "value": 1000000},
        ...     {"type": "naturalsize", "value": 1500},
        ...     {"type": "ordinal", "value": 21},
        ... ])
        ['1,000,000', '1.5 kB', '21st']
        >>> humanize_batch([
        ...     {"type": "intcomma", "value": 1000},
        ...     {"type": "unsupported", "value": 100},
        ...     {"type": "ordinal", "value": 3},
        ... ], errors="ignore")
        ['1,000', None, '3rd']
        >>> humanize_batch([{"type": "ordinal", "value": 2}], errors="collect")
        [{'index': 0, 'ok': True, 'result': '2nd'}]

        ```

    Args:
        items: Any iterable of item dicts (list, tuple, generator, ...).
        errors: ``"raise"`` propagates the first item error; ``"ignore"`` puts
            ``None`` in place of failed items; ``"collect"`` returns a result
            dict (``index``, ``ok``, ``result`` or ``error``) for every item.

    Returns:
        list: One result per input item, in input order.

    Raises:
        ValueError: If ``errors`` is not a supported mode (checked before the
            input is consumed), or, in ``"raise"`` mode, for invalid items.
        TypeError: In ``"raise"`` mode, for structurally invalid items.
    """
    if not isinstance(errors, str) or errors not in _ERROR_MODES:
        modes = ", ".join(map(repr, _ERROR_MODES))
        msg = f"errors must be one of {modes}, got {errors!r}"
        raise ValueError(msg)

    results: list[Any] = []
    # Exceptions raised by the iterator itself happen outside the try block
    # below, so they always propagate.
    for index, item in enumerate(items):
        try:
            func, value, options = _resolve(item)
            result = func(value, **options)
        except Exception as exc:
            if errors == "raise":
                raise
            if errors == "ignore":
                results.append(None)
            else:
                results.append(
                    {
                        "index": index,
                        "ok": False,
                        "error": {"type": type(exc).__name__, "message": str(exc)},
                    }
                )
            continue

        if errors == "collect":
            results.append({"index": index, "ok": True, "result": result})
        else:
            results.append(result)
    return results
