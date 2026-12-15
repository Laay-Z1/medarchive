"""Подключение к SQLite и инициализация схемы."""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = PROJECT_ROOT / "data" / "medarchve.db"
SCHEMA_PATH = Path(__file__).with_name("schema.sql")


class DatabaseError(RuntimeError):
    """Ошибка работы с базой данных, текст показывается пользователю."""


def get_db_path() -> Path:
    configured = os.environ.get("MEDARCHVE_DB")
    return Path(configured) if configured else DEFAULT_DB_PATH


def connect(db_path: str | Path | None = None) -> sqlite3.Connection:
    path = Path(db_path) if db_path is not None else get_db_path()
    if str(path) != ":memory:":
        path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(conn: sqlite3.Connection, seed_demo: bool = True) -> None:
    """Создаёт таблицы, наполняет справочник лекарств и демо-данные."""
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))

    from .reference_data import seed_medications

    seed_medications(conn)

    if seed_demo:
        from .demo_data import seed_demo_data

        seed_demo_data(conn)

    conn.commit()


def open_database(db_path: str | Path | None = None) -> sqlite3.Connection:
    """Открывает базу и при необходимости создаёт её структуру."""
    conn = connect(db_path)
    init_db(conn)
    return conn
