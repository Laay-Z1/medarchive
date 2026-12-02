from __future__ import annotations

from datetime import date, timedelta

import pytest

from medarchve import validators
from medarchve.validators import ValidationError


def test_parse_date_accepts_both_formats():
    assert validators.parse_date("02.03.2026", "Дата") == "2026-03-02"
    assert validators.parse_date("2026-03-02", "Дата") == "2026-03-02"


def test_parse_date_rejects_invalid_value():
    with pytest.raises(ValidationError):
        validators.parse_date("32.13.2026", "Дата посещения")


def test_parse_date_optional():
    assert validators.parse_date("", "Дата", optional=True) is None
    with pytest.raises(ValidationError):
        validators.parse_date("", "Дата")


def test_parse_date_not_future():
    future = (date.today() + timedelta(days=1)).strftime("%d.%m.%Y")
    with pytest.raises(ValidationError):
        validators.parse_date(future, "Дата рождения", not_future=True)


def test_format_date_roundtrip():
    assert validators.format_date("2026-03-02") == "02.03.2026"
    assert validators.format_date(None) == "—"
    assert validators.format_date(None, "нет") == "нет"


def test_phone_validation():
    assert validators.normalize_phone("+7 (999) 123-45-67") == "+7 (999) 123-45-67"
    assert validators.normalize_phone("") is None
    with pytest.raises(ValidationError):
        validators.normalize_phone("123")


def test_login_validation():
    assert validators.validate_login(" demo.user-1 ") == "demo.user-1"
    for invalid in ("ab", "кириллица", "user name", "a" * 33):
        with pytest.raises(ValidationError):
            validators.validate_login(invalid)


def test_password_validation():
    assert validators.validate_password("secret1", "secret1") == "secret1"
    with pytest.raises(ValidationError):
        validators.validate_password("12345")
    with pytest.raises(ValidationError):
        validators.validate_password("secret1", "secret2")


def test_require_text():
    assert validators.require_text("  текст  ", "Поле") == "текст"
    with pytest.raises(ValidationError):
        validators.require_text("   ", "Поле")


def test_period_validation():
    validators.validate_period("2026-01-01", "2026-02-01")
    with pytest.raises(ValidationError):
        validators.validate_period("2026-02-01", "2026-01-01")


def test_human_days():
    today = date.today().isoformat()
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    assert validators.human_days(today) == "сегодня"
    assert validators.human_days(tomorrow) == "завтра"
    assert validators.human_days(yesterday) == "вчера"
