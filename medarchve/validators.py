"""Проверка и нормализация пользовательского ввода."""

from __future__ import annotations
import re
from datetime import date, datetime

DATE_FORMAT = "%d.%m.%Y"
ISO_FORMAT = "%Y-%m-%d"
EMPTY_VALUE = "—"

LOGIN_RE = re.compile(r"^[A-Za-z0-9_.-]{3,32}$")
PHONE_RE = re.compile(r"^\+?[\d\s()\-]{7,25}$")


class ValidationError(ValueError):
    """Ошибка проверки введённых данных, текст показывается пользователю."""


def require_text(value: str | None, field: str, max_len: int = 500) -> str:
    text = (value or "").strip()
    if not text:
        raise ValidationError(f"Поле «{field}» обязательно для заполнения.")
    if len(text) > max_len:
        raise ValidationError(f"Поле «{field}» не должно превышать {max_len} символов.")
    return text


def optional_text(value: str | None, field: str, max_len: int = 2000) -> str | None:
    text = (value or "").strip()
    if not text:
        return None
    if len(text) > max_len:
        raise ValidationError(f"Поле «{field}» не должно превышать {max_len} символов.")
    return text


def validate_login(value: str | None) -> str:
    login = (value or "").strip()
    if not LOGIN_RE.match(login):
        raise ValidationError(
            "Логин должен содержать 3–32 символа: латинские буквы, цифры, «_», «.» или «-»."
        )
    return login


def validate_password(password: str | None, repeat: str | None = None) -> str:
    value = password or ""
    if len(value) < 6:
        raise ValidationError("Пароль должен содержать не менее 6 символов.")
    if len(value) > 128:
        raise ValidationError("Пароль не должен превышать 128 символов.")
    if repeat is not None and value != repeat:
        raise ValidationError("Пароли не совпадают.")
    return value


def normalize_phone(value: str | None, optional: bool = True) -> str | None:
    text = (value or "").strip()
    if not text:
        if optional:
            return None
        raise ValidationError("Укажите контактный телефон.")
    digits = re.sub(r"\D", "", text)
    if not PHONE_RE.match(text) or not 10 <= len(digits) <= 15:
        raise ValidationError(
            "Телефон должен содержать 10–15 цифр, например +7 (999) 123-45-67."
        )
    return text


def parse_date(
    value: str | None,
    field: str,
    optional: bool = False,
    not_future: bool = False,
) -> str | None:
    """Переводит дату из формата ДД.ММ.ГГГГ (или ГГГГ-ММ-ДД) в ISO для хранения."""
    text = (value or "").strip()
    if not text:
        if optional:
            return None
        raise ValidationError(f"Укажите дату: «{field}».")
    parsed: date | None = None
    for fmt in (DATE_FORMAT, ISO_FORMAT):
        try:
            parsed = datetime.strptime(text, fmt).date()
            break
        except ValueError:
            continue
    if parsed is None:
        raise ValidationError(f"Поле «{field}» должно быть датой в формате ДД.ММ.ГГГГ.")
    if not_future and parsed > date.today():
        raise ValidationError(f"«{field}» не может быть позже сегодняшнего дня.")
    if parsed.year < 1900:
        raise ValidationError(f"Поле «{field}» указано некорректно.")
    return parsed.isoformat()


def format_date(value: str | None, empty: str = EMPTY_VALUE) -> str:
    if not value:
        return empty
    try:
        return datetime.strptime(value[:10], ISO_FORMAT).strftime(DATE_FORMAT)
    except ValueError:
        return value


def today_iso() -> str:
    return date.today().isoformat()


def days_until(value: str | None) -> int | None:
    if not value:
        return None
    try:
        target = datetime.strptime(value[:10], ISO_FORMAT).date()
    except ValueError:
        return None
    return (target - date.today()).days


def human_days(value: str | None) -> str:
    """Понятная подпись к дате: «сегодня», «через 3 дн.», «5 дн. назад»."""
    delta = days_until(value)
    if delta is None:
        return ""
    if delta == 0:
        return "сегодня"
    if delta == 1:
        return "завтра"
    if delta == -1:
        return "вчера"
    if delta > 1:
        return f"через {delta} дн."
    return f"{abs(delta)} дн. назад"


def validate_period(
    start_iso: str | None,
    end_iso: str | None,
    start_field: str = "Дата начала",
    end_field: str = "Дата окончания",
) -> None:
    if start_iso and end_iso and end_iso < start_iso:
        raise ValidationError(f"«{end_field}» не может быть раньше, чем «{start_field}».")
