"""Generador y gestor de iconos PNG nítidos para la interfaz de Calculadora de Energía."""

from __future__ import annotations

from pathlib import Path
import tkinter as tk
from typing import Callable

import customtkinter as ctk
from PIL import Image, ImageDraw

ICONS_DIR = Path(__file__).resolve().parent.parent / "assets" / "icons"
_IMAGE_CACHE: dict[tuple[str, tuple[int, int]], ctk.CTkImage] = {}
_CACHE_ROOT_ID: int | None = None


def _draw_canvas(draw_fn: Callable[[ImageDraw.ImageDraw, int], None], size: int = 96) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw_fn(draw, size)
    return img


def _draw_logo(draw: ImageDraw.ImageDraw, s: int) -> None:
    # Anillo azul-verde con rayo central
    draw.ellipse([6, 6, s - 6, s - 6], fill="#15243B", outline="#38BDF8", width=6)
    draw.arc([12, 12, s - 12, s - 12], start=210, end=30, fill="#10B981", width=5)
    bolt = [
        (s * 0.54, s * 0.18),
        (s * 0.30, s * 0.54),
        (s * 0.48, s * 0.54),
        (s * 0.42, s * 0.84),
        (s * 0.70, s * 0.46),
        (s * 0.52, s * 0.46),
    ]
    draw.polygon(bolt, fill="#38BDF8", outline="#10B981")


def _draw_dashboard(draw: ImageDraw.ImageDraw, s: int, color: str) -> None:
    p, g, r = s * 0.16, s * 0.08, s * 0.06
    m = s * 0.5
    draw.rounded_rectangle([p, p, m - g / 2, m - g / 2], radius=r, outline=color, width=6)
    draw.rounded_rectangle([m + g / 2, p, s - p, m - g / 2], radius=r, outline=color, width=6)
    draw.rounded_rectangle([p, m + g / 2, m - g / 2, s - p], radius=r, outline=color, width=6)
    draw.rounded_rectangle([m + g / 2, m + g / 2, s - p, s - p], radius=r, fill=color)


def _draw_appliances(draw: ImageDraw.ImageDraw, s: int, color: str) -> None:
    # Enchufe eléctrico estilizado
    draw.line([(s * 0.38, s * 0.18), (s * 0.38, s * 0.36)], fill=color, width=7)
    draw.line([(s * 0.62, s * 0.18), (s * 0.62, s * 0.36)], fill=color, width=7)
    draw.rounded_rectangle([s * 0.25, s * 0.36, s * 0.75, s * 0.64], radius=10, outline=color, width=6)
    draw.line([(s * 0.50, s * 0.64), (s * 0.50, s * 0.84)], fill=color, width=7)
    draw.line([(s * 0.35, s * 0.84), (s * 0.65, s * 0.84)], fill=color, width=6)


def _draw_calculator(draw: ImageDraw.ImageDraw, s: int, color: str) -> None:
    draw.rounded_rectangle([s * 0.20, s * 0.14, s * 0.80, s * 0.86], radius=10, outline=color, width=6)
    draw.rounded_rectangle([s * 0.28, s * 0.24, s * 0.72, s * 0.40], radius=4, fill=color)
    for row in (0.50, 0.64, 0.76):
        for col in (0.32, 0.50, 0.68):
            draw.ellipse([s * col - 4, s * row - 4, s * col + 4, s * row + 4], fill=color)


def _draw_statistics(draw: ImageDraw.ImageDraw, s: int, color: str) -> None:
    draw.line([(s * 0.16, s * 0.82), (s * 0.86, s * 0.82)], fill=color, width=6)
    draw.line([(s * 0.18, s * 0.18), (s * 0.18, s * 0.82)], fill=color, width=6)
    draw.rounded_rectangle([s * 0.28, s * 0.52, s * 0.40, s * 0.80], radius=4, fill=color)
    draw.rounded_rectangle([s * 0.48, s * 0.30, s * 0.60, s * 0.80], radius=4, fill=color)
    draw.rounded_rectangle([s * 0.68, s * 0.42, s * 0.80, s * 0.80], radius=4, fill=color)


def _draw_history(draw: ImageDraw.ImageDraw, s: int, color: str) -> None:
    draw.arc([s * 0.18, s * 0.18, s * 0.82, s * 0.82], start=40, end=330, fill=color, width=6)
    draw.polygon([(s * 0.16, s * 0.34), (s * 0.28, s * 0.20), (s * 0.32, s * 0.40)], fill=color)
    draw.line([(s * 0.50, s * 0.32), (s * 0.50, s * 0.52), (s * 0.66, s * 0.62)], fill=color, width=6)


