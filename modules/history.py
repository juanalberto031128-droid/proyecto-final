"""Módulo de historial de consumo y comparación de registros anteriores."""

from __future__ import annotations

from datetime import datetime
from tkinter import messagebox
from typing import Any, Callable

import customtkinter as ctk

from database.database import DatabaseError, DatabaseManager
from modules.calculations import compare_periods
from modules.icons import get_icon
from modules.ui_theme import COLORS, FONTS
from modules.widgets import DataTable


class HistoryView(ctk.CTkFrame):
    """Permite guardar snapshots de cálculo, consultar registros anteriores y ver su detalle."""

    def __init__(
        self,
        master: Any,
        db: DatabaseManager,
        on_data_changed: Callable[[], None],
    ) -> None:
        super().__init__(master, fg_color="transparent")
        self.db = db
        self.on_data_changed = on_data_changed
        self._currency = "$"
        self._history_cache: list[dict[str, Any]] = []

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        self.grid_rowconfigure(3, weight=1)

        self._build_header()
        self._build_save_bar()
        self._build_tables()

    def _build_header(self) -> None:
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 12))

        ctk.CTkLabel(
            header,
            text="Historial de Consumo Eléctrico",
            font=FONTS["page_title"],
            text_color=COLORS["text_primary"],
        ).pack(anchor="w")

        ctk.CTkLabel(
            header,
            text="Guarda periodos de cálculo y consulta el comportamiento histórico de tu hogar.",
            font=FONTS["page_subtitle"],
            text_color=COLORS["text_secondary"],
        ).pack(anchor="w", pady=(2, 0))

    def _build_save_bar(self) -> None:
        bar = ctk.CTkFrame(
            self,
            fg_color=COLORS["bg_card"],
            corner_radius=12,
            border_width=1,
            border_color=COLORS["border"],
        )
        bar.grid(row=1, column=0, sticky="ew", pady=(0, 12))
        bar.grid_columnconfigure(0, weight=2)
        bar.grid_columnconfigure(1, weight=2)

        self.period_entry = ctk.CTkEntry(
            bar,
            height=36,
            placeholder_text="Nombre del periodo (ej. Noviembre 2026)",
            fg_color=COLORS["bg_input"],
            border_color=COLORS["border"],
        )
        self.period_entry.grid(row=0, column=0, sticky="ew", padx=(12, 8), pady=12)

        self.notes_entry = ctk.CTkEntry(
            bar,
            height=36,
            placeholder_text="Notas opcionales (ej. Temporada de verano)",
            fg_color=COLORS["bg_input"],
            border_color=COLORS["border"],
        )
        self.notes_entry.grid(row=0, column=1, sticky="ew", padx=(0, 8), pady=12)

        ctk.CTkButton(
            bar,
            text="Guardar Periodo Actual",
            image=get_icon("save", (18, 18)),
            compound="left",
            height=36,
            fg_color=COLORS["green_primary"],
            hover_color=COLORS["green_hover"],
            font=FONTS["button"],
            command=self._save_snapshot,
        ).grid(row=0, column=2, padx=(0, 8), pady=12)

        ctk.CTkButton(
            bar,
            text="Eliminar",
            image=get_icon("delete", (16, 16)),
            compound="left",
            width=105,
            height=36,
            fg_color=COLORS["danger"],
            hover_color=COLORS["danger_hover"],
            font=FONTS["button"],
            command=self._delete_selected,
        ).grid(row=0, column=3, padx=(0, 12), pady=12)

    def _build_tables(self) -> None:
        top_section = ctk.CTkFrame(self, fg_color="transparent")
        top_section.grid(row=2, column=0, sticky="nsew", pady=(0, 10))
        top_section.grid_rowconfigure(1, weight=1)
        top_section.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            top_section,
            text="Periodos Guardados (haz clic en uno para ver su desglose)",
            font=FONTS["section_title"],
            text_color=COLORS["text_primary"],
        ).grid(row=0, column=0, sticky="w", pady=(0, 6))

        self.history_table = DataTable(
            top_section,
            height=7,
            columns=[
                {"id": "id", "label": "ID", "width": 50, "anchor": "center", "stretch": False},
                {"id": "period", "label": "Periodo", "width": 190, "anchor": "w"},
                {"id": "household", "label": "Hogar", "width": 130, "anchor": "w"},
                {"id": "count", "label": "Aparatos", "width": 80, "anchor": "center"},
                {"id": "price", "label": "Tarifa/kWh", "width": 95, "anchor": "e"},
                {"id": "kwh", "label": "Consumo Total", "width": 120, "anchor": "e"},
                {"id": "cost", "label": "Costo Total", "width": 110, "anchor": "e"},
                {"id": "date", "label": "Fecha de Registro", "width": 145, "anchor": "center"},
            ],
            on_select=self._on_history_select,
        )
        self.history_table.grid(row=1, column=0, sticky="nsew")

        bottom_section = ctk.CTkFrame(self, fg_color="transparent")
        bottom_section.grid(row=3, column=0, sticky="nsew")
        bottom_section.grid_rowconfigure(1, weight=1)
        bottom_section.grid_columnconfigure(0, weight=1)

        header_det = ctk.CTkFrame(bottom_section, fg_color="transparent")
        header_det.grid(row=0, column=0, sticky="ew", pady=(0, 6))
        header_det.grid_columnconfigure(0, weight=1)

        self._detail_title = ctk.CTkLabel(
            header_det,
            text="Detalle del Periodo Seleccionado",
            font=FONTS["section_title"],
            text_color=COLORS["blue_accent"],
        )
        self._detail_title.grid(row=0, column=0, sticky="w")

        self._delta_lbl = ctk.CTkLabel(
            header_det,
            text="",
            font=FONTS["body_bold"],
            text_color=COLORS["text_secondary"],
        )
        self._delta_lbl.grid(row=0, column=1, sticky="e")

        self.detail_table = DataTable(
            bottom_section,
            height=7,
            columns=[
                {"id": "name", "label": "Aparato", "width": 190, "anchor": "w"},
                {"id": "category", "label": "Categoría", "width": 135, "anchor": "w"},
                {"id": "watts", "label": "Potencia (W)", "width": 95, "anchor": "e"},
                {"id": "hours", "label": "Hrs/día", "width": 75, "anchor": "e"},
                {"id": "days", "label": "Días", "width": 65, "anchor": "e"},
                {"id": "kwh", "label": "Consumo (kWh)", "width": 115, "anchor": "e"},
                {"id": "cost", "label": "Costo", "width": 100, "anchor": "e"},
            ],
        )
        self.detail_table.grid(row=1, column=0, sticky="nsew")

    def _save_snapshot(self) -> None:
        period = self.period_entry.get().strip() or datetime.now().strftime("Periodo %Y-%m-%d %H:%M")
        notes = self.notes_entry.get().strip()
        try:
            self.db.save_calculation_snapshot(period, notes=notes)
        except DatabaseError as exc:
            messagebox.showwarning("No se pudo guardar", str(exc))
            return

        self.period_entry.delete(0, "end")
        self.notes_entry.delete(0, "end")
        messagebox.showinfo("Guardado", f"Periodo '{period}' guardado en el historial.")
        self.on_data_changed()

    def _delete_selected(self) -> None:
        selected = self.history_table.get_selected_iid()
        if selected is None:
            messagebox.showinfo("Selecciona un registro", "Selecciona un periodo de la tabla para eliminarlo.")
            return

        if not messagebox.askyesno(
            "Confirmar eliminación",
            "¿Deseas eliminar este registro histórico y su desglose de consumo?",
        ):
            return

        try:
            self.db.delete_history(int(selected))
        except (ValueError, DatabaseError) as exc:
            messagebox.showerror("Error", str(exc))
            return

        self.detail_table.set_rows([])
        self._detail_title.configure(text="Detalle del Periodo Seleccionado")
        self._delta_lbl.configure(text="")
        self.on_data_changed()

    def _on_history_select(self, iid: str | None) -> None:
        if iid is None:
            return
        try:
            hid = int(iid)
            header, items = self.db.get_history_detail(hid)
        except (ValueError, DatabaseError) as exc:
            messagebox.showerror("Error", str(exc))
            return

        if header is None:
            return

        note_suffix = f"   |   Nota: {header['notes']}" if header.get("notes") else ""
        self._detail_title.configure(
            text=f"Detalle: {header['period_name']} ({header['created_at']}){note_suffix}"
        )

        # Comparar con el registro cronológicamente anterior si existe
        idx = next((i for i, h in enumerate(self._history_cache) if h["id"] == hid), -1)
        if idx != -1 and idx + 1 < len(self._history_cache):
            prev = self._history_cache[idx + 1]
            delta = compare_periods(prev, header)
            sign_k = "+" if delta["kwh_diff"] >= 0 else ""
            sign_c = "+" if delta["cost_diff"] >= 0 else ""
            self._delta_lbl.configure(
                text=(
                    f"vs '{prev['period_name']}': "
                    f"{sign_k}{delta['kwh_diff']:,.2f} kWh ({sign_k}{delta['kwh_pct']:.1f}%)   |   "
                    f"{sign_c}{self._currency}{delta['cost_diff']:,.2f}"
                ),
                text_color=COLORS["amber"] if delta["kwh_diff"] > 0 else COLORS["green_accent"],
            )
        else:
            self._delta_lbl.configure(text="Primer periodo registrado", text_color=COLORS["text_muted"])

        rows = [
            (
                item["appliance_name"],
                item["category_name"],
                f"{item['power_watts']:,.1f}",
                f"{item['daily_hours']:,.2f}",
                f"{item['usage_days']:,.1f}",
                f"{item['kwh']:,.2f}",
                f"{self._currency}{item['cost']:,.2f}",
            )
            for item in items
        ]
        self.detail_table.set_rows(rows)

    def refresh_theme(self) -> None:
        self.history_table.refresh_theme()
        self.detail_table.refresh_theme()

    def refresh(self) -> None:
        try:
            settings = self.db.get_all_settings()
            self._history_cache = self.db.get_history()
        except DatabaseError as exc:
            messagebox.showerror("Error de base de datos", str(exc))
            return

        self._currency = settings.get("currency_symbol", "$")
        rows: list[tuple[Any, ...]] = []
        iids: list[str] = []
        for h in self._history_cache:
            rows.append(
                (
                    h["id"],
                    h["period_name"],
                    h["household_name"],
                    h["appliance_count"],
                    f"{self._currency}{h['price_per_kwh']:,.2f}",
                    f"{h['total_kwh']:,.2f} kWh",
                    f"{self._currency}{h['total_cost']:,.2f}",
                    h["created_at"],
                )
            )
            iids.append(str(h["id"]))

        self.history_table.set_rows(rows, iids)
        if iids:
            self.history_table.tree.selection_set(iids[0])
            self._on_history_select(iids[0])
        else:
            self.detail_table.set_rows([])
            self._detail_title.configure(text="Detalle del Periodo Seleccionado")
            self._delta_lbl.configure(text="")
