"""Tests for humanize_batch."""

from __future__ import annotations

import copy
import datetime as dt
from typing import Any

import pytest

import humanize
from humanize import filesize, number, time
from humanize.batch import humanize_batch as module_humanize_batch

SUPPORTED = {
    "intcomma": humanize.intcomma,
    "intword": humanize.intword,
    "ordinal": humanize.ordinal,
    "naturalsize": humanize.naturalsize,
    "naturaldelta": humanize.naturaldelta,
    "precisedelta": humanize.precisedelta,
    "scientific": humanize.scientific,
    "fractional": humanize.fractional,
}


def test_public_api() -> None:
    assert "humanize_batch" in humanize.__all__
    assert humanize.humanize_batch is module_humanize_batch


def test_spec_example() -> None:
    assert humanize.humanize_batch(
        [
            {"type": "intcomma", "value": 1000000},
            {"type": "naturalsize", "value": 1500},
            {"type": "ordinal", "value": 21},
        ]
    ) == ["1,000,000", "1.5 kB", "21st"]


def test_spec_example_ignore() -> None:
    assert humanize.humanize_batch(
        [
            {"type": "intcomma", "value": 1000},
            {"type": "unsupported", "value": 100},
            {"type": "ordinal", "value": 3},
        ],
        errors="ignore",
    ) == ["1,000", None, "3rd"]


@pytest.mark.parametrize(
    "kind, value, options, expected",
    [
        ("intcomma", 1234567, {}, "1,234,567"),
        ("intcomma", 1234.5678, {"ndigits": 2}, "1,234.57"),
        ("intword", 1_200_000, {}, "1.2 million"),
        ("intword", 1_234_000, {"format": "%.3f"}, "1.234 million"),
        ("ordinal", 2, {}, "2nd"),
        ("ordinal", 103, {"gender": "female"}, "103rd"),
        ("naturalsize", 3000, {}, "3.0 kB"),
        ("naturalsize", 3000, {"binary": True}, "2.9 KiB"),
        ("naturalsize", 1_500_000, {"precision": 2}, "1.50 MB"),
        ("naturaldelta", dt.timedelta(seconds=30), {}, "30 seconds"),
        ("naturaldelta", dt.timedelta(days=400), {"months": False}, "1 year, 35 days"),
        ("precisedelta", dt.timedelta(seconds=3633), {}, "1 hour and 33 seconds"),
        (
            "precisedelta",
            dt.timedelta(seconds=3633),
            {"minimum_unit": "minutes", "format": "%.1f"},
            "1 hour and 0.6 minutes",
        ),
        ("scientific", 500, {}, "5.00 x 10²"),
        ("scientific", 500, {"precision": 1}, "5.0 x 10²"),
        ("fractional", 0.5, {}, "1/2"),
        ("fractional", 1.25, {}, "1 1/4"),
    ],
)
def test_supported_types(
    kind: str, value: object, options: dict[str, Any], expected: str
) -> None:
    item: dict[str, Any] = {"type": kind, "value": value}
    if options:
        item["options"] = options
    result = humanize.humanize_batch([item])
    assert result == [expected]
    # Matches calling the underlying function directly.
    assert result == [SUPPORTED[kind](value, **options)]


@pytest.mark.parametrize(
    "kind, module",
    [
        ("intcomma", number),
        ("intword", number),
        ("ordinal", number),
        ("naturalsize", filesize),
        ("naturaldelta", time),
        ("precisedelta", time),
        ("scientific", number),
        ("fractional", number),
    ],
)
def test_dispatches_to_existing_function(
    monkeypatch: pytest.MonkeyPatch, kind: str, module: object
) -> None:
    calls: list[tuple[tuple[Any, ...], dict[str, Any]]] = []
    sentinel_value = object()
    options = {"some": [1, 2], "other": {"nested": True}}

    def fake(*args: Any, **kwargs: Any) -> str:
        calls.append((args, kwargs))
        return "faked"

    monkeypatch.setattr(module, kind, fake)
    result = humanize.humanize_batch(
        [{"type": kind, "value": sentinel_value, "options": options}]
    )
    assert result == ["faked"]
    assert len(calls) == 1
    args, kwargs = calls[0]
    assert args == (sentinel_value,)
    assert args[0] is sentinel_value
    assert kwargs == options
    # Nested option values are passed through as-is, not copied.
    assert kwargs["some"] is options["some"]


