from __future__ import annotations

import pytest

from medarchve import auth
from medarchve.auth import AuthError, hash_password, verify_password
from medarchve.validators import ValidationError


def test_registration_and_authentication(conn, user):
    assert user["login"] == "test_user"
    assert user["full_name"] == "Иванов Иван Иванович"
    assert user["birth_date"] == "1990-01-01"

    authenticated = auth.authenticate(conn, "test_user", "secret1")
    assert int(authenticated["id"]) == int(user["id"])


def test_wrong_password_is_rejected(conn, user):
    with pytest.raises(AuthError):
        auth.authenticate(conn, "test_user", "wrong-password")


def test_unknown_login_is_rejected(conn, user):
    with pytest.raises(AuthError):
        auth.authenticate(conn, "nobody", "secret1")


def test_duplicate_login_is_rejected(conn, user):
    with pytest.raises(AuthError):
        auth.register(
            conn,
            login="test_user",
            password="secret1",
            password_repeat="secret1",
            full_name="Другой Пользователь",
        )


def test_password_is_stored_as_hash(conn, user):
    assert user["password_hash"] != "secret1"
    assert "secret1" not in user["password_hash"]
    assert verify_password("secret1", user["password_hash"])
    assert not verify_password("secret2", user["password_hash"])


def test_hash_is_salted():
    first = hash_password("same-password")
    second = hash_password("same-password")
    assert first != second
    assert verify_password("same-password", first)
    assert verify_password("same-password", second)


def test_password_change_flow(conn, user):
    with pytest.raises(AuthError):
        auth.change_password(conn, int(user["id"]), "wrong", "newpass1", "newpass1")

    auth.change_password(conn, int(user["id"]), "secret1", "newpass1", "newpass1")

    with pytest.raises(AuthError):
        auth.authenticate(conn, "test_user", "secret1")
    assert auth.authenticate(conn, "test_user", "newpass1")


def test_short_password_is_rejected(conn):
    with pytest.raises(ValidationError):
        auth.register(
            conn,
            login="new_user",
            password="123",
            password_repeat="123",
            full_name="Новый Пользователь",
        )


def test_password_mismatch_is_rejected(conn):
    with pytest.raises(ValidationError):
        auth.register(
            conn,
            login="new_user",
            password="secret1",
            password_repeat="secret2",
            full_name="Новый Пользователь",
        )


def test_invalid_login_is_rejected(conn):
    with pytest.raises(ValidationError):
        auth.register(
            conn,
            login="кириллица",
            password="secret1",
            password_repeat="secret1",
            full_name="Новый Пользователь",
        )


def test_future_birth_date_is_rejected(conn):
    with pytest.raises(ValidationError):
        auth.register(
            conn,
            login="new_user",
            password="secret1",
            password_repeat="secret1",
            full_name="Новый Пользователь",
            birth_date="01.01.2999",
        )
