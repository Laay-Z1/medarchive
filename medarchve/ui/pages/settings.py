"""Экран настроек: профиль, пароль и выход."""

from __future__ import annotations

import tkinter as tk

from ... import auth, repository
from ...auth import AuthError
from ...validators import ValidationError, format_date
from ..forms import form_entry, show_error, show_info
from ..manual import open_manual
from ..theme import COLORS, font
from ..widgets import Card, card_header, list_row, make_button
from .base import BasePage


class SettingsPage(BasePage):
    title = "Настройки"
    subtitle = "Управление личными данными и параметрами приложения"
    nav_key = "settings"

    def render(self) -> None:
        left, right = self.two_columns()
        self._profile(left)
        self._guide(left)
        self._about(left)
        self._security(right)
        self._session(right)

    def _profile(self, parent: tk.Frame) -> None:
        card = Card(parent, padding=18)
        card.pack(fill="x", pady=(0, 16))
        card_header(card.body, "Личные данные")

        self.full_name_entry = self._field(card.body, "ФИО", self.user["full_name"])
        self.birth_entry = self._field(
            card.body, "Дата рождения", format_date(self.user["birth_date"], "")
        )
        self.phone_entry = self._field(card.body, "Телефон", self.user["phone"] or "")
        tk.Label(
            card.body,
            text="Логин изменить нельзя. Дата рождения указывается в формате ДД.ММ.ГГГГ.",
            bg=COLORS["card"],
            fg=COLORS["muted_light"],
            font=font(8),
            anchor="w",
            justify="left",
            wraplength=380,
        ).pack(fill="x", pady=(2, 8))
        make_button(card.body, "Сохранить изменения", self._save_profile).pack(
            fill="x"
        )

    def _security(self, parent: tk.Frame) -> None:
        card = Card(parent, padding=18)
        card.pack(fill="x", pady=(0, 16))
        card_header(card.body, "Смена пароля")

        self.current_password_entry = self._field(
            card.body, "Текущий пароль", "", show="•"
        )
        self.new_password_entry = self._field(card.body, "Новый пароль", "", show="•")
        self.repeat_password_entry = self._field(
            card.body, "Повторите новый пароль", "", show="•"
        )
        make_button(card.body, "Изменить пароль", self._change_password).pack(
            fill="x", pady=(4, 0)
        )

    def _guide(self, parent: tk.Frame) -> None:
        card = Card(parent, padding=18)
        card.pack(fill="x", pady=(0, 16))
        card_header(card.body, "Справка")
        tk.Label(
            card.body,
            text="Подробное руководство по разделам, данным и типичным действиям.",
            bg=COLORS["card"],
            fg=COLORS["muted"],
            font=font(9),
            wraplength=380,
            justify="left",
            anchor="w",
        ).pack(fill="x", pady=(0, 8))
        list_row(
            card.body,
            title="Руководство по использованию",
            subtitle="Открыть встроенную инструкцию",
            icon="document",
            right="Открыть →",
            on_click=lambda: open_manual(self),
        )

    def _about(self, parent: tk.Frame) -> None:
        card = Card(parent, padding=18)
        card.pack(fill="x", pady=(0, 16))
        card_header(card.body, "О приложении")
        tk.Label(
            card.body,
            text=(
                "МедАрхив 1.0 — локальное приложение для хранения личной "
                "медицинской истории. Данные сохраняются в SQLite на этом "
                "компьютере и не передаются в сеть."
            ),
            bg=COLORS["card"],
            fg=COLORS["muted"],
            font=font(9),
            wraplength=380,
            justify="left",
            anchor="w",
        ).pack(fill="x")
        tk.Label(
            card.body,
            text="Python 3 · Tkinter · SQLite",
            bg=COLORS["card"],
            fg=COLORS["muted_light"],
            font=font(8),
            anchor="w",
        ).pack(fill="x", pady=(8, 0))

    def _session(self, parent: tk.Frame) -> None:
        card = Card(parent, padding=18)
        card.pack(fill="x", pady=(0, 16))
        card_header(card.body, "Сеанс")
        tk.Label(
            card.body,
            text=f"Вы вошли под логином «{self.user['login']}».",
            bg=COLORS["card"],
            fg=COLORS["muted"],
            font=font(9),
            anchor="w",
        ).pack(fill="x")
        make_button(
            card.body, "Выйти из аккаунта", self.app.logout, style="danger"
        ).pack(fill="x", pady=(10, 0))

    # -- помощники --------------------------------------------------------

    def _field(
        self,
        parent: tk.Frame,
        label: str,
        value: str,
        show: str | None = None,
    ) -> tk.Entry:
        block = tk.Frame(parent, bg=COLORS["card"])
        block.pack(fill="x", pady=(0, 9))
        tk.Label(
            block,
            text=label,
            bg=COLORS["card"],
            fg=COLORS["text"],
            font=font(9, "bold"),
            anchor="w",
        ).pack(fill="x")
        entry = form_entry(block, value)
        if show:
            entry.configure(show=show)
        entry.pack(fill="x", pady=(4, 0))
        return entry

    # -- действия ---------------------------------------------------------

    def _save_profile(self) -> None:
        try:
            repository.update_profile(
                self.conn,
                int(self.user["id"]),
                full_name=self.full_name_entry.get(),
                birth_date=self.birth_entry.get(),
                phone=self.phone_entry.get(),
            )
        except (ValidationError, repository.RepositoryError) as exc:
            show_error(self, str(exc))
            return
        self.update_identity()
        show_info(self, "Личные данные сохранены.")
        self.refresh()

    def _change_password(self) -> None:
        try:
            auth.change_password(
                self.conn,
                int(self.user["id"]),
                current_password=self.current_password_entry.get(),
                new_password=self.new_password_entry.get(),
                new_password_repeat=self.repeat_password_entry.get(),
            )
        except (AuthError, ValidationError) as exc:
            show_error(self, str(exc))
            return
        for entry in (
            self.current_password_entry,
            self.new_password_entry,
            self.repeat_password_entry,
        ):
            entry.delete(0, tk.END)
        show_info(self, "Пароль изменён.")
