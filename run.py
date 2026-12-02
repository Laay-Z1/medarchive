"""Точка входа приложения «МедАрхив»."""

from __future__ import annotations

from medarchve.database import open_database
from medarchve.ui.app import MedArchiveApp


def main() -> None:
    conn = open_database()
    app = MedArchiveApp(conn)
    app.mainloop()


if __name__ == "__main__":
    main()
