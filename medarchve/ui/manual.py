"""Встроенное окно с руководством пользователя.

Руководство лежит в docs/КАК_ЭТО_РАБОТАЕТ.md. Окно читает файл и
показывает его в читаемом виде: заголовки, списки, таблицы и блоки кода.
"""

from __future__ import annotations

import re
import tkinter as tk
from pathlib import Path
from tkinter import ttk

from .theme import COLORS, font

MANUAL_PATH = Path(__file__).resolve().parents[2] / "docs" / "КАК_ЭТО_РАБОТАЕТ.md"

FALLBACK_TEXT = """# Руководство по использованию

Файл руководства не найден, но пользоваться приложением просто:

- **Главная** — краткая сводка и ближайшие события.
- **Медицинская карта** — личные данные, диагнозы, анализы, врачи,
  посещения и документы.
- **Лекарства** — назначения, напоминания и справочник препаратов.
- **План лечения** — этапы, обследования и рекомендации врачей.
- **Документы** — медицинские документы с вложенными файлами.
- **Настройки** — профиль, смена пароля и выход.

Кнопки «+ Добавить» открывают форму. Значки «Изменить» и «Удалить»
расположены справа от записи. Перед удалением программа попросит
подтверждение.
"""


class ManualWindow(tk.Toplevel):
    def __init__(self, parent: tk.Misc):
        super().__init__(parent)
        self.title("Руководство пользователя — МедАрхив")
        self.configure(bg=COLORS["content"])
        self.minsize(720, 520)
        self.transient(parent.winfo_toplevel())
        self.protocol("WM_DELETE_WINDOW", self.destroy)

        self._center(parent, 920, 720)
        self._build()
        self.grab_set()

    def _center(self, parent: tk.Misc, width: int, height: int) -> None:
        top = parent.winfo_toplevel()
        top.update_idletasks()
        x = top.winfo_rootx() + max(0, (top.winfo_width() - width) // 2)
        y = top.winfo_rooty() + max(0, (top.winfo_height() - height) // 2)
        self.geometry(f"{width}x{height}+{x}+{y}")

    def _build(self) -> None:
        header = tk.Frame(self, bg=COLORS["content"])
        header.pack(fill="x", padx=28, pady=(22, 8))
        titles = tk.Frame(header, bg=COLORS["content"])
        titles.pack(side="left", fill="x", expand=True)
        tk.Label(
            titles,
            text="Руководство пользователя",
            bg=COLORS["content"],
            fg=COLORS["text"],
            font=font(19, "bold"),
            anchor="w",
        ).pack(fill="x")
        tk.Label(
            titles,
            text="Как устроен «МедАрхив» и как пользоваться каждым разделом",
            bg=COLORS["content"],
            fg=COLORS["muted"],
            font=font(9),
            anchor="w",
        ).pack(fill="x", pady=(2, 0))
        tk.Button(
            header,
            text="Закрыть",
            command=self.destroy,
            bg=COLORS["soft"],
            fg=COLORS["text"],
            activebackground=COLORS["soft_hover"],
            activeforeground=COLORS["text"],
            font=font(9, "bold"),
            relief=tk.FLAT,
            bd=0,
            padx=14,
            pady=6,
            cursor="hand2",
            highlightthickness=0,
        ).pack(side="right", padx=(12, 0), pady=(2, 0))

        tk.Frame(self, bg=COLORS["border"], height=1).pack(fill="x", padx=28)

        body = tk.Frame(self, bg=COLORS["content"])
        body.pack(fill="both", expand=True, padx=(22, 16), pady=(12, 6))
        self.text = tk.Text(
            body,
            wrap="word",
            bg=COLORS["content"],
            fg=COLORS["text"],
            bd=0,
            highlightthickness=0,
            padx=8,
            pady=6,
            spacing1=0,
            spacing2=0,
            spacing3=0,
            cursor="arrow",
            font=font(10),
        )
        scrollbar = ttk.Scrollbar(body, orient="vertical", command=self.text.yview)
        self.text.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.text.pack(side="left", fill="both", expand=True)
        self.text.bind("<MouseWheel>", self._on_wheel)

        self._configure_tags()
        try:
            content = MANUAL_PATH.read_text(encoding="utf-8")
        except OSError:
            content = FALLBACK_TEXT
        self._render(content)

        self.text.configure(state="disabled")
        self.text.yview_moveto(0)

        footer = tk.Frame(self, bg=COLORS["content"])
        footer.pack(fill="x", padx=28, pady=(4, 18))
        tk.Label(
            footer,
            text="Файл руководства: docs/КАК_ЭТО_РАБОТАЕТ.md",
            bg=COLORS["content"],
            fg=COLORS["muted_light"],
            font=font(8),
            anchor="w",
        ).pack(side="left")
        tk.Button(
            footer,
            text="Закрыть",
            command=self.destroy,
            bg=COLORS["primary"],
            fg=COLORS["white"],
            activebackground=COLORS["primary_hover"],
            activeforeground=COLORS["white"],
            font=font(9, "bold"),
            relief=tk.FLAT,
            bd=0,
            padx=16,
            pady=7,
            cursor="hand2",
            highlightthickness=0,
        ).pack(side="right")

    def _configure_tags(self) -> None:
        text = self.text
        text.tag_configure("body", font=font(10), spacing3=6, lmargin1=2, lmargin2=2)
        text.tag_configure(
            "h1", font=font(22, "bold"), spacing1=4, spacing3=14, lmargin1=0
        )
        text.tag_configure(
            "h2", font=font(16, "bold"), spacing1=20, spacing3=8, lmargin1=0
        )
        text.tag_configure(
            "h3", font=font(12, "bold"), spacing1=14, spacing3=5, lmargin1=0
        )
        text.tag_configure("bullet", lmargin1=8, lmargin2=28, spacing3=4)
        text.tag_configure("number", lmargin1=8, lmargin2=30, spacing3=4)
        text.tag_configure(
            "code",
            font=("Consolas", 9),
            background=COLORS["soft"],
            lmargin1=14,
            lmargin2=14,
            spacing1=6,
            spacing3=8,
        )
        text.tag_configure("table", font=("Consolas", 9), lmargin1=10, lmargin2=10, spacing3=2)
        text.tag_configure("table_head", font=("Consolas", 9, "bold"), spacing1=6, spacing3=2)
        text.tag_configure("table_bold", font=("Consolas", 9, "bold"))
        text.tag_configure("quote", lmargin1=18, lmargin2=18, foreground=COLORS["muted"])
        text.tag_configure("hr", foreground=COLORS["border"], font=font(8))
        text.tag_configure("bold", font=font(10, "bold"))
        text.tag_configure(
            "inline_code", font=("Consolas", 9), background=COLORS["soft"]
        )
        text.tag_configure("link", foreground=COLORS["green"])

    def _on_wheel(self, event) -> None:
        self.text.yview_scroll(int(-event.delta / 120), "units")
        return "break"

    # -- разбор Markdown --------------------------------------------------

    def _render(self, content: str) -> None:
        lines = content.splitlines()
        index = 0
        while index < len(lines):
            line = lines[index].rstrip()
            stripped = line.strip()
            if not stripped:
                index += 1
                continue

            if stripped.startswith("```"):
                index += 1
                block: list[str] = []
                while index < len(lines) and not lines[index].strip().startswith("```"):
                    block.append(lines[index].rstrip("\n"))
                    index += 1
                index += 1
                self.text.insert("end", "\n".join(block) + "\n", "code")
                continue

            heading = re.match(r"^(#{1,6})\s+(.*)$", stripped)
            if heading:
                level = min(len(heading.group(1)), 3)
                self._insert_inline(heading.group(2), (f"h{level}",))
                self.text.insert("end", "\n", f"h{level}")
                index += 1
                continue

            if re.match(r"^(-{3,}|\*{3,}|_{3,})$", stripped):
                self.text.insert("end", "─" * 60 + "\n", "hr")
                index += 1
                continue

            if stripped.startswith(">"):
                quote: list[str] = []
                while index < len(lines) and lines[index].strip().startswith(">"):
                    quote.append(lines[index].strip()[1:].strip())
                    index += 1
                self._insert_inline(" ".join(quote), ("quote",))
                self.text.insert("end", "\n", "quote")
                continue

            if stripped.startswith("|") and self._is_table(lines, index):
                rows, index = self._read_table(lines, index)
                self._render_table(rows)
                continue

            if re.match(r"^\s*[-*]\s+", line):
                items, index = self._read_list(lines, index, ordered=False)
                for number, item in items:
                    prefix = "•  " if number is None else f"{number}.  "
                    self.text.insert("end", prefix, "bullet")
                    self._insert_inline(item, ("bullet",))
                    self.text.insert("end", "\n", "bullet")
                continue

            if re.match(r"^\s*\d+\.\s+", line):
                items, index = self._read_list(lines, index, ordered=True)
                for number, item in items:
                    prefix = f"{number}.  "
                    self.text.insert("end", prefix, "number")
                    self._insert_inline(item, ("number",))
                    self.text.insert("end", "\n", "number")
                continue

            paragraph: list[str] = [stripped]
            index += 1
            while index < len(lines):
                nxt = lines[index].strip()
                if not nxt or self._starts_block(nxt):
                    break
                paragraph.append(nxt)
                index += 1
            self._insert_inline(" ".join(paragraph), ("body",))
            self.text.insert("end", "\n", "body")

    @staticmethod
    def _starts_block(line: str) -> bool:
        return bool(
            line.startswith("```")
            or line.startswith("|")
            or line.startswith(">")
            or re.match(r"^#{1,6}\s", line)
            or re.match(r"^\s*[-*]\s+", line)
            or re.match(r"^\s*\d+\.\s+", line)
            or re.match(r"^(-{3,}|\*{3,}|_{3,})$", line)
        )

    @staticmethod
    def _is_table(lines: list[str], index: int) -> bool:
        if index + 1 >= len(lines):
            return False
        separator = lines[index + 1].strip()
        return bool(
            separator.startswith("|")
            and re.match(r"^\|?[\s:|-]+\|?$", separator)
        )

    def _read_table(self, lines: list[str], index: int) -> tuple[list[str], int]:
        rows: list[str] = []
        while index < len(lines) and lines[index].strip().startswith("|"):
            row = lines[index].strip()
            if not re.match(r"^\|?[\s:|-]+\|?$", row):
                cells = [cell.strip() for cell in row.strip("|").split("|")]
                rows.append(cells)
            index += 1
        return rows, index

    def _render_table(self, rows: list[list[str]]) -> None:
        if not rows:
            return
        header, *body = rows
        self._insert_inline("  |  ".join(header), ("table_head",), bold_tag="table_bold")
        self.text.insert("end", "\n", "table_head")
        self.text.insert("end", "─" * 58 + "\n", "table")
        for row in body:
            self._insert_inline("  |  ".join(row), ("table",), bold_tag="table_bold")
            self.text.insert("end", "\n", "table")
        self.text.insert("end", "\n", "table")

    def _read_list(
        self, lines: list[str], index: int, ordered: bool
    ) -> tuple[list[tuple[int | None, str]], int]:
        items: list[tuple[int | None, str]] = []
        pattern = r"^\s*\d+\.\s+(.*)$" if ordered else r"^\s*[-*]\s+(.*)$"
        while index < len(lines):
            line = lines[index]
            if not line.strip():
                break
            match = re.match(pattern, line)
            if match:
                if ordered:
                    number = int(re.match(r"^\s*(\d+)\.", line).group(1))
                    items.append((number, match.group(1).strip()))
                else:
                    items.append((None, match.group(1).strip()))
                index += 1
                continue
            if line.startswith((" ", "\t")) and items:
                number, text = items[-1]
                items[-1] = (number, text + " " + line.strip())
                index += 1
                continue
            break
        return items, index

    def _insert_inline(
        self,
        text: str,
        tags: tuple[str, ...] = ("body",),
        bold_tag: str = "bold",
    ) -> None:
        pattern = re.compile(r"(\*\*.+?\*\*|`[^`]+`|\[[^\]]+\]\([^)]+\))")
        position = 0
        for match in pattern.finditer(text):
            if match.start() > position:
                self.text.insert("end", text[position : match.start()], tags)
            token = match.group(0)
            if token.startswith("**"):
                self.text.insert("end", token[2:-2], tags + (bold_tag,))
            elif token.startswith("`"):
                self.text.insert("end", token[1:-1], tags + ("inline_code",))
            else:
                label = token[1 : token.index("]")]
                self.text.insert("end", label, tags + ("link",))
            position = match.end()
        if position < len(text):
            self.text.insert("end", text[position:], tags)


def open_manual(parent: tk.Misc) -> None:
    window = ManualWindow(parent)
    window.wait_window()
