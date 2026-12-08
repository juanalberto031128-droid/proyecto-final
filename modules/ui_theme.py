"""Paleta de colores, tipografía y utilidades de tema para Calculadora de Energía."""

from __future__ import annotations

import customtkinter as ctk

# Tuplas (Modo Claro, Modo Oscuro) compatibles con CustomTkinter
COLORS = {
    "bg_app": ("#F1F5F9", "#0B1220"),
    "bg_sidebar": ("#E2E8F0", "#0F172A"),
    "bg_card": ("#FFFFFF", "#151F32"),
    "bg_card_alt": ("#F8FAFC", "#1B2840"),
    "bg_input": ("#F8FAFC", "#0F172A"),
    "border": ("#CBD5E1", "#263449"),
    "text_primary": ("#0F172A", "#F8FAFC"),
    "text_secondary": ("#475569", "#94A3B8"),
    "text_muted": ("#64748B", "#64748B"),
    "blue_primary": ("#2563EB", "#2563EB"),
    "blue_hover": ("#1D4ED8", "#1D4ED8"),
    "blue_soft": ("#DBEAFE", "#172554"),
    "blue_accent": ("#0284C7", "#38BDF8"),
    "green_primary": ("#10B981", "#10B981"),
    "green_hover": ("#059669", "#059669"),
    "green_soft": ("#D1FAE5", "#064E3B"),
    "green_accent": ("#059669", "#34D399"),
    "amber": ("#D97706", "#F59E0B"),
    "danger": ("#DC2626", "#EF4444"),
    "danger_hover": ("#B91C1C", "#DC2626"),
    "nav_active": ("#DBEAFE", "#1E3A5F"),
    "nav_hover": ("#E2E8F0", "#1A2639"),
    "table_bg": ("#FFFFFF", "#151F32"),
    "table_alt": ("#F8FAFC", "#1A2639"),
    "table_header": ("#E2E8F0", "#1E293B"),
    "table_select": ("#2563EB", "#1D4ED8"),
}

FONTS = {
    "app_title": ("Segoe UI", 18, "bold"),
    "page_title": ("Segoe UI", 22, "bold"),
    "page_subtitle": ("Segoe UI", 12),
    "section_title": ("Segoe UI", 15, "bold"),
    "card_title": ("Segoe UI", 12, "bold"),
    "kpi_value": ("Segoe UI", 24, "bold"),
    "kpi_sub": ("Segoe UI", 11),
    "body": ("Segoe UI", 13),
    "body_bold": ("Segoe UI", 13, "bold"),
    "small": ("Segoe UI", 11),
    "button": ("Segoe UI", 13, "bold"),
    "nav": ("Segoe UI", 13, "bold"),
}

CHART_PALETTE = [
    "#38BDF8",  # Sky Blue
    "#10B981",  # Emerald Green
    "#3B82F6",  # Royal Blue
    "#34D399",  # Mint
    "#6366F1",  # Indigo
    "#06B6D4",  # Cyan
    "#22C55E",  # Green
    "#8B5CF6",  # Violet
    "#F59E0B",  # Amber
    "#EC4899",  # Pink
]


def is_dark_mode() -> bool:
    """Indica si el modo activo actual de CustomTkinter es oscuro."""
    return ctk.get_appearance_mode().lower() == "dark"


def get_chart_colors() -> dict[str, str]:
    """Retorna colores de fondo, texto y grilla de Matplotlib acordes al tema."""
    if is_dark_mode():
        return {
            "fig_bg": "#151F32",
            "ax_bg": "#151F32",
            "text": "#F8FAFC",
            "muted": "#94A3B8",
            "grid": "#263449",
            "bar_blue": "#38BDF8",
            "bar_green": "#10B981",
        }
    return {
        "fig_bg": "#FFFFFF",
        "ax_bg": "#FFFFFF",
        "text": "#0F172A",
        "muted": "#475569",
        "grid": "#E2E8F0",
        "bar_blue": "#2563EB",
        "bar_green": "#10B981",
    }
