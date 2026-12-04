"""Tests for humanize.i18n.temporary_locale."""

from __future__ import annotations

import shutil
import threading
from typing import TYPE_CHECKING

import pytest

import humanize
from humanize import i18n

if TYPE_CHECKING:
    from collections.abc import Iterator
    from pathlib import Path

LOCALE_DIR = i18n._get_default_locale_path()
NUMBER = 1_234_567


def _snapshot() -> tuple[str, str]:
    """Observable output for the calling thread's current localisation state."""
    return humanize.intcomma(NUMBER), humanize.apnumber(1)


def _expected(locale: str | None, path: Path | None = None) -> tuple[str, str]:
    """Reference output computed via the existing activate()/deactivate() APIs."""
    previous = i18n._save_state()
    try:
        i18n.activate(locale, path)
        return _snapshot()
    finally:
        i18n._restore_state(previous)


@pytest.fixture(autouse=True)
def _isolate_i18n(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Restore the localisation state and catalog cache after every test."""
    previous = i18n._save_state()
    monkeypatch.setattr(i18n, "_TRANSLATIONS", dict(i18n._TRANSLATIONS))
    try:
        i18n.deactivate()
        try:
            i18n.activate("fr_FR")
            i18n.activate("de_DE")
        except FileNotFoundError:
            pytest.skip("Generate .mo with tox -e compile-translations")
        finally:
            i18n.deactivate()
        yield
    finally:
        i18n._restore_state(previous)


def test_public_api() -> None:
    assert "temporary_locale" in i18n.__all__
    assert humanize.i18n.temporary_locale is i18n.temporary_locale


def test_default_locale_restoration() -> None:
    default = _expected(None)
    french = _expected("fr_FR")
    assert french != default

    with humanize.i18n.temporary_locale("fr_FR") as translation:
        assert _snapshot() == french
        assert translation is i18n.get_translation()
    assert _snapshot() == default


def test_pristine_thread_state_is_restored() -> None:
    def worker() -> None:
        assert i18n._save_state() is i18n._UNSET
        with i18n.temporary_locale("fr_FR"):
            pass
        results.append(i18n._save_state())

    results: list[object] = []
    thread = threading.Thread(target=worker)
    thread.start()
    thread.join()
    assert results == [i18n._UNSET]


def test_explicit_locale_restoration() -> None:
    german = _expected("de_DE")
    french = _expected("fr_FR")

    i18n.activate("de_DE")
    with i18n.temporary_locale("fr_FR"):
        assert _snapshot() == french
    assert _snapshot() == german
    assert i18n._save_state() == "de_DE"


def test_nested_contexts() -> None:
    default = _expected(None)
    french = _expected("fr_FR")
    german = _expected("de_DE")

    with i18n.temporary_locale("fr_FR"):
        outer_result = _snapshot()
        with i18n.temporary_locale("de_DE"):
            inner_result = _snapshot()
            with i18n.temporary_locale(None):
                assert _snapshot() == default
            assert _snapshot() == german
        restored_result = _snapshot()

    assert outer_result == french
    assert inner_result == german
    assert restored_result == outer_result
    assert _snapshot() == default


def test_nested_same_locale() -> None:
    french = _expected("fr_FR")

    with i18n.temporary_locale("fr_FR"):
        with i18n.temporary_locale("fr_FR"):
            assert _snapshot() == french
        assert _snapshot() == french
    assert _snapshot() == _expected(None)


def test_exception_inside_context_restores_and_propagates() -> None:
    german = _expected("de_DE")
    i18n.activate("de_DE")

    class Boom(Exception):
        pass

    with pytest.raises(Boom), i18n.temporary_locale("fr_FR"):
        raise Boom

    assert _snapshot() == german
    assert i18n._save_state() == "de_DE"


def test_failed_activation_propagates_and_preserves_state(tmp_path: Path) -> None:
    german = _expected("de_DE")
    i18n.activate("de_DE")

    with pytest.raises(FileNotFoundError) as excinfo:
        with i18n.temporary_locale("xx_XX", path=tmp_path):
            pytest.fail("body must not run")  # pragma: no cover

    # Same exception type as the existing activate() raises.
    with pytest.raises(type(excinfo.value)):
        i18n.activate("xx_XX", path=tmp_path)
    i18n.activate("de_DE")

    assert _snapshot() == german
    assert i18n._save_state() == "de_DE"
    assert "xx_XX" not in i18n._TRANSLATIONS


def test_failed_activation_without_default_path(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    i18n.activate("de_DE")
    monkeypatch.setattr(i18n, "__spec__", None)
    with pytest.raises(FileNotFoundError, match="cannot determinate"):
        with i18n.temporary_locale("ru_RU"):
            pass  # pragma: no cover
    assert i18n._save_state() == "de_DE"


def test_custom_path_restoration(tmp_path: Path) -> None:
    assert LOCALE_DIR is not None
    german_intcomma = _expected("de_DE")[0]
    # Build a custom catalog directory holding a copy of an existing catalog.
    for name in ("fr_FR", "de_DE"):
        target = tmp_path / name / "LC_MESSAGES"
        target.mkdir(parents=True)
        shutil.copy2(LOCALE_DIR / "fr_FR" / "LC_MESSAGES" / "humanize.mo", target)
    # Drop cached catalogs so both locales are loaded from the custom path.
    i18n._TRANSLATIONS.pop("fr_FR", None)
    i18n._TRANSLATIONS.pop("de_DE", None)

    i18n.activate("fr_FR", path=tmp_path)
    outer_translation = i18n.get_translation()
    outer = _snapshot()

    with i18n.temporary_locale("de_DE", path=tmp_path) as translation:
        assert translation is i18n.get_translation()
        assert translation is i18n._TRANSLATIONS["de_DE"]
        # de_DE separators, but messages from the custom (French) catalog.
        assert humanize.apnumber(1) == outer[1]
        assert humanize.intcomma(NUMBER) == german_intcomma

    assert i18n.get_translation() is outer_translation
    assert _snapshot() == outer


def test_temporary_default_locale() -> None:
    default = _expected(None)
    french = _expected("fr_FR")

    i18n.activate("fr_FR")
    with i18n.temporary_locale(None) as translation:
        assert _snapshot() == default
        assert translation is i18n._TRANSLATIONS[None]
    assert _snapshot() == french


def test_thread_isolation() -> None:
    default = _expected(None)
    french = _expected("fr_FR")
    german = _expected("de_DE")

    i18n.activate("de_DE")
    entered = threading.Event()
    checked = threading.Event()
    results: dict[str, object] = {}

    def worker() -> None:
        try:
            results["initial"] = _snapshot()
            with i18n.temporary_locale("fr_FR"):
                results["inside"] = _snapshot()
                entered.set()
                checked.wait(timeout=10)
            results["after"] = _snapshot()
        finally:
            entered.set()

    thread = threading.Thread(target=worker)
    thread.start()
    assert entered.wait(timeout=10)
    # Worker is inside its context; main thread must still be German.
    results["main_during"] = _snapshot()
    checked.set()
    thread.join(timeout=10)
    assert not thread.is_alive()

    assert results == {
        "initial": default,
        "inside": french,
        "after": default,
        "main_during": german,
    }
    assert _snapshot() == german


def test_existing_api_compatibility() -> None:
    default = _expected(None)
    french = _expected("fr_FR")

    assert i18n.activate("fr_FR") is i18n._TRANSLATIONS["fr_FR"]
    assert _snapshot() == french
    assert i18n.activate("en_GB") is i18n._TRANSLATIONS[None]
    assert _snapshot() == default
    i18n.activate("fr_FR")
    assert i18n.activate(None) is i18n._TRANSLATIONS[None]
    assert _snapshot() == default
    i18n.activate("fr_FR")
    assert i18n.deactivate() is None
    assert _snapshot() == default

    # activate()/deactivate() inside a context are undone on exit.
    i18n.activate("fr_FR")
    with i18n.temporary_locale("de_DE"):
        i18n.deactivate()
        assert _snapshot() == default
    assert _snapshot() == french
