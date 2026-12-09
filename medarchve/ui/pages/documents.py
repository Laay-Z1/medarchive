"""Экран медицинских документов с вложениями."""

from __future__ import annotations

import os
import tempfile
import tkinter as tk
from pathlib import Path
from tkinter import filedialog

from ... import repository
from ...validators import format_date
from ..dialogs import DocumentDialog
from ..forms import PlaceholderEntry, show_error, show_info
from ..theme import COLORS, font
from ..widgets import (
    Card,
    card_header,
    empty_state,
    expandable_rows,
    list_row,
    make_button,
)
from .base import BasePage, stat_row


def _human_size(size: int | None) -> str:
    if not size:
        return "Без файла"
    if size < 1024:
        return f"{size} Б"
    if size < 1024 * 1024:
        return f"{size / 1024:.0f} КБ"
    return f"{size / (1024 * 1024):.1f} МБ"


class DocumentsPage(BasePage):
    title = "Документы"
    subtitle = "Хранение и просмотр медицинских документов"
    nav_key = "documents"

    def render(self) -> None:
        user_id = int(self.user["id"])
        if not hasattr(self, "_filter"):
            self._filter = ""
        documents = repository.list_documents(self.conn, user_id)

        types = {row["doc_type"] for row in documents}
        with_files = sum(1 for row in documents if row["file_size"])
        latest = documents[0]["uploaded_at"] if documents else None

        stat_row(
            self.content,
            [
                {"icon": "document", "value": len(documents), "label": "Всего документов"},
                {"icon": "save", "value": len(types), "label": "Типов документов"},
                {"icon": "save", "value": with_files, "label": "С файлами"},
                {
                    "icon": "calendar",
                    "value": format_date(latest, "—"),
                    "label": "Последняя загрузка",
                },
            ],
        )

        card = Card(self.content, padding=18)
        card.pack(fill="x", pady=(0, 16))
        card_header(card.body, "Все документы", "+ Документ", self._add)
        self._filter_row(card.body)

        query = self._filter.strip().lower()
        visible = [
            row
            for row in documents
            if not query
            or query in (row["doc_type"] or "").lower()
            or query in (row["description"] or "").lower()
            or query in (row["file_name"] or "").lower()
            or query in (row["doctor_name"] or "").lower()
        ]
        if not visible:
            empty_state(
                card.body,
                "Документы не найдены." if documents else "Документы пока не добавлены.",
            )
            return

        def render_row(holder: tk.Frame, document) -> None:
            attachments = [("open", lambda d=document: self._open(d))]
            if document["file_size"]:
                attachments.append(("download", lambda d=document: self._save(d)))
            subtitle_parts = [
                document["description"] or "без описания",
                f"посещение {format_date(document['uploaded_at'])}",
            ]
            if document["doctor_name"]:
                subtitle_parts.append(document["doctor_name"])
            list_row(
                holder,
                title=document["doc_type"],
                subtitle=" · ".join(subtitle_parts),
                icon="document",
                right=format_date(document["uploaded_at"]),
                badge=(
                    _human_size(document["file_size"]),
                    COLORS["soft"],
                    COLORS["muted"],
                ),
                actions=[
                    *attachments,
                    ("edit", lambda d=document: self._edit(d)),
                    ("trash", lambda d=document: self._delete(d)),
                ],
            )

        expandable_rows(
            card.body,
            visible,
            render_row,
            limit=5 if not query else len(visible),
        )

    def _filter_row(self, parent: tk.Frame) -> None:
        row = tk.Frame(parent, bg=COLORS["card"])
        row.pack(fill="x", pady=(0, 10))
        self.filter_entry = PlaceholderEntry(
            row, "Поиск по типу, описанию или врачу", self._filter
        )
        self.filter_entry.pack(side="left", fill="x", expand=True)
        self.filter_entry.bind("<Return>", lambda _e: self._apply_filter())
        make_button(row, "Найти", self._apply_filter, style="secondary").pack(
            side="left", padx=(8, 0)
        )
        make_button(row, "Сбросить", self._reset_filter, style="ghost").pack(
            side="left", padx=(4, 0)
        )

    def _apply_filter(self) -> None:
        self._filter = self.filter_entry.value()
        self.refresh()

    def _reset_filter(self) -> None:
        self._filter = ""
        self.refresh()

    # -- действия ---------------------------------------------------------

    def _add(self) -> None:
        dialog = DocumentDialog(self, self.conn, int(self.user["id"]))
        if dialog.show():
            self.refresh()

    def _edit(self, document) -> None:
        dialog = DocumentDialog(
            self, self.conn, int(self.user["id"]), document=document
        )
        if dialog.show():
            self.refresh()

    def _delete(self, document) -> None:
        if not self.confirm_delete(
            f"Удалить документ «{document['doc_type']}» от "
            f"{format_date(document['uploaded_at'])}?"
        ):
            return
        try:
            repository.delete_document(
                self.conn, int(self.user["id"]), int(document["id"])
            )
        except repository.RepositoryError as exc:
            show_error(self, str(exc))
            return
        self.refresh()

    def _payload(self, document) -> tuple[str, bytes] | None:
        payload = repository.get_document_file(
            self.conn, int(self.user["id"]), int(document["id"])
        )
        if payload is None:
            show_info(self, "К этому документу не прикреплён файл.")
        return payload

    def _open(self, document) -> None:
        payload = self._payload(document)
        if payload is None:
            return
        file_name, data = payload
        safe_name = Path(file_name).name or f"document_{document['id']}"
        folder = Path(tempfile.mkdtemp(prefix="medarchve_"))
        path = folder / safe_name
        try:
            path.write_bytes(data)
            if hasattr(os, "startfile"):
                os.startfile(str(path))
            else:
                import webbrowser

                webbrowser.open(path.as_uri())
        except OSError as exc:
            show_error(self, f"Не удалось открыть файл: {exc}")

    def _save(self, document) -> None:
        payload = self._payload(document)
        if payload is None:
            return
        file_name, data = payload
        safe_name = Path(file_name).name or f"document_{document['id']}"
        destination = filedialog.asksaveasfilename(
            parent=self,
            title="Сохранить документ",
            initialfile=safe_name,
        )
        if not destination:
            return
        try:
            Path(destination).write_bytes(data)
        except OSError as exc:
            show_error(self, f"Не удалось сохранить файл: {exc}")
            return
        show_info(self, "Документ сохранён.")
