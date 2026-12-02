"""Экран входа и регистрации."""

from __future__ import annotations

import tkinter as tk

from .. import auth
from ..auth import AuthError
from ..validators import ValidationError
from .forms import form_entry
from .theme import COLORS, font
from .widgets import Card, Icon, draw_icon, make_button


class AuthScreen(tk.Frame):
    def __init__(self, master: tk.Misc, app):
        super().__init__(master, bg=COLORS["sidebar"])
        self.app = app
        self.mode = "login"
        self.error_text = ""

        self.card = Card(self, padding=20, radius=22)
        self.card.configure(width=470)
        self.card.place(relx=0.5, rely=0.5, anchor="center")
        self.render()

    # -- отрисовка --------------------------------------------------------

    def render(self) -> None:
        body = self.card.body
        for child in body.winfo_children():
            child.destroy()

        logo = tk.Canvas(body, width=40, height=40, bg=COLORS["card"], highlightthickness=0)
        logo.pack()
        draw_icon(logo, "heart", 40, "#F87171")

        tk.Label(
            body, text="МедАрхив", bg=COLORS["card"], fg=COLORS["text"],
            font=font(19, "bold")
        ).pack(pady=(2, 0))
        tk.Label(
            body, text="Ваша медицинская история всегда под рукой",
            bg=COLORS["card"], fg=COLORS["muted"], font=font(9)
        ).pack(pady=(2, 8))

        if self.mode == "login":
            self._render_login(body)
        else:
            self._render_register(body)

    def _render_login(self, body: tk.Frame) -> None:
        tk.Label(
            body, text="Вход в приложение", bg=COLORS["card"],
            fg=COLORS["text"], font=font(13, "bold"), anchor="w"
        ).pack(fill="x")
        tk.Label(
            body, text="Введите логин и пароль своей учётной записи.",
            bg=COLORS["card"], fg=COLORS["muted"], font=font(9), anchor="w"
        ).pack(fill="x", pady=(2, 14))

        self.login_entry = self._field(body, "Логин", "Введите логин")
        self.password_entry = self._field(body, "Пароль", "Введите пароль", show="•")

        self._error_label(body)

        make_button(body, "Войти", self.do_login, style="primary").pack(
            fill="x", pady=(10, 6)
        )
        make_button(
            body, "Создать учётную запись", lambda: self.switch("register"),
            style="secondary"
        ).pack(fill="x")

        tk.Label(
            body,
            text="Демо-доступ: логин demo, пароль demo123",
            bg=COLORS["card"], fg=COLORS["muted_light"], font=font(8)
        ).pack(pady=(14, 0))

        self.login_entry.focus_set()
        self.login_entry.bind("<Return>", lambda _e: self.do_login())
        self.password_entry.bind("<Return>", lambda _e: self.do_login())

    def _render_register(self, body: tk.Frame) -> None:
        tk.Label(
            body, text="Регистрация", bg=COLORS["card"],
            fg=COLORS["text"], font=font(13, "bold"), anchor="w"
        ).pack(fill="x")
        tk.Label(
            body, text="Создайте личную учётную запись — данные видны только вам.",
            bg=COLORS["card"], fg=COLORS["muted"], font=font(9), anchor="w"
        ).pack(fill="x", pady=(2, 8))

        self.login_entry = self._field(body, "Логин", "3–32 символа, латиница и цифры")
        self.password_entry = self._field(body, "Пароль", "Не менее 6 символов", show="•")
        self.repeat_entry = self._field(body, "Повторите пароль", "", show="•")

        self.full_name_entry = self._field(body, "ФИО", "")

        row = tk.Frame(body, bg=COLORS["card"])
        row.pack(fill="x")
        birth_box = tk.Frame(row, bg=COLORS["card"])
        birth_box.pack(side="left", fill="x", expand=True, padx=(0, 5))
        phone_box = tk.Frame(row, bg=COLORS["card"])
        phone_box.pack(side="left", fill="x", expand=True, padx=(5, 0))
        self.birth_entry = self._field(birth_box, "Дата рождения", "ДД.ММ.ГГГГ")
        self.phone_entry = self._field(phone_box, "Телефон", "+7 (999) 123-45-67")

        self._error_label(body)

        make_button(body, "Зарегистрироваться и войти", self.do_register).pack(
            fill="x", pady=(8, 4)
        )
        make_button(
            body, "У меня уже есть аккаунт", lambda: self.switch("login"),
            style="secondary"
        ).pack(fill="x")

        self.login_entry.focus_set()
        self.full_name_entry.bind("<Return>", lambda _e: self.do_register())
        self.phone_entry.bind("<Return>", lambda _e: self.do_register())

    def _field(
        self, parent: tk.Frame, label: str, hint: str, show: str | None = None
    ) -> tk.Entry:
        block = tk.Frame(parent, bg=COLORS["card"])
        block.pack(fill="x", pady=(0, 6))
        tk.Label(
            block, text=label, bg=COLORS["card"], fg=COLORS["text"],
            font=font(9, "bold"), anchor="w"
        ).pack(fill="x")
        entry = form_entry(block)
        if show:
            entry.configure(show=show)
        entry.pack(fill="x", pady=(3, 0))
        if hint:
            tk.Label(
                block, text=hint, bg=COLORS["card"], fg=COLORS["muted_light"],
                font=font(8), anchor="w"
            ).pack(fill="x", pady=(1, 0))
        return entry

    def _error_label(self, parent: tk.Frame) -> None:
        self.error_label = tk.Label(
            parent, text=self.error_text, bg=COLORS["card"], fg=COLORS["red"],
            font=font(9), anchor="w", justify="left", wraplength=400
        )
        self.error_label.pack(fill="x")

    def _set_error(self, message: str) -> None:
        self.error_text = message
        self.error_label.configure(text=message)

    def switch(self, mode: str) -> None:
        self.mode = mode
        self.error_text = ""
        self.render()

    # -- действия ---------------------------------------------------------

    def do_login(self) -> None:
        login = self.login_entry.get().strip()
        password = self.password_entry.get()
        try:
            user = auth.authenticate(self.app.conn, login, password)
        except AuthError as exc:
            self._set_error(str(exc))
            return
        self.app.on_login(user)

    def do_register(self) -> None:
        try:
            user = auth.register(
                self.app.conn,
                login=self.login_entry.get(),
                password=self.password_entry.get(),
                password_repeat=self.repeat_entry.get(),
                full_name=self.full_name_entry.get(),
                birth_date=self.birth_entry.get(),
                phone=self.phone_entry.get(),
            )
        except (AuthError, ValidationError) as exc:
            self._set_error(str(exc))
            return
        self.app.on_login(user)
