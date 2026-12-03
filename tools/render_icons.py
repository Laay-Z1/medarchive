"""Собирает PNG-иконки приложения из исходных SVG.

Tkinter не умеет показывать SVG, поэтому исходные файлы один раз
растеризуются в PNG нужных размеров и цветов. Скрипт нужен только
разработчику: само приложение использует уже готовые PNG.

Запуск (Windows, нужен Microsoft Edge):

    python -X utf8 tools/render_icons.py
    python -X utf8 tools/render_icons.py --source "C:\\путь\\к\\svg"
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ASSETS = PROJECT_ROOT / "medarchve" / "ui" / "assets" / "icons"
SVG_DIR = ASSETS / "svg"
PNG_DIR = ASSETS / "png"

# Исходные имена файлов из набора.
SOURCE_NAMES = {
    "icons_home": "icons_home.svg",
    "mini_folder": "mini_folder.svg",
    "folder": "folder.svg",
    "pill": "pill.svg",
    "calendar": "calendar.svg",
    "icon_document": "icon_document.svg",
    "settings": "settings.svg",
    "main_icon": "main_icon.svg",
    "plus": "plus.svg",
    "analyzes": "analyzes.svg",
    "visits": "visits.svg",
    "destinations": "destinations.svg",
}

# Какие размеры и цвета действительно нужны интерфейсу.
# "native" — оставить авторские цвета (папка и логотип).
COMBOS: dict[str, list[tuple[int, str]]] = {
    "icons_home": [(18, "111111"), (18, "41464d")],
    "mini_folder": [(17, "111111"), (18, "111111"), (18, "41464d"), (23, "111111")],
    "folder": [(23, "native"), (68, "native")],
    "pill": [
        (17, "111111"),
        (18, "111111"),
        (18, "41464d"),
        (23, "111111"),
        (24, "15803d"),
    ],
    "calendar": [(18, "111111"), (18, "41464d"), (23, "111111")],
    "icon_document": [(17, "111111"), (18, "111111"), (18, "41464d"), (23, "111111")],
    "settings": [(18, "111111"), (18, "41464d")],
    "main_icon": [(40, "native"), (54, "native")],
    "plus": [(17, "111111"), (23, "111111")],
    "analyzes": [(17, "111111"), (23, "111111"), (24, "15803d")],
    "visits": [(17, "111111"), (23, "111111"), (24, "15803d")],
    "destinations": [(23, "111111")],
}

MONOCHROME = set(COMBOS) - {"folder", "main_icon"}

# Круги-подложки под иконки: сглаженные края без «лесенки».
CIRCLE_COMBOS: list[tuple[int, str]] = [
    (24, "e9ebee"),
    (30, "f3f4f6"),
    (44, "f3f4f6"),
    (46, "d9d9d9"),
    (48, "e7f8ee"),
]

EDGE_CANDIDATES = (
    Path(os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)"))
    / "Microsoft"
    / "Edge"
    / "Application"
    / "msedge.exe",
    Path(os.environ.get("PROGRAMFILES", r"C:\Program Files"))
    / "Microsoft"
    / "Edge"
    / "Application"
    / "msedge.exe",
    Path(os.environ.get("LOCALAPPDATA", ""))
    / "Microsoft"
    / "Edge"
    / "Application"
    / "msedge.exe",
)


def find_edge() -> Path:
    for candidate in EDGE_CANDIDATES:
        if candidate.is_file():
            return candidate
    raise SystemExit(
        "Не найден Microsoft Edge. Укажите путь в переменной окружения "
        "EDGE_PATH или установите Edge."
    )


def tint(svg: str, color: str) -> str:
    """Заменяет тёмные заливки и обводки на нужный цвет."""
    for old in ("#2A2A2A", "#2a2a2a", "#000000", "black"):
        svg = svg.replace(f'fill="{old}"', f'fill="#{color}"')
        svg = svg.replace(f'stroke="{old}"', f'stroke="#{color}"')
    return svg


def circle_svg(size: int, color: str) -> str:
    radius = size / 2 - 0.5
    center = size / 2
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
        f'viewBox="0 0 {size} {size}">'
        f'<circle cx="{center}" cy="{center}" r="{radius}" fill="#{color}"/>'
        "</svg>"
    )


def build_html(svg: str, size: int) -> str:
    return (
        "<!doctype html><html><head><meta charset=\"utf-8\">"
        "<style>"
        "html,body{margin:0;padding:0;background:transparent;overflow:hidden}"
        f"svg{{display:block;width:{size}px;height:{size}px}}"
        "</style></head><body>"
        f"{svg}"
        "</body></html>"
    )


def render(edge: Path, workdir: Path, profile: Path, svg: str, size: int, out: Path) -> None:
    html_path = workdir / "index.html"
    html_path.write_text(build_html(svg, size), encoding="utf-8")
    if out.exists():
        out.unlink()
    command = [
        str(edge),
        "--headless=new",
        "--disable-gpu",
        "--hide-scrollbars",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-extensions",
        "--disable-background-networking",
        "--force-device-scale-factor=1",
        "--default-background-color=00000000",
        f"--window-size={size},{size}",
        f"--user-data-dir={profile}",
        f"--screenshot={out}",
        html_path.as_uri(),
    ]
    subprocess.run(
        command,
        check=False,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        timeout=90,
    )
    if not out.is_file():
        raise SystemExit(f"Edge не создал файл {out}")


def png_size(path: Path) -> tuple[int, int]:
    data = path.read_bytes()[:24]
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise SystemExit(f"{path} — не PNG")
    return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--source",
        type=Path,
        default=Path.home() / "Рабочий стол" / "icon",
        help="папка с исходными SVG",
    )
    args = parser.parse_args()

    if not args.source.is_dir():
        raise SystemExit(f"Папка с SVG не найдена: {args.source}")

    edge = find_edge()
    SVG_DIR.mkdir(parents=True, exist_ok=True)
    PNG_DIR.mkdir(parents=True, exist_ok=True)

    sources: dict[str, str] = {}
    for asset, filename in SOURCE_NAMES.items():
        source = args.source / filename
        if not source.is_file():
            raise SystemExit(f"Не найден исходный файл: {source}")
        text = source.read_text(encoding="utf-8")
        shutil.copyfile(source, SVG_DIR / filename)
        sources[asset] = text

    errors: list[str] = []
    with tempfile.TemporaryDirectory(prefix="medarchve_icons_") as tmp:
        workdir = Path(tmp)
        profile = workdir / "profile"
        for asset, combos in COMBOS.items():
            for size, color in combos:
                svg = sources[asset]
                if asset in MONOCHROME:
                    svg = tint(svg, color)
                out = PNG_DIR / f"{asset}__{size}__{color}.png"
                try:
                    render(edge, workdir, profile, svg, size, out)
                    width, height = png_size(out)
                    if (width, height) != (size, size):
                        errors.append(f"{out.name}: {width}x{height}")
                        continue
                except (subprocess.TimeoutExpired, SystemExit) as exc:
                    errors.append(f"{out.name}: {exc}")
                    continue
                print(f"OK  {out.name}")

        for size, color in CIRCLE_COMBOS:
            out = PNG_DIR / f"circle__{size}__{color}.png"
            try:
                render(edge, workdir, profile, circle_svg(size, color), size, out)
                width, height = png_size(out)
                if (width, height) != (size, size):
                    errors.append(f"{out.name}: {width}x{height}")
                    continue
            except (subprocess.TimeoutExpired, SystemExit) as exc:
                errors.append(f"{out.name}: {exc}")
                continue
            print(f"OK  {out.name}")

    if errors:
        print("\nОшибки:")
        for error in errors:
            print(" -", error)
        raise SystemExit(1)
    total = sum(len(v) for v in COMBOS.values()) + len(CIRCLE_COMBOS)
    print(f"\nГотово: {total} PNG")


if __name__ == "__main__":
    main()
