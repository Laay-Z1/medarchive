"""Регистрация, вход и смена пароля."""

from __future__ import annotations

import hashlib
import hmac
import secrets
import sqlite3


from . import validators

ITERATIONS = 260_000
ALGORITHM = "pbkdf2_sha256"


class AuthError(RuntimeError):
    """Ошибка авторизации, текст показывается пользователю."""


def hash_password(password: str, salt: bytes | None = None, iterations: int = ITERATIONS) -> str:
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return f"{ALGORITHM}${iterations}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        algorithm, iterations, salt_hex, digest_hex = stored_hash.split("$")
        if algorithm != ALGORITHM:
            return False
        digest = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            bytes.fromhex(salt_hex),
            int(iterations),
        )
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(digest.hex(), digest_hex)


def get_user(conn: sqlite3.Connection, user_id: int) -> sqlite3.Row | None:
    return conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()


def register(
    conn: sqlite3.Connection,
    login: str,
    password: str,
    password_repeat: str,
    full_name: str,
    birth_date: str = "",
    phone: str = "",
) -> sqlite3.Row:
    """Создаёт пользователя и возвращает его запись. Данные проверяются."""
    login = validators.validate_login(login)
    validators.validate_password(password, password_repeat)
    full_name = validators.require_text(full_name, "ФИО", max_len=150)
    birth_iso = validators.parse_date(
        birth_date, "Дата рождения", optional=True, not_future=True
    )
    phone_value = validators.normalize_phone(phone, optional=True)

    exists = conn.execute("SELECT 1 FROM users WHERE login = ?", (login,)).fetchone()
    if exists:
        raise AuthError("Пользователь с таким логином уже существует.")

    try:
        cursor = conn.execute(
            """
            INSERT INTO users (login, password_hash, full_name, birth_date, phone)
            VALUES (?, ?, ?, ?, ?)
            """,
            (login, hash_password(password), full_name, birth_iso, phone_value),
        )
    except sqlite3.IntegrityError as exc:
        raise AuthError("Не удалось создать пользователя: логин уже занят.") from exc
    conn.commit()
    return get_user(conn, int(cursor.lastrowid))


def authenticate(conn: sqlite3.Connection, login: str, password: str) -> sqlite3.Row:
    login_value = (login or "").strip()
    user = conn.execute("SELECT * FROM users WHERE login = ?", (login_value,)).fetchone()
    if user is None or not verify_password(password or "", user["password_hash"]):
        raise AuthError("Неверный логин или пароль.")
    return user


def change_password(
    conn: sqlite3.Connection,
    user_id: int,
    current_password: str,
    new_password: str,
    new_password_repeat: str,
) -> None:
    user = get_user(conn, user_id)
    if user is None:
        raise AuthError("Пользователь не найден.")
    if not verify_password(current_password or "", user["password_hash"]):
        raise AuthError("Текущий пароль указан неверно.")
    validators.validate_password(new_password, new_password_repeat)
    conn.execute(
        "UPDATE users SET password_hash = ? WHERE id = ?",
        (hash_password(new_password), user_id),
    )
    conn.commit()