def test_options_default_to_empty(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[dict[str, Any]] = []

    def fake(value: object, **kwargs: Any) -> str:
        seen.append(kwargs)
        return "x"

    monkeypatch.setattr(number, "ordinal", fake)
    humanize.humanize_batch([{"type": "ordinal", "value": 1}])
    assert seen == [{}]


@pytest.mark.parametrize("errors", ["raise", "ignore", "collect"])
@pytest.mark.parametrize("make_input", [list, tuple, iter, lambda x: (i for i in x)])
def test_empty_input(errors: str, make_input: Any) -> None:
    assert humanize.humanize_batch(make_input([]), errors=errors) == []


def test_iterables() -> None:
    items = [{"type": "ordinal", "value": n} for n in range(1, 5)]
    expected = ["1st", "2nd", "3rd", "4th"]
    assert humanize.humanize_batch(items) == expected
    assert humanize.humanize_batch(tuple(items)) == expected
    assert humanize.humanize_batch(item for item in items) == expected
    assert humanize.humanize_batch(iter(items)) == expected


def test_generator_consumed_lazily_in_order() -> None:
    log: list[str] = []

    def gen() -> Any:
        for n in (3, 1, 2):
            log.append(f"yield {n}")
            yield {"type": "ordinal", "value": n}

    assert humanize.humanize_batch(gen()) == ["3rd", "1st", "2nd"]
    assert log == ["yield 3", "yield 1", "yield 2"]


def test_order_preserved_mixed_types() -> None:
    items = [
        {"type": "scientific", "value": 1000},
        {"type": "ordinal", "value": 11},
        {"type": "intcomma", "value": 10_000},
        {"type": "fractional", "value": 0.25},
        {"type": "naturalsize", "value": 10},
    ]
    assert humanize.humanize_batch(items) == [
        "1.00 x 10³",
        "11th",
        "10,000",
        "1/4",
        "10 Bytes",
    ]


@pytest.mark.parametrize("errors", ["raise", "ignore", "collect"])
def test_input_not_modified(errors: str) -> None:
    options = {"binary": True, "format": "%.2f"}
    items = [
        {"type": "naturalsize", "value": 3000, "options": options},
        {"type": "ordinal", "value": 1},
        {"type": "precisedelta", "value": 61, "options": {"suppress": ["minutes"]}},
    ]
    if errors != "raise":
        items.append({"type": "bogus", "value": 1, "options": {"x": [1]}})
    snapshot = copy.deepcopy(items)
    ids = [id(item) for item in items]
    option_ids = [id(item.get("options")) for item in items]

    humanize.humanize_batch(items, errors=errors)

    assert items == snapshot
    assert [id(item) for item in items] == ids
    assert [id(item.get("options")) for item in items] == option_ids
    assert "options" not in items[1]


@pytest.mark.parametrize(
    "item, exc",
    [
        ({"type": "nope", "value": 1}, ValueError),
        ({"type": "", "value": 1}, ValueError),
        ({"type": "Intcomma", "value": 1}, ValueError),
        ({"value": 1}, ValueError),
        ({"type": "intcomma"}, ValueError),
        ({}, ValueError),
        ({"type": "intcomma", "value": 1, "extra": 2}, ValueError),
        ({"type": "intcomma", "value": 1, "option": {}}, ValueError),
        ({"type": 1, "value": 1}, TypeError),
        ({"type": None, "value": 1}, TypeError),
        ({"type": "intcomma", "value": 1, "options": None}, TypeError),
        ({"type": "intcomma", "value": 1, "options": [("ndigits", 1)]}, TypeError),
        ({"type": "intcomma", "value": 1, "options": {1: 2}}, TypeError),
        (["intcomma", 1], TypeError),
        (None, TypeError),
        ("intcomma", TypeError),
    ],
)
def test_invalid_items_raise(item: Any, exc: type[Exception]) -> None:
    with pytest.raises(exc):
        humanize.humanize_batch([item])


def test_unsupported_type_message() -> None:
    with pytest.raises(ValueError, match="unsupported type 'metric'"):
        humanize.humanize_batch([{"type": "metric", "value": 1}])


def test_unknown_field_message() -> None:
    with pytest.raises(ValueError, match="unknown item field"):
        humanize.humanize_batch([{"type": "ordinal", "value": 1, "extra": 1}])


def test_invalid_options_forwarded_error_propagates() -> None:
    with pytest.raises(TypeError):
        humanize.humanize_batch(
            [{"type": "ordinal", "value": 1, "options": {"nope": True}}]
        )


def test_raise_mode_stops_at_first_error() -> None:
    consumed: list[int] = []

    def gen() -> Any:
        for i, item in enumerate(
            [
                {"type": "ordinal", "value": 1},
                {"type": "bad", "value": 2},
                {"type": "ordinal", "value": 3},
            ]
        ):
            consumed.append(i)
            yield item

    with pytest.raises(ValueError, match="bad"):
        humanize.humanize_batch(gen())
    assert consumed == [0, 1]


def test_raise_is_default() -> None:
    with pytest.raises(ValueError):
        humanize.humanize_batch([{"type": "bad", "value": 1}])


def test_formatter_exception_propagates_unchanged(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class CustomError(Exception):
        pass

    def boom(value: object) -> str:
        raise CustomError(value)

    monkeypatch.setattr(number, "fractional", boom)
    with pytest.raises(CustomError):
        humanize.humanize_batch([{"type": "fractional", "value": 1}])


def test_ignore_mode() -> None:
    items = [
        {"type": "bad", "value": 1},
        {"type": "ordinal", "value": 1},
        {"value": 1},
        {"type": "intcomma", "value": 1, "options": {"bogus": 1}},
        "not a dict",
        {"type": "intcomma", "value": 1000},
    ]
    assert humanize.humanize_batch(items, errors="ignore") == [
        None,
        "1st",
        None,
        None,
        None,
        "1,000",
    ]


def test_collect_mode() -> None:
    items = [
        {"type": "intcomma", "value": 1000},
        {"type": "unsupported", "value": 100},
        {"type": 5, "value": 1},
        {"type": "ordinal", "value": 3},
    ]
    result = humanize.humanize_batch(items, errors="collect")
    assert result[0] == {"index": 0, "ok": True, "result": "1,000"}
    assert result[1]["index"] == 1
    assert result[1]["ok"] is False
    assert set(result[1]) == {"index", "ok", "error"}
    assert set(result[1]["error"]) == {"type", "message"}
    assert result[1]["error"]["type"] == "ValueError"
    assert "unsupported" in result[1]["error"]["message"]
    assert result[2]["ok"] is False
    assert result[2]["error"]["type"] == "TypeError"
    assert result[3] == {"index": 3, "ok": True, "result": "3rd"}
    assert len(result) == len(items)


def test_collect_mode_custom_exception(monkeypatch: pytest.MonkeyPatch) -> None:
    class MyError(Exception):
        pass

    def boom(value: object) -> str:
        msg = f"cannot format {value}"
        raise MyError(msg)

    monkeypatch.setattr(number, "fractional", boom)
    result = humanize.humanize_batch(
        [{"type": "fractional", "value": 7}], errors="collect"
    )
    assert result == [
        {
            "index": 0,
            "ok": False,
            "error": {"type": "MyError", "message": "cannot format 7"},
        }
    ]


def test_collect_indexes_zero_based_with_generator() -> None:
    gen = ({"type": "ordinal", "value": n} for n in range(3))
    result = humanize.humanize_batch(gen, errors="collect")
    assert [r["index"] for r in result] == [0, 1, 2]
    assert all(r["ok"] for r in result)


@pytest.mark.parametrize("errors", ["RAISE", "strict", "", None, 1, "collect "])
def test_invalid_errors_mode_before_consuming(errors: Any) -> None:
    consumed = []

    def gen() -> Any:
        consumed.append(True)
        yield {"type": "ordinal", "value": 1}

    with pytest.raises(ValueError, match="errors must be one of"):
        humanize.humanize_batch(gen(), errors=errors)
    assert consumed == []


def test_errors_is_keyword_only() -> None:
    with pytest.raises(TypeError):
        humanize.humanize_batch([], "ignore")  # type: ignore[misc]


@pytest.mark.parametrize("errors", ["raise", "ignore", "collect"])
def test_iterator_exception_propagates(errors: str) -> None:
    class IterError(Exception):
        pass

    def gen() -> Any:
        yield {"type": "ordinal", "value": 1}
        msg = "iterator broke"
        raise IterError(msg)

    with pytest.raises(IterError, match="iterator broke"):
        humanize.humanize_batch(gen(), errors=errors)


@pytest.mark.parametrize("errors", ["raise", "ignore", "collect"])
def test_non_iterable_input_raises(errors: str) -> None:
    with pytest.raises(TypeError):
        humanize.humanize_batch(5, errors=errors)  # type: ignore[arg-type]


@pytest.mark.parametrize("errors", ["raise", "ignore", "collect"])
@pytest.mark.parametrize("exc_type", [KeyboardInterrupt, SystemExit, GeneratorExit])
def test_base_exceptions_not_caught(
    monkeypatch: pytest.MonkeyPatch, errors: str, exc_type: type[BaseException]
) -> None:
    def boom(value: object) -> str:
        raise exc_type

    monkeypatch.setattr(number, "ordinal", boom)
    with pytest.raises(exc_type):
        humanize.humanize_batch([{"type": "ordinal", "value": 1}], errors=errors)


def test_localization() -> None:
    items = [
        {"type": "intcomma", "value": 1_000_000},
        {"type": "intword", "value": 1_200_000},
        {"type": "ordinal", "value": 2},
        {"type": "naturaldelta", "value": dt.timedelta(seconds=30)},
    ]
    try:
        humanize.activate("de_DE")
        expected = [
            humanize.intcomma(1_000_000),
            humanize.intword(1_200_000),
            humanize.ordinal(2),
            humanize.naturaldelta(dt.timedelta(seconds=30)),
        ]
        result = humanize.humanize_batch(items)
    finally:
        humanize.deactivate()

    assert result == expected
    assert result[0] == "1.000.000"
    assert result[1] == "1,2 Millionen"
    # Back to English after deactivation.
    assert humanize.humanize_batch(items[:1]) == ["1,000,000"]


def test_backward_compatibility() -> None:
    # Existing functions are untouched and still exported.
    for name in SUPPORTED:
        assert name in humanize.__all__
        assert callable(getattr(humanize, name))
    assert humanize.intcomma(1000) == "1,000"
    assert humanize.naturalsize(1500) == "1.5 kB"
    assert humanize.ordinal(21) == "21st"
