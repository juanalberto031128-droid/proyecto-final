"""Módulo de configuración general, categorías, datos de prueba e información del sistema."""

from __future__ import annotations

from tkinter import messagebox
from typing import Any, Callable

import customtkinter as ctk

from database.database import DatabaseError, DatabaseManager
from modules.calculations import validate_positive_number
from modules.icons import get_icon
from modules.ui_theme import COLORS, FONTS


class SettingsView(ctk.CTkFrame):
    """Configuración del hogar, tarifa kWh, tema visual, categorías e información."""

    def __init__(
        self,
        master: Any,
        db: DatabaseManager,
        on_data_changed: Callable[[], None],
        on_theme_changed: Callable[[str], None],
    ) -> None:
        super().__init__(master, fg_color="transparent")
        self.db = db
        self.on_data_changed = on_data_changed
        self.on_theme_changed = on_theme_changed

        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self._build_header()
        self._build_general_card()
        self._build_right_column()

    def _build_header(self) -> None:
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 14))

        ctk.CTkLabel(
            header,
            text="Configuración del Sistema",
            font=FONTS["page_title"],
            text_color=COLORS["text_primary"],
        ).pack(anchor="w")

        ctk.CTkLabel(
            header,
            text="Personaliza el precio por kWh, nombre del hogar, tema visual y categorías.",
            font=FONTS["page_subtitle"],
            text_color=COLORS["text_secondary"],
        ).pack(anchor="w", pady=(2, 0))

    def _build_general_card(self) -> None:
        card = ctk.CTkFrame(
            self,
            fg_color=COLORS["bg_card"],
            corner_radius=12,
            border_width=1,
            border_color=COLORS["border"],
        )
        card.grid(row=1, column=0, sticky="nsew", padx=(0, 8))
        card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            card,
            text="Preferencias del Hogar y Apariencia",
            font=FONTS["section_title"],
            text_color=COLORS["blue_accent"],
        ).grid(row=0, column=0, sticky="w", padx=18, pady=(16, 10))

        ctk.CTkLabel(card, text="Nombre del hogar o usuario:", font=FONTS["body_bold"], text_color=COLORS["text_primary"]).grid(
            row=1, column=0, sticky="w", padx=18, pady=(6, 2)
        )
        self.household_entry = ctk.CTkEntry(
            card, height=36, fg_color=COLORS["bg_input"], border_color=COLORS["border"]
        )
        self.household_entry.grid(row=2, column=0, sticky="ew", padx=18)

        ctk.CTkLabel(card, text="Precio estimado por kWh:", font=FONTS["body_bold"], text_color=COLORS["text_primary"]).grid(
            row=3, column=0, sticky="w", padx=18, pady=(12, 2)
        )
        self.price_entry = ctk.CTkEntry(
            card, height=36, fg_color=COLORS["bg_input"], border_color=COLORS["border"]
        )
        self.price_entry.grid(row=4, column=0, sticky="ew", padx=18)

        ctk.CTkLabel(card, text="Símbolo de moneda:", font=FONTS["body_bold"], text_color=COLORS["text_primary"]).grid(
            row=5, column=0, sticky="w", padx=18, pady=(12, 2)
        )
        self.currency_menu = ctk.CTkOptionMenu(
            card,
            values=["$", "MXN $", "USD $", "€", "COP $", "S/"],
            height=36,
            fg_color=COLORS["bg_input"],
            button_color=COLORS["blue_primary"],
            text_color=COLORS["text_primary"],
        )
        self.currency_menu.grid(row=6, column=0, sticky="ew", padx=18)

        ctk.CTkLabel(card, text="Tema visual:", font=FONTS["body_bold"], text_color=COLORS["text_primary"]).grid(
            row=7, column=0, sticky="w", padx=18, pady=(12, 2)
        )
        self.theme_menu = ctk.CTkOptionMenu(
            card,
            values=["Dark", "Light", "System"],
            height=36,
            fg_color=COLORS["bg_input"],
            button_color=COLORS["blue_primary"],
            text_color=COLORS["text_primary"],
        )
        self.theme_menu.grid(row=8, column=0, sticky="ew", padx=18)

        ctk.CTkButton(
            card,
            text="Guardar Configuración",
            image=get_icon("save", (18, 18)),
            compound="left",
            height=40,
            fg_color=COLORS["green_primary"],
            hover_color=COLORS["green_hover"],
            font=FONTS["button"],
            command=self._save_settings,
        ).grid(row=9, column=0, sticky="ew", padx=18, pady=(20, 18))

    def _build_right_column(self) -> None:
        right = ctk.CTkFrame(self, fg_color="transparent")
        right.grid(row=1, column=1, sticky="nsew", padx=(8, 0))
        right.grid_columnconfigure(0, weight=1)
        right.grid_rowconfigure(2, weight=1)

        # Gestión de categorías
        cat_card = ctk.CTkFrame(
            right,
            fg_color=COLORS["bg_card"],
            corner_radius=12,
            border_width=1,
            border_color=COLORS["border"],
        )
        cat_card.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        cat_card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            cat_card,
            text="Categorías Personalizadas",
            font=FONTS["section_title"],
            text_color=COLORS["green_accent"],
        ).grid(row=0, column=0, columnspan=2, sticky="w", padx=16, pady=(14, 8))

        self.new_cat_entry = ctk.CTkEntry(
            cat_card,
            height=34,
            placeholder_text="Nueva categoría (ej. Jardín y Bombeo)",
            fg_color=COLORS["bg_input"],
            border_color=COLORS["border"],
        )
        self.new_cat_entry.grid(row=1, column=0, sticky="ew", padx=(16, 8), pady=(0, 8))

        ctk.CTkButton(
            cat_card,
            text="Agregar",
            width=100,
            height=34,
            fg_color=COLORS["blue_primary"],
            hover_color=COLORS["blue_hover"],
            font=FONTS["button"],
            command=self._add_category,
        ).grid(row=1, column=1, padx=(0, 16), pady=(0, 8))

        self.del_cat_menu = ctk.CTkOptionMenu(
            cat_card,
            values=["Ninguna personalizada"],
            height=34,
            fg_color=COLORS["bg_input"],
            button_color=COLORS["blue_primary"],
            text_color=COLORS["text_primary"],
        )
        self.del_cat_menu.grid(row=2, column=0, sticky="ew", padx=(16, 8), pady=(0, 14))

        ctk.CTkButton(
            cat_card,
            text="Eliminar",
            width=100,
            height=34,
            fg_color=COLORS["danger"],
            hover_color=COLORS["danger_hover"],
            font=FONTS["button"],
            command=self._delete_category,
        ).grid(row=2, column=1, padx=(0, 16), pady=(0, 14))

        # Datos de demostración / Mantenimiento
        demo_card = ctk.CTkFrame(
            right,
            fg_color=COLORS["bg_card"],
            corner_radius=12,
            border_width=1,
            border_color=COLORS["border"],
        )
        demo_card.grid(row=1, column=0, sticky="ew", pady=(0, 12))
        demo_card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            demo_card,
            text="Herramientas y Datos de Demostración",
            font=FONTS["section_title"],
            text_color=COLORS["amber"],
        ).grid(row=0, column=0, sticky="w", padx=16, pady=(14, 4))

        ctk.CTkLabel(
            demo_card,
            text="Carga aparatos de ejemplo etiquetados como [Demo] para pruebas rápidas o limpia el inventario.",
            font=FONTS["small"],
            text_color=COLORS["text_secondary"],
            wraplength=440,
            justify="left",
        ).grid(row=1, column=0, sticky="w", padx=16, pady=(0, 10))

        demo_btns = ctk.CTkFrame(demo_card, fg_color="transparent")
        demo_btns.grid(row=2, column=0, sticky="ew", padx=16, pady=(0, 14))

        ctk.CTkButton(
            demo_btns,
            text="Cargar Datos de Demostración",
            height=34,
            fg_color=COLORS["blue_primary"],
            hover_color=COLORS["blue_hover"],
            font=FONTS["button"],
            command=self._load_demo,
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            demo_btns,
            text="Vaciar Aparatos",
            height=34,
            fg_color=COLORS["danger"],
            hover_color=COLORS["danger_hover"],
            font=FONTS["button"],
            command=self._clear_appliances,
        ).pack(side="left")

        # Acerca del programa
        about_card = ctk.CTkFrame(
            right,
            fg_color=COLORS["bg_card"],
            corner_radius=12,
            border_width=1,
            border_color=COLORS["border"],
        )
        about_card.grid(row=2, column=0, sticky="nsew")
        about_card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            about_card,
            text="Información del Programa",
            font=FONTS["section_title"],
            text_color=COLORS["text_primary"],
        ).grid(row=0, column=0, sticky="w", padx=16, pady=(14, 6))

        info_text = (
            "Aplicación: Calculadora de Energía v1.0\n"
            "Propósito: Registro, cálculo y análisis del consumo eléctrico doméstico.\n"
            "Fórmulas: kWh = (Watts × Horas × Días) / 1000   |   Costo = kWh × Tarifa\n"
            "Tecnologías: Python 3, CustomTkinter, SQLite, Matplotlib, Pandas y ReportLab.\n"
            f"Base de datos: {self.db.db_path}"
        )
        ctk.CTkLabel(
            about_card,
            text=info_text,
            font=FONTS["small"],
            text_color=COLORS["text_secondary"],
            justify="left",
            wraplength=460,
        ).grid(row=1, column=0, sticky="nw", padx=16, pady=(0, 14))

    def _save_settings(self) -> None:
        household = " ".join(self.household_entry.get().strip().split())
        if not household:
            messagebox.showwarning("Dato requerido", "El nombre del hogar o usuario no puede estar vacío.")
            return

        ok, err, price = validate_positive_number(
            self.price_entry.get(), "Precio por kWh", allow_zero=False, max_value=1000.0
        )
        if not ok or price is None:
            messagebox.showwarning("Tarifa inválida", err)
            return

        theme = self.theme_menu.get()
        currency = self.currency_menu.get()

        try:
            self.db.update_settings(
                {
                    "household_name": household,
                    "price_per_kwh": f"{price:.4f}",
                    "currency_symbol": currency,
                    "theme_mode": theme,
                }
            )
        except DatabaseError as exc:
            messagebox.showerror("Error al guardar", str(exc))
            return

        self.on_theme_changed(theme)
        self.on_data_changed()
        messagebox.showinfo("Configuración guardada", "Las preferencias se guardaron correctamente.")

    def _add_category(self) -> None:
        name = self.new_cat_entry.get().strip()
        try:
            self.db.add_category(name)
        except DatabaseError as exc:
            messagebox.showwarning("No se pudo agregar", str(exc))
            return

        self.new_cat_entry.delete(0, "end")
        self.on_data_changed()
        messagebox.showinfo("Categoría agregada", f"Se agregó la categoría '{name}'.")

    def _delete_category(self) -> None:
        selected = self.del_cat_menu.get()
        if selected == "Ninguna personalizada":
            messagebox.showinfo("Sin categorías personalizadas", "Solo se pueden eliminar categorías creadas por el usuario.")
            return

        cat = self.db.get_category_by_name(selected)
        if cat is None:
            return

        if not messagebox.askyesno("Confirmar", f"¿Deseas eliminar la categoría '{selected}'?"):
            return

        try:
            self.db.delete_category(cat["id"])
        except DatabaseError as exc:
            messagebox.showwarning("No se pudo eliminar", str(exc))
            return

        self.on_data_changed()

    def _load_demo(self) -> None:
        try:
            count = self.db.load_demo_data()
        except DatabaseError as exc:
            messagebox.showerror("Error", str(exc))
            return

        if count == 0:
            messagebox.showinfo("Datos de demostración", "Los aparatos de demostración ya estaban cargados.")
        else:
            messagebox.showinfo("Datos de demostración", f"Se cargaron {count} aparatos [Demo] para pruebas.")
        self.on_data_changed()

    def _clear_appliances(self) -> None:
        if not messagebox.askyesno(
            "Confirmar limpieza",
            "¿Seguro que deseas eliminar TODOS los aparatos registrados?\nEl historial guardado no se borrará.",
        ):
            return

        try:
            self.db.clear_all_appliances()
        except DatabaseError as exc:
            messagebox.showerror("Error", str(exc))
            return

        messagebox.showinfo("Inventario vacío", "Se eliminaron todos los aparatos del inventario.")
        self.on_data_changed()

    def refresh_theme(self) -> None:
        pass

    def refresh(self) -> None:
        try:
            settings = self.db.get_all_settings()
            categories = self.db.get_categories()
        except DatabaseError as exc:
            messagebox.showerror("Error de base de datos", str(exc))
            return

        self.household_entry.delete(0, "end")
        self.household_entry.insert(0, settings.get("household_name", "Mi Hogar"))

        self.price_entry.delete(0, "end")
        self.price_entry.insert(0, f"{float(settings.get('price_per_kwh', '1.85')):.2f}")

        currency = settings.get("currency_symbol", "$")
        if currency in ("$", "MXN $", "USD $", "€", "COP $", "S/"):
            self.currency_menu.set(currency)

        theme = settings.get("theme_mode", "Dark")
        if theme in ("Dark", "Light", "System"):
            self.theme_menu.set(theme)

        custom_cats = [c["name"] for c in categories if c["is_default"] == 0]
        if custom_cats:
            self.del_cat_menu.configure(values=custom_cats)
            self.del_cat_menu.set(custom_cats[0])
        else:
            self.del_cat_menu.configure(values=["Ninguna personalizada"])
            self.del_cat_menu.set("Ninguna personalizada")