def _draw_reports(draw: ImageDraw.ImageDraw, s: int, color: str) -> None:
    draw.rounded_rectangle([s * 0.22, s * 0.14, s * 0.78, s * 0.86], radius=8, outline=color, width=6)
    draw.line([(s * 0.34, s * 0.36), (s * 0.66, s * 0.36)], fill=color, width=6)
    draw.line([(s * 0.34, s * 0.52), (s * 0.66, s * 0.52)], fill=color, width=6)
    draw.line([(s * 0.34, s * 0.68), (s * 0.56, s * 0.68)], fill=color, width=6)


def _draw_settings(draw: ImageDraw.ImageDraw, s: int, color: str) -> None:
    draw.ellipse([s * 0.26, s * 0.26, s * 0.74, s * 0.74], outline=color, width=8)
    draw.ellipse([s * 0.41, s * 0.41, s * 0.59, s * 0.59], outline=color, width=5)
    for x1, y1, x2, y2 in [
        (0.50, 0.12, 0.50, 0.24),
        (0.50, 0.76, 0.50, 0.88),
        (0.12, 0.50, 0.24, 0.50),
        (0.76, 0.50, 0.88, 0.50),
    ]:
        draw.line([(s * x1, s * y1), (s * x2, s * y2)], fill=color, width=8)


def _draw_add(draw: ImageDraw.ImageDraw, s: int, color: str) -> None:
    draw.line([(s * 0.50, s * 0.22), (s * 0.50, s * 0.78)], fill=color, width=8)
    draw.line([(s * 0.22, s * 0.50), (s * 0.78, s * 0.50)], fill=color, width=8)


def _draw_edit(draw: ImageDraw.ImageDraw, s: int, color: str) -> None:
    draw.line([(s * 0.24, s * 0.76), (s * 0.70, s * 0.30)], fill=color, width=8)
    draw.line([(s * 0.62, s * 0.22), (s * 0.78, s * 0.38)], fill=color, width=8)
    draw.polygon([(s * 0.18, s * 0.82), (s * 0.22, s * 0.66), (s * 0.34, s * 0.78)], fill=color)


def _draw_delete(draw: ImageDraw.ImageDraw, s: int, color: str) -> None:
    draw.line([(s * 0.22, s * 0.28), (s * 0.78, s * 0.28)], fill=color, width=6)
    draw.line([(s * 0.40, s * 0.18), (s * 0.60, s * 0.18)], fill=color, width=6)
    draw.rounded_rectangle([s * 0.28, s * 0.30, s * 0.72, s * 0.82], radius=6, outline=color, width=6)
    draw.line([(s * 0.42, s * 0.42), (s * 0.42, s * 0.70)], fill=color, width=5)
    draw.line([(s * 0.58, s * 0.42), (s * 0.58, s * 0.70)], fill=color, width=5)


def _draw_search(draw: ImageDraw.ImageDraw, s: int, color: str) -> None:
    draw.ellipse([s * 0.18, s * 0.18, s * 0.64, s * 0.64], outline=color, width=7)
    draw.line([(s * 0.58, s * 0.58), (s * 0.82, s * 0.82)], fill=color, width=8)


def _draw_save(draw: ImageDraw.ImageDraw, s: int, color: str) -> None:
    draw.rounded_rectangle([s * 0.18, s * 0.18, s * 0.82, s * 0.82], radius=8, outline=color, width=6)
    draw.rectangle([s * 0.32, s * 0.20, s * 0.64, s * 0.42], fill=color)
    draw.rectangle([s * 0.30, s * 0.56, s * 0.70, s * 0.80], outline=color, width=5)


def _draw_export(draw: ImageDraw.ImageDraw, s: int, color: str) -> None:
    draw.line([(s * 0.50, s * 0.18), (s * 0.50, s * 0.62)], fill=color, width=7)
    draw.polygon([(s * 0.34, s * 0.48), (s * 0.66, s * 0.48), (s * 0.50, s * 0.68)], fill=color)
    draw.line([(s * 0.20, s * 0.78), (s * 0.80, s * 0.78)], fill=color, width=7)


