"""Módulo de registro y administración de aparatos eléctricos."""

from __future__ import annotations

from tkinter import messagebox
from typing import Any, Callable

import customtkinter as ctk

from database.database import DatabaseError, DatabaseManager
from modules.calculations import (
    calculate_cost,
    calculate_kwh,
    validate_appliance_input,
)
from modules.catalog import (
    CatalogDetailPanel,
    PowerCatalogDialog,
    format_watts_number,
    get_category_icon_name,
    map_catalog_to_app_category,
)
from modules.icons import get_icon
from modules.ui_theme import COLORS, FONTS
from modules.widgets import DataTable


class AppliancesView(ctk.CTkFrame):
    """Permite agregar, modificar, eliminar, buscar y clasificar aparatos eléctricos."""

    def __init__(
        self,
        master: Any,
        db: DatabaseManager,
        on_data_changed: Callable[[], None],
    ) -> None:
        super().__init__(master, fg_color="transparent")
        self.db = db
        self.on_data_changed = on_data_changed
        self._editing_id: int | None = None
        self._current_price: float = 1.85
        self._currency: str = "$"
        self._catalog_items_by_name: dict[str, dict[str, Any]] = {}
        self._last_catalog_name: str | None = None
        self._applied_catalog_watts: float | None = None
        self._catalog_dialog: PowerCatalogDialog | None = None

        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self._build_header()
        self._build_form()
        self._build_inventory()

    def _build_header(self) -> None:
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 14))

        ctk.CTkLabel(
            header,
            text="Registro de Aparatos Eléctricos",
            font=FONTS["page_title"],
            text_color=COLORS["text_primary"],
        ).pack(anchor="w")

        ctk.CTkLabel(
            header,
            text="Agrega, edita, busca y clasifica los equipos eléctricos de tu hogar.",
            font=FONTS["page_subtitle"],
            text_color=COLORS["text_secondary"],
        ).pack(anchor="w", pady=(2, 0))

    def _build_form(self) -> None:
        self.form_card = ctk.CTkFrame(
            self,
            fg_color=COLORS["bg_card"],
            corner_radius=12,
            border_width=1,
            border_color=COLORS["border"],
            width=380,
        )
        self.form_card.grid(row=1, column=0, sticky="nsew", padx=(0, 14))
        self.form_card.grid_propagate(False)
        self.form_card.grid_columnconfigure(0, weight=1)

        self._form_title = ctk.CTkLabel(
            self.form_card,
            text="Nuevo Aparato",
            font=FONTS["section_title"],
            text_color=COLORS["blue_accent"],
            anchor="w",
        )
        self._form_title.grid(row=0, column=0, sticky="ew", padx=18, pady=(16, 10))

        # Scroll interno por si la ventana se hace pequeña verticalmente
        form_scroll = ctk.CTkScrollableFrame(self.form_card, fg_color="transparent")
        form_scroll.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 8))
        self.form_card.grid_rowconfigure(1, weight=1)
        form_scroll.grid_columnconfigure(0, weight=1)

        row_idx = 0

        def add_label(text: str) -> None:
            nonlocal row_idx
            ctk.CTkLabel(
                form_scroll,
                text=text,
                font=FONTS["body_bold"],
                text_color=COLORS["text_primary"],
                anchor="w",
            ).grid(row=row_idx, column=0, sticky="w", padx=10, pady=(8, 2))
            row_idx += 1

        # Sección de consulta rápida de potencias típicas
        catalog_box = ctk.CTkFrame(
            form_scroll,
            fg_color=COLORS["bg_card_alt"],
            corner_radius=10,
            border_width=1,
            border_color=COLORS["border"],
        )
        catalog_box.grid(row=row_idx, column=0, sticky="ew", padx=10, pady=(4, 10))
        catalog_box.grid_columnconfigure(0, weight=1)
        row_idx += 1

        ctk.CTkLabel(
            catalog_box,
            text="Asistente de Potencias Típicas",
            font=FONTS["card_title"],
            text_color=COLORS["blue_accent"],
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=12, pady=(10, 2))

        ctk.CTkLabel(
            catalog_box,
            text="Si no conoces los watts de tu equipo, selecciona una referencia:",
            font=FONTS["small"],
            text_color=COLORS["text_secondary"],
            wraplength=310,
            justify="left",
            anchor="w",
        ).grid(row=1, column=0, sticky="ew", padx=12, pady=(0, 6))

        ctk.CTkLabel(
            catalog_box,
            text="Categoría del catálogo",
            font=("Segoe UI", 11, "bold"),
            text_color=COLORS["text_primary"],
            anchor="w",
        ).grid(row=2, column=0, sticky="w", padx=12, pady=(2, 2))

        cat_sel_row = ctk.CTkFrame(catalog_box, fg_color="transparent")
        cat_sel_row.grid(row=3, column=0, sticky="ew", padx=12, pady=(0, 6))
        cat_sel_row.grid_columnconfigure(1, weight=1)

        self._catalog_cat_icon = ctk.CTkLabel(
            cat_sel_row,
            text="",
            image=get_icon("cat_other", (20, 20)),
        )
        self._catalog_cat_icon.grid(row=0, column=0, padx=(0, 8))

        self.catalog_category_menu = ctk.CTkOptionMenu(
            cat_sel_row,
            values=["Otros"],
            height=34,
            fg_color=COLORS["bg_input"],
            button_color=COLORS["blue_primary"],
            button_hover_color=COLORS["blue_hover"],
            text_color=COLORS["text_primary"],
            command=self._on_catalog_category_changed,
        )
        self.catalog_category_menu.grid(row=0, column=1, sticky="ew")

        ctk.CTkLabel(
            catalog_box,
            text="Aparato del catálogo",
            font=("Segoe UI", 11, "bold"),
            text_color=COLORS["text_primary"],
            anchor="w",
        ).grid(row=4, column=0, sticky="w", padx=12, pady=(2, 2))

        self.catalog_appliance_menu = ctk.CTkOptionMenu(
            catalog_box,
            values=["Sin aparatos"],
            height=34,
            fg_color=COLORS["bg_input"],
            button_color=COLORS["blue_primary"],
            button_hover_color=COLORS["blue_hover"],
            text_color=COLORS["text_primary"],
            command=self._on_catalog_appliance_changed,
        )
        self.catalog_appliance_menu.grid(row=5, column=0, sticky="ew", padx=12, pady=(0, 8))

        self.consult_power_btn = ctk.CTkButton(
            catalog_box,
            text="Consultar potencia típica",
            image=get_icon("catalog", (16, 16)),
            compound="left",
            height=34,
            fg_color=COLORS["blue_primary"],
            hover_color=COLORS["blue_hover"],
            font=FONTS["button"],
            command=self._open_catalog_dialog,
        )
        self.consult_power_btn.grid(row=6, column=0, sticky="ew", padx=12, pady=(0, 8))

        self.catalog_detail_panel = CatalogDetailPanel(
            catalog_box,
            on_use_value=self._apply_catalog_item,
            compact=True,
        )
        self.catalog_detail_panel.grid(row=7, column=0, sticky="ew", padx=10, pady=(0, 10))

        add_label("Nombre del aparato *")
        self.name_entry = ctk.CTkEntry(
            form_scroll,
            placeholder_text="Ej. Refrigerador Samsung",
            height=36,
            fg_color=COLORS["bg_input"],
            border_color=COLORS["border"],
        )
        self.name_entry.grid(row=row_idx, column=0, sticky="ew", padx=10)
        row_idx += 1

        add_label("Categoría *")
        self.category_menu = ctk.CTkOptionMenu(
            form_scroll,
            values=["Otros"],
            height=36,
            fg_color=COLORS["bg_input"],
            button_color=COLORS["blue_primary"],
            button_hover_color=COLORS["blue_hover"],
            text_color=COLORS["text_primary"],
        )
        self.category_menu.grid(row=row_idx, column=0, sticky="ew", padx=10)
        row_idx += 1

        add_label("Potencia en watts (W) *")
        self.power_entry = ctk.CTkEntry(
            form_scroll,
            placeholder_text="Ej. 180 (manual o desde catálogo)",
            height=36,
            fg_color=COLORS["bg_input"],
            border_color=COLORS["border"],
        )
        self.power_entry.grid(row=row_idx, column=0, sticky="ew", padx=10)
        self.power_entry.bind("<KeyRelease>", lambda _e: self._on_power_edited())
        row_idx += 1

        self._power_source_lbl = ctk.CTkLabel(
            form_scroll,
            text="Puedes ingresar la potencia exacta de la etiqueta o usar el catálogo.",
            font=("Segoe UI", 10),
            text_color=COLORS["text_muted"],
            anchor="w",
            wraplength=320,
            justify="left",
        )
        self._power_source_lbl.grid(row=row_idx, column=0, sticky="w", padx=10, pady=(2, 0))
        row_idx += 1

        add_label("Horas de uso diario (máx. 24) *")
        self.hours_entry = ctk.CTkEntry(
            form_scroll,
            placeholder_text="Ej. 8",
            height=36,
            fg_color=COLORS["bg_input"],
            border_color=COLORS["border"],
        )
        self.hours_entry.grid(row=row_idx, column=0, sticky="ew", padx=10)
        self.hours_entry.bind("<KeyRelease>", lambda _e: self._update_live_preview())
        row_idx += 1

        add_label("Días de uso en el periodo *")
        self.days_entry = ctk.CTkEntry(
            form_scroll,
            placeholder_text="Ej. 30",
            height=36,
            fg_color=COLORS["bg_input"],
            border_color=COLORS["border"],
        )
        self.days_entry.grid(row=row_idx, column=0, sticky="ew", padx=10)
        self.days_entry.bind("<KeyRelease>", lambda _e: self._update_live_preview())
        row_idx += 1

        add_label("Observaciones (opcional)")
        self.obs_entry = ctk.CTkEntry(
            form_scroll,
            placeholder_text="Ej. Uso continuo en cocina",
            height=36,
            fg_color=COLORS["bg_input"],
            border_color=COLORS["border"],
        )
        self.obs_entry.grid(row=row_idx, column=0, sticky="ew", padx=10)
        row_idx += 1

        # Vista previa del cálculo en tiempo real
        preview_box = ctk.CTkFrame(
            form_scroll,
            fg_color=COLORS["bg_card_alt"],
            corner_radius=8,
            border_width=1,
            border_color=COLORS["border"],
        )
        preview_box.grid(row=row_idx, column=0, sticky="ew", padx=10, pady=(14, 10))
        row_idx += 1

        ctk.CTkLabel(
            preview_box,
            text="Estimación preliminar:",
            font=FONTS["small"],
            text_color=COLORS["text_secondary"],
        ).pack(anchor="w", padx=12, pady=(8, 0))

        self._preview_lbl = ctk.CTkLabel(
            preview_box,
            text="0.00 kWh   |   $0.00",
            font=FONTS["body_bold"],
            text_color=COLORS["green_accent"],
        )
        self._preview_lbl.pack(anchor="w", padx=12, pady=(2, 8))

        # Botones del formulario
        self._save_btn = ctk.CTkButton(
            form_scroll,
            text="Guardar Aparato",
            image=get_icon("save", (18, 18)),
            compound="left",
            fg_color=COLORS["green_primary"],
            hover_color=COLORS["green_hover"],
            font=FONTS["button"],
            height=40,
            command=self._save_appliance,
        )
        self._save_btn.grid(row=row_idx, column=0, sticky="ew", padx=10, pady=(4, 6))
        row_idx += 1

        ctk.CTkButton(
            form_scroll,
            text="Limpiar / Cancelar Edición",
            fg_color=COLORS["bg_card_alt"],
            hover_color=COLORS["nav_hover"],
            text_color=COLORS["text_primary"],
            border_width=1,
            border_color=COLORS["border"],
            font=FONTS["body"],
            height=34,
            command=self._reset_form,
        ).grid(row=row_idx, column=0, sticky="ew", padx=10, pady=(0, 8))

    def _build_inventory(self) -> None:
        right = ctk.CTkFrame(self, fg_color="transparent")
        right.grid(row=1, column=1, sticky="nsew")
        right.grid_rowconfigure(1, weight=1)
        right.grid_columnconfigure(0, weight=1)

        # Barra de búsqueda y acciones
        toolbar = ctk.CTkFrame(
            right,
            fg_color=COLORS["bg_card"],
            corner_radius=12,
            border_width=1,
            border_color=COLORS["border"],
        )
        toolbar.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        toolbar.grid_columnconfigure(0, weight=1)

        search_row = ctk.CTkFrame(toolbar, fg_color="transparent")
        search_row.grid(row=0, column=0, sticky="ew", padx=12, pady=10)
        search_row.grid_columnconfigure(0, weight=1)

        self.search_entry = ctk.CTkEntry(
            search_row,
            placeholder_text="Buscar por nombre, categoría u observación...",
            height=36,
            fg_color=COLORS["bg_input"],
            border_color=COLORS["border"],
        )
        self.search_entry.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        self.search_entry.bind("<KeyRelease>", lambda _e: self._load_table())

        self.filter_category = ctk.CTkOptionMenu(
            search_row,
            values=["Todas"],
            width=170,
            height=36,
            fg_color=COLORS["bg_input"],
            button_color=COLORS["blue_primary"],
            button_hover_color=COLORS["blue_hover"],
            text_color=COLORS["text_primary"],
            command=lambda _v: self._load_table(),
        )
        self.filter_category.grid(row=0, column=1, padx=(0, 8))

        ctk.CTkButton(
            search_row,
            text="Editar",
            image=get_icon("edit", (16, 16)),
            compound="left",
            width=95,
            height=36,
            fg_color=COLORS["blue_primary"],
            hover_color=COLORS["blue_hover"],
            font=FONTS["button"],
            command=self._load_selected_for_edit,
        ).grid(row=0, column=2, padx=(0, 6))

        ctk.CTkButton(
            search_row,
            text="Eliminar",
            image=get_icon("delete", (16, 16)),
            compound="left",
            width=105,
            height=36,
            fg_color=COLORS["danger"],
            hover_color=COLORS["danger_hover"],
            font=FONTS["button"],
            command=self._delete_selected,
        ).grid(row=0, column=3)

        self.table = DataTable(
            right,
            columns=[
                {"id": "id", "label": "ID", "width": 48, "anchor": "center", "stretch": False},
                {"id": "name", "label": "Nombre", "width": 170, "anchor": "w"},
                {"id": "category", "label": "Categoría", "width": 125, "anchor": "w"},
                {"id": "watts", "label": "Potencia (W)", "width": 95, "anchor": "e"},
                {"id": "hours", "label": "Hrs/día", "width": 70, "anchor": "e"},
                {"id": "days", "label": "Días", "width": 60, "anchor": "e"},
                {"id": "kwh", "label": "kWh", "width": 85, "anchor": "e"},
                {"id": "cost", "label": "Costo", "width": 85, "anchor": "e"},
                {"id": "obs", "label": "Observaciones", "width": 150, "anchor": "w"},
            ],
            on_double_click=lambda _iid: self._load_selected_for_edit(),
        )
        self.table.grid(row=1, column=0, sticky="nsew")

        footer = ctk.CTkFrame(
            right,
            fg_color=COLORS["bg_card"],
            corner_radius=10,
            border_width=1,
            border_color=COLORS["border"],
        )
        footer.grid(row=2, column=0, sticky="ew", pady=(10, 0))

        self._footer_lbl = ctk.CTkLabel(
            footer,
            text="0 aparatos mostrados | Consumo total: 0.00 kWh | Costo estimado: $0.00",
            font=FONTS["body_bold"],
            text_color=COLORS["text_primary"],
        )
        self._footer_lbl.pack(side="left", padx=14, pady=8)

    def _on_catalog_category_changed(self, category: str) -> None:
        self._catalog_cat_icon.configure(
            image=get_icon(get_category_icon_name(category), (20, 20))
        )
        try:
            items = self.db.get_catalog_appliances(categoria=category)
        except DatabaseError:
            items = []

        self._catalog_items_by_name = {it["nombre"]: it for it in items}
        names = [it["nombre"] for it in items]
        if names:
            current = self.catalog_appliance_menu.get()
            self.catalog_appliance_menu.configure(values=names)
            selected_name = current if current in self._catalog_items_by_name else names[0]
            self.catalog_appliance_menu.set(selected_name)
            self._on_catalog_appliance_changed(selected_name)
        else:
            self.catalog_appliance_menu.configure(values=["Sin aparatos"])
            self.catalog_appliance_menu.set("Sin aparatos")
            self.catalog_detail_panel.set_appliance(None)

    def _on_catalog_appliance_changed(self, appliance_name: str) -> None:
        item = self._catalog_items_by_name.get(appliance_name)
        self.catalog_detail_panel.set_appliance(item)

    def _apply_catalog_item(self, item: dict[str, Any]) -> None:
        """Transfiere los datos del aparato seleccionado del catálogo al formulario."""
        # Sincronizar los selectores del catálogo si vino desde la ventana modal
        if item["categoria"] in self.catalog_category_menu.cget("values"):
            self.catalog_category_menu.set(item["categoria"])
            self._catalog_cat_icon.configure(
                image=get_icon(get_category_icon_name(item["categoria"]), (20, 20))
            )
            try:
                cat_items = self.db.get_catalog_appliances(categoria=item["categoria"])
            except DatabaseError:
                cat_items = []
            self._catalog_items_by_name = {it["nombre"]: it for it in cat_items}
            names = [it["nombre"] for it in cat_items]
            if names:
                self.catalog_appliance_menu.configure(values=names)
                if item["nombre"] in self._catalog_items_by_name:
                    self.catalog_appliance_menu.set(item["nombre"])
        self.catalog_detail_panel.set_appliance(item)

        suggested = float(item["potencia_sugerida"])
        self._applied_catalog_watts = suggested
        self.power_entry.delete(0, "end")
        self.power_entry.insert(0, format_watts_number(suggested))

        current_name = self.name_entry.get().strip()
        if not current_name or current_name == self._last_catalog_name:
            self.name_entry.delete(0, "end")
            self.name_entry.insert(0, item["nombre"])
            self._last_catalog_name = item["nombre"]

            available_cats = list(self.category_menu.cget("values"))
            mapped_cat = map_catalog_to_app_category(
                item["categoria"], item["nombre"], available_cats
            )
            if mapped_cat in available_cats:
                self.category_menu.set(mapped_cat)

        self._power_source_lbl.configure(
            text=f"Valor aproximado sugerido ({format_watts_number(suggested)} W). Puedes editarlo si conoces el dato exacto.",
            text_color=COLORS["blue_accent"],
        )
        self._update_live_preview()

    def _open_catalog_dialog(self) -> None:
        if self._catalog_dialog is not None and self._catalog_dialog.winfo_exists():
            self._catalog_dialog.focus()
            return
        selected_cat = self.catalog_category_menu.get()
        selected_app = self.catalog_appliance_menu.get()
        self._catalog_dialog = PowerCatalogDialog(
            self,
            db=self.db,
            on_select_appliance=self._apply_catalog_item,
            initial_category=selected_cat or None,
            initial_appliance_name=selected_app,
        )

    def _on_power_edited(self) -> None:
        raw = self.power_entry.get().strip()
        if not raw:
            self._power_source_lbl.configure(
                text="Puedes ingresar la potencia exacta de la etiqueta o usar el catálogo.",
                text_color=COLORS["text_muted"],
            )
        elif self._applied_catalog_watts is not None:
            try:
                val = float(raw.replace(",", "."))
                if abs(val - self._applied_catalog_watts) < 1e-6:
                    self._power_source_lbl.configure(
                        text=f"Valor aproximado sugerido ({format_watts_number(self._applied_catalog_watts)} W). Puedes editarlo si conoces el dato exacto.",
                        text_color=COLORS["blue_accent"],
                    )
                else:
                    self._power_source_lbl.configure(
                        text=f"Potencia ajustada manualmente (referencia catálogo: {format_watts_number(self._applied_catalog_watts)} W).",
                        text_color=COLORS["amber"],
                    )
            except ValueError:
                self._power_source_lbl.configure(
                    text="Ingresa un número válido mayor que cero.",
                    text_color=COLORS["danger"],
                )
        else:
            self._power_source_lbl.configure(
                text="Potencia ingresada manualmente.",
                text_color=COLORS["text_secondary"],
            )
        self._update_live_preview()

    def _update_live_preview(self) -> None:
        try:
            watts = float(self.power_entry.get().strip().replace(",", "."))
            hours = float(self.hours_entry.get().strip().replace(",", "."))
            days = float(self.days_entry.get().strip().replace(",", "."))
            if watts > 0 and 0 < hours <= 24 and days > 0:
                kwh = calculate_kwh(watts, hours, days)
                cost = calculate_cost(kwh, self._current_price)
                self._preview_lbl.configure(
                    text=f"{kwh:,.2f} kWh   |   {self._currency}{cost:,.2f}",
                    text_color=COLORS["green_accent"],
                )
                return
        except ValueError:
            pass
        self._preview_lbl.configure(
            text="Completa valores válidos para previsualizar",
            text_color=COLORS["text_muted"],
        )

    def _save_appliance(self) -> None:
        ok, err, data = validate_appliance_input(
            name=self.name_entry.get(),
            category_name=self.category_menu.get(),
            power_raw=self.power_entry.get(),
            hours_raw=self.hours_entry.get(),
            days_raw=self.days_entry.get(),
            observations=self.obs_entry.get(),
        )
        if not ok or data is None:
            messagebox.showwarning("Datos inválidos", err)
            return

        try:
            if self._editing_id is None:
                self.db.add_appliance(
                    name=data["name"],
                    category_name=data["category_name"],
                    power_watts=data["power_watts"],
                    daily_hours=data["daily_hours"],
                    usage_days=data["usage_days"],
                    observations=data["observations"],
                )
                messagebox.showinfo(
                    "Registro exitoso",
                    f"El aparato '{data['name']}' fue agregado correctamente.",
                )
            else:
                self.db.update_appliance(
                    appliance_id=self._editing_id,
                    name=data["name"],
                    category_name=data["category_name"],
                    power_watts=data["power_watts"],
                    daily_hours=data["daily_hours"],
                    usage_days=data["usage_days"],
                    observations=data["observations"],
                )
                messagebox.showinfo(
                    "Actualización exitosa",
                    f"El aparato '{data['name']}' fue actualizado correctamente.",
                )
        except DatabaseError as exc:
            messagebox.showerror("Error al guardar", str(exc))
            return

        self._reset_form()
        self.on_data_changed()

    def _load_selected_for_edit(self) -> None:
        selected = self.table.get_selected_iid()
        if selected is None:
            messagebox.showinfo(
                "Selecciona un aparato",
                "Haz clic en un aparato de la tabla para poder editarlo.",
            )
            return

        try:
            item = self.db.get_appliance_by_id(int(selected))
        except (ValueError, DatabaseError) as exc:
            messagebox.showerror("Error", str(exc))
            return

        if item is None:
            messagebox.showwarning("No encontrado", "El aparato ya no existe en la base de datos.")
            self.refresh()
            return

        self._editing_id = item["id"]
        self._last_catalog_name = None
        self._applied_catalog_watts = None
        self._form_title.configure(
            text=f"Editando Aparato #{item['id']}",
            text_color=COLORS["amber"],
        )
        self._save_btn.configure(
            text="Actualizar Aparato",
            fg_color=COLORS["blue_primary"],
            hover_color=COLORS["blue_hover"],
        )

        self.name_entry.delete(0, "end")
        self.name_entry.insert(0, item["name"])

        self.category_menu.set(item["category_name"])

        self.power_entry.delete(0, "end")
        self.power_entry.insert(0, str(item["power_watts"]))

        self.hours_entry.delete(0, "end")
        self.hours_entry.insert(0, str(item["daily_hours"]))

        self.days_entry.delete(0, "end")
        self.days_entry.insert(0, str(item["usage_days"]))

        self.obs_entry.delete(0, "end")
        self.obs_entry.insert(0, item["observations"])

        self._power_source_lbl.configure(
            text="Editando potencia guardada. Puedes ajustarla manualmente o usar el catálogo.",
            text_color=COLORS["text_secondary"],
        )
        self._update_live_preview()

    def _delete_selected(self) -> None:
        selected = self.table.get_selected_iid()
        if selected is None:
            messagebox.showinfo(
                "Selecciona un aparato",
                "Selecciona el aparato que deseas eliminar de la tabla.",
            )
            return

        try:
            item = self.db.get_appliance_by_id(int(selected))
        except (ValueError, DatabaseError) as exc:
            messagebox.showerror("Error", str(exc))
            return

        if item is None:
            self.refresh()
            return

        confirm = messagebox.askyesno(
            "Confirmar eliminación",
            f"¿Estás seguro de que deseas eliminar el aparato '{item['name']}'?\nEsta acción no se puede deshacer.",
        )
        if not confirm:
            return

        try:
            self.db.delete_appliance(item["id"])
        except DatabaseError as exc:
            messagebox.showerror("Error al eliminar", str(exc))
            return

        if self._editing_id == item["id"]:
            self._reset_form()

        messagebox.showinfo("Eliminado", f"Se eliminó '{item['name']}' correctamente.")
        self.on_data_changed()

    def _reset_form(self) -> None:
        self._editing_id = None
        self._last_catalog_name = None
        self._applied_catalog_watts = None
        self._form_title.configure(text="Nuevo Aparato", text_color=COLORS["blue_accent"])
        self._save_btn.configure(
            text="Guardar Aparato",
            fg_color=COLORS["green_primary"],
            hover_color=COLORS["green_hover"],
        )
        for entry in (self.name_entry, self.power_entry, self.hours_entry, self.days_entry, self.obs_entry):
            entry.delete(0, "end")
        self._power_source_lbl.configure(
            text="Puedes ingresar la potencia exacta de la etiqueta o usar el catálogo.",
            text_color=COLORS["text_muted"],
        )
        self._update_live_preview()

    def _load_table(self) -> None:
        try:
            appliances = self.db.get_appliances(
                search_query=self.search_entry.get(),
                category_name=self.filter_category.get(),
            )
        except DatabaseError as exc:
            messagebox.showerror("Error de consulta", str(exc))
            return

        rows: list[tuple[Any, ...]] = []
        iids: list[str] = []
        total_kwh = 0.0
        total_cost = 0.0

        for item in appliances:
            kwh = calculate_kwh(item["power_watts"], item["daily_hours"], item["usage_days"])
            cost = calculate_cost(kwh, self._current_price)
            total_kwh += kwh
            total_cost += cost
            rows.append(
                (
                    item["id"],
                    item["name"],
                    item["category_name"],
                    f"{item['power_watts']:,.1f}",
                    f"{item['daily_hours']:,.2f}",
                    f"{item['usage_days']:,.1f}",
                    f"{kwh:,.2f}",
                    f"{self._currency}{cost:,.2f}",
                    item["observations"] or "—",
                )
            )
            iids.append(str(item["id"]))

        self.table.set_rows(rows, iids)
        self._footer_lbl.configure(
            text=(
                f"{len(appliances)} aparatos mostrados   |   "
                f"Consumo total: {total_kwh:,.2f} kWh   |   "
                f"Costo estimado: {self._currency}{total_cost:,.2f}"
            )
        )

    def refresh_theme(self) -> None:
        self.table.refresh_theme()
        if self._catalog_dialog is not None and self._catalog_dialog.winfo_exists():
            self._catalog_dialog.table.refresh_theme()

    def refresh(self) -> None:
        try:
            settings = self.db.get_all_settings()
            categories = [c["name"] for c in self.db.get_categories()]
            catalog_categories = self.db.get_catalog_categories()
        except DatabaseError as exc:
            messagebox.showerror("Error de base de datos", str(exc))
            return

        self._current_price = float(settings.get("price_per_kwh", "1.85"))
        self._currency = settings.get("currency_symbol", "$")

        if categories:
            current_cat = self.category_menu.get()
            self.category_menu.configure(values=categories)
            if current_cat in categories:
                self.category_menu.set(current_cat)
            else:
                self.category_menu.set(categories[0])

            filter_vals = ["Todas"] + categories
            current_filter = self.filter_category.get()
            self.filter_category.configure(values=filter_vals)
            self.filter_category.set(current_filter if current_filter in filter_vals else "Todas")

        if catalog_categories:
            curr_cat_cat = self.catalog_category_menu.get()
            self.catalog_category_menu.configure(values=catalog_categories)
            selected_cat = curr_cat_cat if curr_cat_cat in catalog_categories else catalog_categories[0]
            self.catalog_category_menu.set(selected_cat)
            self._on_catalog_category_changed(selected_cat)

        self._update_live_preview()
        self._load_table()
