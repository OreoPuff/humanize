"""Tests for range humanizing."""

from __future__ import annotations

import gettext
import math

import pytest

import humanize
from humanize import naturalrange


@pytest.mark.parametrize(
    "args, kwargs, expected",
    [
        ((1000, 2000), {}, "1,000–2,000"),
        ((1_200_000, 3_500_000), {"mode": "word"}, "1.2–3.5 million"),
        (
            (1_200_000, 3_500_000),
            {"mode": "word", "compact": False},
            "1.2 million–3.5 million",
        ),
        ((900_000, 1_200_000), {"mode": "word"}, "900,000–1.2 million"),
        ((1500, 2500), {"mode": "filesize"}, "1.5–2.5 kB"),
        ((1024, 2048), {"mode": "binary"}, "1.0–2.0 KiB"),
        ((1000, 1000), {}, "1,000"),
        ((-2000, -1000), {}, "-2,000–-1,000"),
        ((1000, 2000), {"separator": " to "}, "1,000 to 2,000"),
    ],
)
def test_examples(args: tuple[float, float], kwargs: dict, expected: str) -> None:
    assert naturalrange(*args, **kwargs) == expected


def test_start_greater_than_end() -> None:
    with pytest.raises(ValueError, match="greater than"):
        naturalrange(2000, 1000)


def test_public_api() -> None:
    assert "naturalrange" in humanize.__all__
    assert humanize.naturalrange is naturalrange


@pytest.mark.parametrize(
    "args, kwargs, expected",
    [
        # Different scale words are both kept.
        ((1_200_000, 3_500_000_000), {"mode": "word"}, "1.2 million–3.5 billion"),
        ((500, 1500), {"mode": "filesize"}, "500 Bytes–1.5 kB"),
        ((1500, 2_500_000), {"mode": "filesize"}, "1.5 kB–2.5 MB"),
        ((1000, 2_000_000), {"mode": "binary"}, "1000 Bytes–1.9 MiB"),
        ((1, 2), {"mode": "filesize"}, "1 Byte–2 Bytes"),
        # Shared byte label collapses like any other label.
        ((100, 200), {"mode": "filesize"}, "100–200 Bytes"),
        # compact=False never removes labels.
        ((1500, 2500), {"mode": "filesize", "compact": False}, "1.5 kB–2.5 kB"),
    ],
)
def test_mixed_and_shared_labels(
    args: tuple[float, float], kwargs: dict, expected: str
) -> None:
    assert naturalrange(*args, **kwargs) == expected


@pytest.mark.parametrize(
    "value, mode, expected",
    [
        (1000, "number", "1,000"),
        (2.5, "number", "2.5"),
        (1_200_000, "word", "1.2 million"),
        (1500, "filesize", "1.5 kB"),
        (2048, "binary", "2.0 KiB"),
        (0, "number", "0"),
    ],
)
def test_identical_endpoints(value: float, mode: str, expected: str) -> None:
    assert naturalrange(value, value, mode=mode) == expected


def test_identical_endpoints_int_and_float() -> None:
    assert naturalrange(1000, 1000.0) == "1,000"


@pytest.mark.parametrize(
    "args, kwargs, expected",
    [
        ((1_200_000, 1_210_000), {"mode": "word"}, "1.2–1.2 million"),
        ((1500, 1520), {"mode": "filesize"}, "1.5–1.5 kB"),
        ((1024, 1030), {"mode": "binary", "precision": 0}, "1–1 KiB"),
        ((1_000_000, 1_000_001), {"mode": "word", "compact": False},
         "1.0 million–1.0 million"),
    ],
)
def test_distinct_endpoints_same_rounded_output(
    args: tuple[float, float], kwargs: dict, expected: str
) -> None:
    assert naturalrange(*args, **kwargs) == expected


@pytest.mark.parametrize(
    "args, kwargs, expected",
    [
        ((-3_500_000, -1_200_000), {"mode": "word"}, "-3.5–-1.2 million"),
        ((-2500, -1500), {"mode": "filesize"}, "-2.5–-1.5 kB"),
        ((-2048, -1024), {"mode": "binary"}, "-2.0–-1.0 KiB"),
        ((-1000, -1000), {}, "-1,000"),
        ((-2.5, -1.25), {}, "-2.5–-1.25"),
    ],
)
def test_negative_ranges(
    args: tuple[float, float], kwargs: dict, expected: str
) -> None:
    assert naturalrange(*args, **kwargs) == expected


@pytest.mark.parametrize(
    "args, kwargs, expected",
    [
        ((-1000, 1000), {}, "-1,000–1,000"),
        ((-1_500_000, 2_500_000), {"mode": "word"}, "-1.5–2.5 million"),
        ((-500, 1_200_000), {"mode": "word"}, "-500–1.2 million"),
        ((-1500, 2500), {"mode": "filesize"}, "-1.5–2.5 kB"),
        ((-1, 1), {"mode": "filesize"}, "-1–1 Byte"),
        ((-1, 2), {"mode": "filesize"}, "-1 Byte–2 Bytes"),
        ((0, 1000), {}, "0–1,000"),
    ],
)
def test_ranges_crossing_zero(
    args: tuple[float, float], kwargs: dict, expected: str
) -> None:
    assert naturalrange(*args, **kwargs) == expected