def _draw_refresh(draw: ImageDraw.ImageDraw, s: int, color: str) -> None:
    draw.arc([s * 0.20, s * 0.20, s * 0.80, s * 0.80], start=30, end=310, fill=color, width=7)
    draw.polygon([(s * 0.72, s * 0.16), (s * 0.84, s * 0.36), (s * 0.62, s * 0.36)], fill=color)


def _draw_bolt(draw: ImageDraw.ImageDraw, s: int, color: str) -> None:
    bolt = [
        (s * 0.56, s * 0.14),
        (s * 0.26, s * 0.54),
        (s * 0.48, s * 0.54),
        (s * 0.40, s * 0.86),
        (s * 0.74, s * 0.44),
        (s * 0.52, s * 0.44),
    ]
    draw.polygon(bolt, fill=color)


def _draw_cat_refrigeration(draw: ImageDraw.ImageDraw, s: int, color: str) -> None:
    # Refrigerador estilizado
    draw.rounded_rectangle([s * 0.24, s * 0.14, s * 0.76, s * 0.86], radius=8, outline=color, width=6)
    draw.line([(s * 0.24, s * 0.40), (s * 0.76, s * 0.40)], fill=color, width=5)
    draw.line([(s * 0.64, s * 0.24), (s * 0.64, s * 0.34)], fill=color, width=5)
    draw.line([(s * 0.64, s * 0.48), (s * 0.64, s * 0.68)], fill=color, width=5)


def _draw_cat_climate(draw: ImageDraw.ImageDraw, s: int, color: str) -> None:
    # Ventilador / climatización
    draw.ellipse([s * 0.16, s * 0.16, s * 0.84, s * 0.84], outline=color, width=6)
    draw.ellipse([s * 0.42, s * 0.42, s * 0.58, s * 0.58], fill=color)
    draw.chord([s * 0.40, s * 0.22, s * 0.60, s * 0.44], start=180, end=360, fill=color)
    draw.chord([s * 0.56, s * 0.44, s * 0.78, s * 0.64], start=270, end=90, fill=color)
    draw.chord([s * 0.22, s * 0.44, s * 0.44, s * 0.64], start=90, end=270, fill=color)


def _draw_cat_entertainment(draw: ImageDraw.ImageDraw, s: int, color: str) -> None:
    # Pantalla / electrónica
    draw.rounded_rectangle([s * 0.16, s * 0.22, s * 0.84, s * 0.68], radius=8, outline=color, width=6)
    draw.line([(s * 0.50, s * 0.68), (s * 0.50, s * 0.80)], fill=color, width=6)
    draw.line([(s * 0.32, s * 0.80), (s * 0.68, s * 0.80)], fill=color, width=6)


def _draw_cat_cleaning(draw: ImageDraw.ImageDraw, s: int, color: str) -> None:
    # Lavadora estilizada
    draw.rounded_rectangle([s * 0.22, s * 0.16, s * 0.78, s * 0.84], radius=8, outline=color, width=6)
    draw.line([(s * 0.22, s * 0.32), (s * 0.78, s * 0.32)], fill=color, width=5)
    draw.ellipse([s * 0.34, s * 0.42, s * 0.66, s * 0.74], outline=color, width=6)


def _draw_cat_lighting(draw: ImageDraw.ImageDraw, s: int, color: str) -> None:
    # Foco de iluminación
    draw.ellipse([s * 0.28, s * 0.16, s * 0.72, s * 0.60], outline=color, width=6)
    draw.line([(s * 0.40, s * 0.60), (s * 0.40, s * 0.74)], fill=color, width=6)
    draw.line([(s * 0.60, s * 0.60), (s * 0.60, s * 0.74)], fill=color, width=6)
    draw.line([(s * 0.38, s * 0.74), (s * 0.62, s * 0.74)], fill=color, width=6)
    draw.line([(s * 0.42, s * 0.84), (s * 0.58, s * 0.84)], fill=color, width=6)


def _draw_cat_other(draw: ImageDraw.ImageDraw, s: int, color: str) -> None:
    # Enchufe / otros aparatos
    _draw_appliances(draw, s, color)


def _draw_catalog(draw: ImageDraw.ImageDraw, s: int, color: str) -> None:
    # Libro/catálogo con lupa o rayo
    draw.rounded_rectangle([s * 0.20, s * 0.16, s * 0.80, s * 0.84], radius=8, outline=color, width=6)
    draw.line([(s * 0.34, s * 0.34), (s * 0.66, s * 0.34)], fill=color, width=6)
    draw.line([(s * 0.34, s * 0.50), (s * 0.66, s * 0.50)], fill=color, width=6)
    draw.line([(s * 0.34, s * 0.66), (s * 0.54, s * 0.66)], fill=color, width=6)


