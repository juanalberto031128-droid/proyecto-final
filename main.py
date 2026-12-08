"""Punto de entrada principal de la aplicación de escritorio Calculadora de Energía."""

from __future__ import annotations

import sys
from tkinter import messagebox
from typing import Any

import customtkinter as ctk

from database.database import DatabaseError, DatabaseManager
from modules.appliances import AppliancesView
from modules.calculator import CalculatorView
from modules.dashboard import DashboardView
from modules.history import HistoryView
from modules.icons import ensure_icons, get_icon
from modules.reports import ReportsView
from modules.settings import SettingsView
from modules.statistics import StatisticsView
from modules.ui_theme import COLORS, FONTS


class EnergyCalculatorApp(ctk.CTk):
    """Ventana principal de Calculadora de Energía con navegación lateral."""

    NAV_ITEMS: list[tuple[str, str, str]] = [
        ("dashboard", "Panel Principal", "dashboard"),
        ("appliances", "Aparatos", "appliances"),
        ("calculator", "Calculadora", "calculator"),
        ("statistics", "Estadísticas", "statistics"),
        ("history", "Historial", "history"),
        ("reports", "Reportes", "reports"),
        ("settings", "Configuración", "settings"),
    ]

    def __init__(self, db_path: str | None = None) -> None:
        super().__init__()

        try:
            self.db = DatabaseManager(db_path=db_path)
            settings = self.db.get_all_settings()
        except DatabaseError as exc:
            messagebox.showerror("Error crítico de SQLite", str(exc))
            sys.exit(1)

        ensure_icons()
        saved_theme = settings.get("theme_mode", "Dark")
        ctk.set_appearance_mode(saved_theme if saved_theme in ("Dark", "Light", "System") else "Dark")
        ctk.set_default_color_theme("blue")

        self.title("Calculadora de Energía - Análisis del Consumo Eléctrico")
        self.geometry("1200x750")
        self.minsize(1020, 660)
        self.configure(fg_color=COLORS["bg_app"])

        from modules.icons import ICONS_DIR

        ico_file = ICONS_DIR / "app.ico"
        if ico_file.exists():
            try:
                self.iconbitmap(str(ico_file))
            except Exception:
                pass

        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._nav_buttons: dict[str, ctk.CTkButton] = {}
        self._views: dict[str, Any] = {}
        self._active_key: str = "dashboard"

        self._build_sidebar()
        self._build_content_area()
        self._init_views()
        self._update_sidebar_summary()
        self.show_view("dashboard")

    def _build_sidebar(self) -> None:
        self.sidebar = ctk.CTkFrame(
            self,
            width=235,
            corner_radius=0,
            fg_color=COLORS["bg_sidebar"],
            border_width=0,
        )
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_propagate(False)
        self.sidebar.grid_columnconfigure(0, weight=1)
        self.sidebar.grid_rowconfigure(10, weight=1)

        # Marca de la aplicación
        brand = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        brand.grid(row=0, column=0, sticky="ew", padx=16, pady=(20, 18))

        logo_lbl = ctk.CTkLabel(
            brand,
            text="",
            image=get_icon("logo", (40, 40)),
        )
        logo_lbl.pack(side="left", padx=(0, 10))

        title_box = ctk.CTkFrame(brand, fg_color="transparent")
        title_box.pack(side="left", fill="x")

        ctk.CTkLabel(
            title_box,
            text="Calculadora",
            font=FONTS["app_title"],
            text_color=COLORS["text_primary"],
            anchor="w",
        ).pack(anchor="w")

        ctk.CTkLabel(
            title_box,
            text="de Energía",
            font=("Segoe UI", 14, "bold"),
            text_color=COLORS["green_accent"],
            anchor="w",
        ).pack(anchor="w")

        # Separador
        ctk.CTkFrame(self.sidebar, height=1, fg_color=COLORS["border"]).grid(
            row=1, column=0, sticky="ew", padx=16, pady=(0, 14)
        )

        # Botones de navegación
        for idx, (key, label, icon_name) in enumerate(self.NAV_ITEMS, start=2):
            btn = ctk.CTkButton(
                self.sidebar,
                text=f"  {label}",
                image=get_icon(icon_name, (20, 20)),
                compound="left",
                anchor="w",
                height=42,
                corner_radius=10,
                font=FONTS["nav"],
                fg_color="transparent",
                hover_color=COLORS["nav_hover"],
                text_color=COLORS["text_primary"],
                command=lambda k=key: self.show_view(k),
            )
            btn.grid(row=idx, column=0, sticky="ew", padx=12, pady=3)
            self._nav_buttons[key] = btn

        # Tarjeta inferior con información rápida del hogar y tarifa
        status_card = ctk.CTkFrame(
            self.sidebar,
            fg_color=COLORS["bg_card"],
            corner_radius=10,
            border_width=1,
            border_color=COLORS["border"],
        )
        status_card.grid(row=11, column=0, sticky="ew", padx=14, pady=16)

        header_row = ctk.CTkFrame(status_card, fg_color="transparent")
        header_row.pack(fill="x", padx=12, pady=(10, 2))
        ctk.CTkLabel(header_row, text="", image=get_icon("bolt", (16, 16))).pack(side="left", padx=(0, 6))
        self._side_house_lbl = ctk.CTkLabel(
            header_row,
            text="Mi Hogar",
            font=FONTS["body_bold"],
            text_color=COLORS["text_primary"],
        )
        self._side_house_lbl.pack(side="left")

        self._side_tariff_lbl = ctk.CTkLabel(
            status_card,
            text="Tarifa: $1.85 / kWh",
            font=FONTS["small"],
            text_color=COLORS["green_accent"],
            anchor="w",
        )
        self._side_tariff_lbl.pack(fill="x", padx=12, pady=(0, 10))

    def _build_content_area(self) -> None:
        self.content_area = ctk.CTkFrame(self, fg_color="transparent")
        self.content_area.grid(row=0, column=1, sticky="nsew", padx=20, pady=18)
        self.content_area.grid_rowconfigure(0, weight=1)
        self.content_area.grid_columnconfigure(0, weight=1)

    def _init_views(self) -> None:
        self._views = {
            "dashboard": DashboardView(
                self.content_area,
                db=self.db,
                on_data_changed=self._on_data_changed,
                on_navigate=self.show_view,
            ),
            "appliances": AppliancesView(
                self.content_area,
                db=self.db,
                on_data_changed=self._on_data_changed,
            ),
            "calculator": CalculatorView(
                self.content_area,
                db=self.db,
                on_data_changed=self._on_data_changed,
            ),
            "statistics": StatisticsView(
                self.content_area,
                db=self.db,
                on_data_changed=self._on_data_changed,
            ),
            "history": HistoryView(
                self.content_area,
                db=self.db,
                on_data_changed=self._on_data_changed,
            ),
            "reports": ReportsView(
                self.content_area,
                db=self.db,
                on_data_changed=self._on_data_changed,
            ),
            "settings": SettingsView(
                self.content_area,
                db=self.db,
                on_data_changed=self._on_data_changed,
                on_theme_changed=self._on_theme_changed,
            ),
        }

    def show_view(self, view_key: str) -> None:
        """Cambia la vista activa en el área principal y actualiza sus datos."""
        if view_key not in self._views:
            return

        for key, view in self._views.items():
            if key == view_key:
                view.grid(row=0, column=0, sticky="nsew")
            else:
                view.grid_forget()

        for key, btn in self._nav_buttons.items():
            if key == view_key:
                btn.configure(
                    fg_color=COLORS["nav_active"],
                    text_color=COLORS["blue_accent"],
                )
            else:
                btn.configure(
                    fg_color="transparent",
                    text_color=COLORS["text_primary"],
                )

        self._active_key = view_key
        self._views[view_key].refresh()

    def _update_sidebar_summary(self) -> None:
        try:
            settings = self.db.get_all_settings()
        except DatabaseError:
            return
        house = settings.get("household_name", "Mi Hogar")
        price = float(settings.get("price_per_kwh", "1.85"))
        currency = settings.get("currency_symbol", "$")
        self._side_house_lbl.configure(text=house if len(house) <= 18 else house[:16] + "…")
        self._side_tariff_lbl.configure(text=f"Tarifa: {currency}{price:.2f} / kWh")

    def _on_data_changed(self) -> None:
        """Actualiza los indicadores laterales y refresca la vista activa."""
        self._update_sidebar_summary()
        if self._active_key in self._views:
            self._views[self._active_key].refresh()

    def _on_theme_changed(self, theme_mode: str) -> None:
        """Aplica el nuevo modo visual y refresca tablas y gráficas."""
        ctk.set_appearance_mode(theme_mode)
        self.after(50, self._refresh_all_themes)

    def _refresh_all_themes(self) -> None:
        for view in self._views.values():
            view.refresh_theme()
        self.show_view(self._active_key)


def main() -> None:
    """Inicia la aplicación de escritorio Calculadora de Energía."""
    app = EnergyCalculatorApp()
    app.mainloop()


if __name__ == "__main__":
    main()
