"""Módulo Calculadora de Consumo Eléctrico."""

from __future__ import annotations

from datetime import datetime
from tkinter import messagebox
from typing import Any, Callable

import customtkinter as ctk

from database.database import DatabaseError, DatabaseManager
from modules.calculations import (
    build_consumption_dataframe,
    calculate_cost,
    calculate_kwh,
    summarize_consumption,
    validate_appliance_input,
    validate_positive_number,
)
from modules.icons import get_icon
from modules.ui_theme import COLORS, FONTS
from modules.widgets import DataTable


class CalculatorView(ctk.CTkFrame):
    """Calculadora eléctrica: tarifa global, simulador individual y total del hogar."""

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
        self._price = 1.85

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        self._build_header()
        self._build_top_cards()
        self._build_results_table()

    def _build_header(self) -> None:
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header,
            text="Calculadora de Consumo Eléctrico",
            font=FONTS["page_title"],
            text_color=COLORS["text_primary"],
        ).grid(row=0, column=0, sticky="w")

        formula_badge = ctk.CTkFrame(
            header,
            fg_color=COLORS["bg_card"],
            corner_radius=8,
            border_width=1,
            border_color=COLORS["border"],
        )
        formula_badge.grid(row=0, column=1, sticky="e")

        ctk.CTkLabel(
            formula_badge,
            text="kWh = (Watts × Horas × Días) / 1000   |   Costo = kWh × Precio/kWh",
            font=FONTS["small"],
            text_color=COLORS["blue_accent"],
        ).pack(padx=12, pady=6)

    def _build_top_cards(self) -> None:
        top = ctk.CTkFrame(self, fg_color="transparent")
        top.grid(row=1, column=0, sticky="ew", pady=(0, 14))
        top.grid_columnconfigure(0, weight=1)
        top.grid_columnconfigure(1, weight=2)

        # Panel izquierdo: tarifa + guardar snapshot
        tariff_card = ctk.CTkFrame(
            top,
            fg_color=COLORS["bg_card"],
            corner_radius=12,
            border_width=1,
            border_color=COLORS["border"],
        )
        tariff_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        tariff_card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            tariff_card,
            text="Tarifa Eléctrica y Periodo",
            font=FONTS["section_title"],
            text_color=COLORS["blue_accent"],
        ).grid(row=0, column=0, sticky="w", padx=16, pady=(14, 8))

        ctk.CTkLabel(
            tariff_card,
            text="Precio estimado por kWh:",
            font=FONTS["body_bold"],
            text_color=COLORS["text_primary"],
        ).grid(row=1, column=0, sticky="w", padx=16, pady=(2, 2))

        price_row = ctk.CTkFrame(tariff_card, fg_color="transparent")
        price_row.grid(row=2, column=0, sticky="ew", padx=16, pady=(0, 10))
        price_row.grid_columnconfigure(0, weight=1)

        self.price_entry = ctk.CTkEntry(
            price_row,
            height=36,
            fg_color=COLORS["bg_input"],
            border_color=COLORS["border"],
            placeholder_text="Ej. 1.85",
        )
        self.price_entry.grid(row=0, column=0, sticky="ew", padx=(0, 8))

        ctk.CTkButton(
            price_row,
            text="Aplicar Tarifa",
            width=120,
            height=36,
            fg_color=COLORS["blue_primary"],
            hover_color=COLORS["blue_hover"],
            font=FONTS["button"],
            command=self._apply_price,
        ).grid(row=0, column=1)

        ctk.CTkLabel(
            tariff_card,
            text="Guardar cálculo actual en historial:",
            font=FONTS["body_bold"],
            text_color=COLORS["text_primary"],
        ).grid(row=3, column=0, sticky="w", padx=16, pady=(4, 2))

        self.period_entry = ctk.CTkEntry(
            tariff_card,
            height=36,
            fg_color=COLORS["bg_input"],
            border_color=COLORS["border"],
            placeholder_text="Ej. Recibo Enero 2027",
        )
        self.period_entry.grid(row=4, column=0, sticky="ew", padx=16, pady=(0, 8))

        ctk.CTkButton(
            tariff_card,
            text="Guardar Cálculo en Historial",
            image=get_icon("save", (18, 18)),
            compound="left",
            height=38,
            fg_color=COLORS["green_primary"],
            hover_color=COLORS["green_hover"],
            font=FONTS["button"],
            command=self._save_to_history,
        ).grid(row=5, column=0, sticky="ew", padx=16, pady=(0, 14))

        # Panel derecho: simulador rápido de un aparato
        sim_card = ctk.CTkFrame(
            top,
            fg_color=COLORS["bg_card"],
            corner_radius=12,
            border_width=1,
            border_color=COLORS["border"],
        )
        sim_card.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        for c in range(3):
            sim_card.grid_columnconfigure(c, weight=1)

        ctk.CTkLabel(
            sim_card,
            text="Simulador de Cálculo Individual",
            font=FONTS["section_title"],
            text_color=COLORS["green_accent"],
        ).grid(row=0, column=0, columnspan=3, sticky="w", padx=16, pady=(14, 8))

        ctk.CTkLabel(sim_card, text="Nombre del aparato", font=FONTS["small"], text_color=COLORS["text_secondary"]).grid(
            row=1, column=0, sticky="w", padx=(16, 6)
        )
        ctk.CTkLabel(sim_card, text="Categoría", font=FONTS["small"], text_color=COLORS["text_secondary"]).grid(
            row=1, column=1, sticky="w", padx=6
        )
        ctk.CTkLabel(sim_card, text="Potencia (W)", font=FONTS["small"], text_color=COLORS["text_secondary"]).grid(
            row=1, column=2, sticky="w", padx=(6, 16)
        )

        self.sim_name = ctk.CTkEntry(sim_card, height=34, placeholder_text="Ej. Calefactor", fg_color=COLORS["bg_input"], border_color=COLORS["border"])
        self.sim_name.grid(row=2, column=0, sticky="ew", padx=(16, 6), pady=(2, 8))

        self.sim_category = ctk.CTkOptionMenu(
            sim_card,
            values=["Otros"],
            height=34,
            fg_color=COLORS["bg_input"],
            button_color=COLORS["blue_primary"],
            button_hover_color=COLORS["blue_hover"],
            text_color=COLORS["text_primary"],
        )
        self.sim_category.grid(row=2, column=1, sticky="ew", padx=6, pady=(2, 8))

        self.sim_watts = ctk.CTkEntry(sim_card, height=34, placeholder_text="1500", fg_color=COLORS["bg_input"], border_color=COLORS["border"])
        self.sim_watts.grid(row=2, column=2, sticky="ew", padx=(6, 16), pady=(2, 8))

        ctk.CTkLabel(sim_card, text="Horas diarias (0-24)", font=FONTS["small"], text_color=COLORS["text_secondary"]).grid(
            row=3, column=0, sticky="w", padx=(16, 6)
        )
        ctk.CTkLabel(sim_card, text="Días del periodo", font=FONTS["small"], text_color=COLORS["text_secondary"]).grid(
            row=3, column=1, sticky="w", padx=6
        )
        ctk.CTkLabel(sim_card, text="Tarifa simulación ($/kWh)", font=FONTS["small"], text_color=COLORS["text_secondary"]).grid(
            row=3, column=2, sticky="w", padx=(6, 16)
        )

        self.sim_hours = ctk.CTkEntry(sim_card, height=34, placeholder_text="3", fg_color=COLORS["bg_input"], border_color=COLORS["border"])
        self.sim_hours.grid(row=4, column=0, sticky="ew", padx=(16, 6), pady=(2, 10))

        self.sim_days = ctk.CTkEntry(sim_card, height=34, placeholder_text="30", fg_color=COLORS["bg_input"], border_color=COLORS["border"])
        self.sim_days.grid(row=4, column=1, sticky="ew", padx=6, pady=(2, 10))

        self.sim_price = ctk.CTkEntry(sim_card, height=34, placeholder_text="1.85", fg_color=COLORS["bg_input"], border_color=COLORS["border"])
        self.sim_price.grid(row=4, column=2, sticky="ew", padx=(6, 16), pady=(2, 10))

        result_bar = ctk.CTkFrame(
            sim_card,
            fg_color=COLORS["bg_card_alt"],
            corner_radius=8,
            border_width=1,
            border_color=COLORS["border"],
        )
        result_bar.grid(row=5, column=0, columnspan=3, sticky="ew", padx=16, pady=(0, 14))
        result_bar.grid_columnconfigure(0, weight=1)

        self._sim_result_lbl = ctk.CTkLabel(
            result_bar,
            text="Resultado: 0.00 kWh   |   Costo: $0.00   |   Diario: 0.00 kWh/día",
            font=FONTS["body_bold"],
            text_color=COLORS["text_primary"],
        )
        self._sim_result_lbl.grid(row=0, column=0, sticky="w", padx=12, pady=10)

        btn_box = ctk.CTkFrame(result_bar, fg_color="transparent")
        btn_box.grid(row=0, column=1, sticky="e", padx=8, pady=6)

        ctk.CTkButton(
            btn_box,
            text="Calcular",
            width=95,
            height=32,
            fg_color=COLORS["blue_primary"],
            hover_color=COLORS["blue_hover"],
            font=FONTS["button"],
            command=self._run_simulation,
        ).pack(side="left", padx=(0, 6))

        ctk.CTkButton(
            btn_box,
            text="Registrar Aparato",
            width=135,
            height=32,
            fg_color=COLORS["green_primary"],
            hover_color=COLORS["green_hover"],
            font=FONTS["button"],
            command=self._register_simulated_appliance,
        ).pack(side="left")

    def _build_results_table(self) -> None:
        container = ctk.CTkFrame(self, fg_color="transparent")
        container.grid(row=2, column=0, sticky="nsew")
        container.grid_rowconfigure(1, weight=1)
        container.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            container,
            text="Desglose Individual y Consumo Total de Aparatos Registrados",
            font=FONTS["section_title"],
            text_color=COLORS["text_primary"],
        ).grid(row=0, column=0, sticky="w", pady=(0, 8))

        self.table = DataTable(
            container,
            columns=[
                {"id": "name", "label": "Aparato", "width": 190, "anchor": "w"},
                {"id": "category", "label": "Categoría", "width": 135, "anchor": "w"},
                {"id": "watts", "label": "Potencia (W)", "width": 100, "anchor": "e"},
                {"id": "hours", "label": "Horas/día", "width": 85, "anchor": "e"},
                {"id": "days", "label": "Días", "width": 70, "anchor": "e"},
                {"id": "kwh", "label": "Consumo (kWh)", "width": 115, "anchor": "e"},
                {"id": "cost", "label": "Costo Estimado", "width": 115, "anchor": "e"},
                {"id": "pct", "label": "% del Total", "width": 90, "anchor": "e"},
            ],
        )
        self.table.grid(row=1, column=0, sticky="nsew")

        total_bar = ctk.CTkFrame(
            container,
            fg_color=COLORS["bg_card"],
            corner_radius=10,
            border_width=1,
            border_color=COLORS["border"],
        )
        total_bar.grid(row=2, column=0, sticky="ew", pady=(10, 0))

        self._totals_lbl = ctk.CTkLabel(
            total_bar,
            text="Consumo Total: 0.00 kWh   |   Costo Total Estimado: $0.00   |   0 aparatos",
            font=FONTS["section_title"],
            text_color=COLORS["green_accent"],
        )
        self._totals_lbl.pack(side="left", padx=16, pady=10)

    def _apply_price(self) -> None:
        ok, err, value = validate_positive_number(
            self.price_entry.get(), "Precio por kWh", allow_zero=False, max_value=1000.0
        )
        if not ok or value is None:
            messagebox.showwarning("Tarifa inválida", err)
            return

        try:
            self.db.set_setting("price_per_kwh", f"{value:.4f}")
        except DatabaseError as exc:
            messagebox.showerror("Error al guardar tarifa", str(exc))
            return

        messagebox.showinfo(
            "Tarifa actualizada",
            f"La nueva tarifa de {self._currency}{value:.2f} / kWh se aplicó a todos los cálculos.",
        )
        self.on_data_changed()

    def _save_to_history(self) -> None:
        period = self.period_entry.get().strip()
        if not period:
            period = datetime.now().strftime("Cálculo %Y-%m-%d %H:%M")

        try:
            self.db.save_calculation_snapshot(period)
        except DatabaseError as exc:
            messagebox.showwarning("No se pudo guardar", str(exc))
            return

        self.period_entry.delete(0, "end")
        messagebox.showinfo(
            "Historial actualizado",
            f"Se guardó el cálculo '{period}' en el historial de consumo.",
        )
        self.on_data_changed()

    def _run_simulation(self) -> tuple[bool, float, float]:
        ok, err, watts = validate_positive_number(self.sim_watts.get(), "Potencia (W)", max_value=100000.0)
        if not ok or watts is None:
            messagebox.showwarning("Dato inválido", err)
            return False, 0.0, 0.0

        ok, err, hours = validate_positive_number(self.sim_hours.get(), "Horas diarias", max_value=24.0)
        if not ok or hours is None:
            messagebox.showwarning("Dato inválido", err)
            return False, 0.0, 0.0

        ok, err, days = validate_positive_number(self.sim_days.get(), "Días del periodo", max_value=366.0)
        if not ok or days is None:
            messagebox.showwarning("Dato inválido", err)
            return False, 0.0, 0.0

        ok, err, price = validate_positive_number(
            self.sim_price.get(), "Tarifa simulación", allow_zero=True, max_value=1000.0
        )
        if not ok or price is None:
            messagebox.showwarning("Dato inválido", err)
            return False, 0.0, 0.0

        kwh = calculate_kwh(watts, hours, days)
        cost = calculate_cost(kwh, price)
        daily_kwh = calculate_kwh(watts, hours, 1.0)

        self._sim_result_lbl.configure(
            text=(
                f"Resultado: {kwh:,.2f} kWh   |   "
                f"Costo: {self._currency}{cost:,.2f}   |   "
                f"Diario: {daily_kwh:,.2f} kWh/día"
            ),
            text_color=COLORS["green_accent"],
        )
        return True, kwh, cost

    def _register_simulated_appliance(self) -> None:
        ok, err, data = validate_appliance_input(
            name=self.sim_name.get(),
            category_name=self.sim_category.get(),
            power_raw=self.sim_watts.get(),
            hours_raw=self.sim_hours.get(),
            days_raw=self.sim_days.get(),
            observations="Agregado desde la calculadora",
        )
        if not ok or data is None:
            messagebox.showwarning("Datos incompletos", err)
            return

        try:
            self.db.add_appliance(
                name=data["name"],
                category_name=data["category_name"],
                power_watts=data["power_watts"],
                daily_hours=data["daily_hours"],
                usage_days=data["usage_days"],
                observations=data["observations"],
            )
        except DatabaseError as exc:
            messagebox.showerror("Error al registrar", str(exc))
            return

        self._run_simulation()
        messagebox.showinfo("Aparato registrado", f"'{data['name']}' se agregó al inventario.")
        self.on_data_changed()

    def refresh_theme(self) -> None:
        self.table.refresh_theme()

    def refresh(self) -> None:
        try:
            settings = self.db.get_all_settings()
            categories = [c["name"] for c in self.db.get_categories()]
            appliances = self.db.get_appliances()
        except DatabaseError as exc:
            messagebox.showerror("Error de base de datos", str(exc))
            return

        self._price = float(settings.get("price_per_kwh", "1.85"))
        self._currency = settings.get("currency_symbol", "$")

        self.price_entry.delete(0, "end")
        self.price_entry.insert(0, f"{self._price:.2f}")

        if not self.sim_price.get().strip():
            self.sim_price.insert(0, f"{self._price:.2f}")

        if categories:
            curr = self.sim_category.get()
            self.sim_category.configure(values=categories)
            self.sim_category.set(curr if curr in categories else categories[0])

        df = build_consumption_dataframe(appliances, self._price)
        summary = summarize_consumption(df)

        rows: list[tuple[Any, ...]] = []
        iids: list[str] = []
        for _, row in df.iterrows():
            rows.append(
                (
                    row["name"],
                    row["category_name"],
                    f"{row['power_watts']:,.1f}",
                    f"{row['daily_hours']:,.2f}",
                    f"{row['usage_days']:,.1f}",
                    f"{row['kwh']:,.2f}",
                    f"{self._currency}{row['cost']:,.2f}",
                    f"{row['percentage']:.1f}%",
                )
            )
            iids.append(str(row["id"]))

        self.table.set_rows(rows, iids)
        self._totals_lbl.configure(
            text=(
                f"Consumo Total: {summary['total_kwh']:,.2f} kWh   |   "
                f"Costo Total Estimado: {self._currency}{summary['total_cost']:,.2f}   |   "
                f"{summary['appliance_count']} aparatos registrados"
            )
        )
