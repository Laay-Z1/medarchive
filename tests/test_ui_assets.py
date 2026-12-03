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


def test_manual_file_is_available() -> None:
    assert MANUAL_PATH.is_file()
    text = MANUAL_PATH.read_text(encoding="utf-8")
    assert "МедАрхив" in text
    assert "Быстрый старт" in text
