"""Проверки ресурсов интерфейса: иконки и встроенное руководство."""

from __future__ import annotations

from medarchve.ui.manual import MANUAL_PATH
from medarchve.ui.widgets import ICON_ASSETS, NATIVE_ICONS, _asset_index


def test_every_interface_icon_has_rendered_png() -> None:
    index = _asset_index()
    missing: list[tuple[str, str]] = []
    for asset in sorted(set(ICON_ASSETS.values())):
        colors = ["native"] if asset in NATIVE_ICONS else ["111111"]
        for color in colors:
            if (asset, color) not in index:
                missing.append((asset, color))
    assert not missing, missing
    assert sum(len(variants) for variants in index.values()) > 0


def test_circle_backgrounds_are_rendered() -> None:
    index = _asset_index()
    required = [
        (24, "e9ebee"),
        (30, "f3f4f6"),
        (44, "f3f4f6"),
        (46, "d9d9d9"),
        (48, "e7f8ee"),
    ]
    missing: list[tuple[int, str]] = []
    for size, color in required:
        sizes = [item[0] for item in index.get(("circle", color), [])]
        if size not in sizes:
            missing.append((size, color))
    assert not missing, missing


def test_manual_file_is_available() -> None:
    assert MANUAL_PATH.is_file()
    text = MANUAL_PATH.read_text(encoding="utf-8")
    assert "МедАрхив" in text
    assert "Быстрый старт" in text