@pytest.mark.parametrize(
    "args, kwargs, expected",
    [
        ((1_234_567, 3_456_789), {"mode": "word", "precision": 0}, "1–3 million"),
        ((1_234_567, 3_456_789), {"mode": "word", "precision": 3},
         "1.235–3.457 million"),
        ((1234, 5678), {"mode": "filesize", "precision": 2}, "1.23–5.68 kB"),
        ((1234, 5678), {"mode": "binary", "precision": 6},
         "1.205078–5.544922 KiB"),
        # precision is not applied in number mode.
        ((1.23456, 2.5), {"precision": 0}, "1.23456–2.5"),
        ((1000, 2000), {"precision": 6}, "1,000–2,000"),
    ],
)
def test_precision(args: tuple[float, float], kwargs: dict, expected: str) -> None:
    assert naturalrange(*args, **kwargs) == expected


def test_number_mode_never_compacts() -> None:
    assert naturalrange(1000, 2000, compact=True) == "1,000–2,000"
    assert naturalrange(1000, 2000, compact=False) == "1,000–2,000"


@pytest.mark.parametrize(
    "start, end",
    [
        ("1000", 2000),
        (1000, "2000"),
        (True, 2),
        (0, False),
        (None, 1),
        (1, [2]),
        (1, 2j),
    ],
)
def test_invalid_value_types(start: object, end: object) -> None:
    with pytest.raises(TypeError):
        naturalrange(start, end)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "start, end",
    [
        (math.nan, 1),
        (1, math.nan),
        (-math.inf, 1),
        (1, math.inf),
    ],
)
def test_non_finite_values(start: float, end: float) -> None:
    with pytest.raises(ValueError, match="finite"):
        naturalrange(start, end)


@pytest.mark.parametrize("mode", ["", "gnu", "Number", "words", None, 1])
def test_invalid_mode(mode: object) -> None:
    with pytest.raises(ValueError, match="mode"):
        naturalrange(1, 2, mode=mode)  # type: ignore[arg-type]


@pytest.mark.parametrize("precision", [-1, 7, 1.0, True, False, "1", None])
def test_invalid_precision(precision: object) -> None:
    with pytest.raises(ValueError, match="precision"):
        naturalrange(1, 2, mode="word", precision=precision)  # type: ignore[arg-type]


@pytest.mark.parametrize("precision", [0, 6])
def test_precision_bounds(precision: int) -> None:
    assert naturalrange(1, 2, precision=precision) == "1–2"


@pytest.mark.parametrize("separator", [None, 1, b"-", ["-"]])
def test_invalid_separator(separator: object) -> None:
    with pytest.raises(TypeError, match="separator"):
        naturalrange(1, 2, separator=separator)  # type: ignore[arg-type]


def test_empty_separator() -> None:
    assert naturalrange(1, 2, separator="") == "12"


class _FakeTranslations(gettext.NullTranslations):
    """Minimal catalog so localization tests do not need compiled .mo files."""

    def __init__(self, messages: dict[str, str], plurals: dict[str, str]) -> None:
        super().__init__()
        self.messages = messages
        self.plurals = plurals

    def gettext(self, message: str) -> str:
        return self.messages.get(message, message)

    def ngettext(self, msgid1: str, msgid2: str, n: int) -> str:
        if n == 1:
            return self.messages.get(msgid1, msgid1)
        return self.plurals.get(msgid1, msgid2)

    def pgettext(self, context: str, message: str) -> str:
        return self.gettext(message)


@pytest.fixture
def german(monkeypatch: pytest.MonkeyPatch):  # noqa: ANN201
    catalog = _FakeTranslations(
        {"million": "Million", "billion": "Milliarde", "%d Bytes": "%d Bytes"},
        {"million": "Millionen", "billion": "Milliarden"},
    )
    monkeypatch.setitem(humanize.i18n._TRANSLATIONS, "de_DE", catalog)
    humanize.activate("de_DE")
    yield
    humanize.deactivate()


@pytest.fixture
def french(monkeypatch: pytest.MonkeyPatch):  # noqa: ANN201
    catalog = _FakeTranslations(
        {"million": "million", "kB": "Ko", "KiB": "Kio", "%d Bytes": "%d octets"},
        {"million": "millions"},
    )
    monkeypatch.setitem(humanize.i18n._TRANSLATIONS, "fr_FR", catalog)
    humanize.activate("fr_FR")
    yield
    humanize.deactivate()


@pytest.mark.usefixtures("german")
def test_localization_german() -> None:
    assert naturalrange(1000, 2000) == "1.000–2.000"
    assert naturalrange(1.5, 2.25) == "1,5–2,25"
    assert naturalrange(1_200_000, 3_500_000, mode="word") == "1,2–3,5 Millionen"
    assert naturalrange(900_000, 1_200_000, mode="word") == "900.000–1,2 Millionen"
    assert (
        naturalrange(1_200_000, 3_500_000, mode="word", compact=False)
        == "1,2 Millionen–3,5 Millionen"
    )
    # Singular and plural labels differ, so neither is removed.
    assert (
        naturalrange(1_000_000, 3_500_000, mode="word")
        == "1,0 Million–3,5 Millionen"
    )
    assert naturalrange(-1_500_000, 2_500_000, mode="word") == "-1,5–2,5 Millionen"


@pytest.mark.usefixtures("french")
def test_localization_french() -> None:
    assert naturalrange(1000, 2000) == "1 000–2 000"
    assert naturalrange(1500, 2500, mode="filesize") == "1.5–2.5 Ko"
    assert naturalrange(1024, 2048, mode="binary") == "1.0–2.0 Kio"
    assert naturalrange(100, 200, mode="filesize") == "100–200 octets"
    assert naturalrange(500, 1500, mode="filesize") == "500 octets–1.5 Ko"
    assert naturalrange(1_200_000, 3_500_000, mode="word") == "1,2–3,5 millions"


def test_localization_restored_after_deactivate() -> None:
    humanize.deactivate()
    assert naturalrange(1_200_000, 3_500_000, mode="word") == "1.2–3.5 million"