_ICON_SPECS: dict[str, tuple[Callable[[ImageDraw.ImageDraw, int, str], None], str, str]] = {
    "dashboard": (_draw_dashboard, "#0F172A", "#F8FAFC"),
    "appliances": (_draw_appliances, "#0F172A", "#F8FAFC"),
    "calculator": (_draw_calculator, "#0F172A", "#F8FAFC"),
    "statistics": (_draw_statistics, "#0F172A", "#F8FAFC"),
    "history": (_draw_history, "#0F172A", "#F8FAFC"),
    "reports": (_draw_reports, "#0F172A", "#F8FAFC"),
    "settings": (_draw_settings, "#0F172A", "#F8FAFC"),
    "add": (_draw_add, "#FFFFFF", "#FFFFFF"),
    "edit": (_draw_edit, "#FFFFFF", "#FFFFFF"),
    "delete": (_draw_delete, "#FFFFFF", "#FFFFFF"),
    "search": (_draw_search, "#FFFFFF", "#FFFFFF"),
    "save": (_draw_save, "#FFFFFF", "#FFFFFF"),
    "export": (_draw_export, "#FFFFFF", "#FFFFFF"),
    "refresh": (_draw_refresh, "#0F172A", "#F8FAFC"),
    "bolt": (_draw_bolt, "#10B981", "#34D399"),
    "cat_refrigeration": (_draw_cat_refrigeration, "#0284C7", "#38BDF8"),
    "cat_climate": (_draw_cat_climate, "#0284C7", "#38BDF8"),
    "cat_entertainment": (_draw_cat_entertainment, "#0284C7", "#38BDF8"),
    "cat_cleaning": (_draw_cat_cleaning, "#0284C7", "#38BDF8"),
    "cat_lighting": (_draw_cat_lighting, "#D97706", "#F59E0B"),
    "cat_other": (_draw_cat_other, "#059669", "#34D399"),
    "catalog": (_draw_catalog, "#FFFFFF", "#FFFFFF"),
}


def ensure_icons() -> None:
    """Genera los archivos PNG e ICO de iconos en assets/icons si no existen."""
    ICONS_DIR.mkdir(parents=True, exist_ok=True)
    logo_path = ICONS_DIR / "logo.png"
    ico_path = ICONS_DIR / "app.ico"
    if not logo_path.exists():
        _draw_canvas(_draw_logo, size=128).save(logo_path)
    if not ico_path.exists():
        logo_img = _draw_canvas(_draw_logo, size=256)
        logo_img.save(
            ico_path,
            format="ICO",
            sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
        )

    for name, (fn, light_col, dark_col) in _ICON_SPECS.items():
        light_path = ICONS_DIR / f"{name}_light.png"
        dark_path = ICONS_DIR / f"{name}_dark.png"
        if not light_path.exists():
            _draw_canvas(lambda d, s, f=fn, c=light_col: f(d, s, c), size=96).save(light_path)
        if not dark_path.exists():
            _draw_canvas(lambda d, s, f=fn, c=dark_col: f(d, s, c), size=96).save(dark_path)


def get_icon(name: str, size: tuple[int, int] = (20, 20)) -> ctk.CTkImage:
    """Obtiene un CTkImage listo para usar en botones o etiquetas."""
    global _CACHE_ROOT_ID
    ensure_icons()
    current_root = id(tk._default_root) if tk._default_root is not None else None
    if current_root != _CACHE_ROOT_ID:
        _IMAGE_CACHE.clear()
        _CACHE_ROOT_ID = current_root

    key = (name, size)
    if key in _IMAGE_CACHE:
        return _IMAGE_CACHE[key]

    if name == "logo":
        img = Image.open(ICONS_DIR / "logo.png")
        ctk_img = ctk.CTkImage(light_image=img, dark_image=img, size=size)
    else:
        light_img = Image.open(ICONS_DIR / f"{name}_light.png")
        dark_img = Image.open(ICONS_DIR / f"{name}_dark.png")
        ctk_img = ctk.CTkImage(light_image=light_img, dark_image=dark_img, size=size)

    _IMAGE_CACHE[key] = ctk_img
    return ctk_img
