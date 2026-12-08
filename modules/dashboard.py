"""Módulo del Panel Principal (Dashboard) para Calculadora de Energía."""

from __future__ import annotations

from datetime import datetime
from tkinter import messagebox
from typing import Any, Callable

import customtkinter as ctk
from matplotlib.figure import Figure

from database.database import DatabaseError, DatabaseManager
from modules.calculations import build_consumption_dataframe, summarize_consumption
from modules.icons import get_icon
from modules.ui_theme import CHART_PALETTE, COLORS, FONTS, get_chart_colors
from modules.widgets import ChartContainer, DataTable, KPICard


class DashboardView(ctk.CTkFrame):
    """Vista principal con indicadores clave, gráfica resumen y tabla de aparatos."""

    def __init__(
        self,
        master: Any,
        db: DatabaseManager,
        on_data_changed: Callable[[], None],
        on_navigate: Callable[[str], None],
    ) -> None:
        super().__init__(master, fg_color="transparent")
        self.db = db
        self.on_data_changed = on_data_changed
        self.on_navigate = on_navigate

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        self._build_header()
        self._build_kpis()
        self._build_content()

    def _build_header(self) -> None:
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 14))
        header.grid_columnconfigure(0, weight=1)

        left = ctk.CTkFrame(header, fg_color="transparent")
        left.grid(row=0, column=0, sticky="w")

        ctk.CTkLabel(
            left,
            text="Panel Principal",
            font=FONTS["page_title"],
            text_color=COLORS["text_primary"],
        ).pack(anchor="w")

        self._subtitle_lbl = ctk.CTkLabel(
            left,
            text="Resumen energético del hogar",
            font=FONTS["page_subtitle"],
            text_color=COLORS["text_secondary"],
        )
        self._subtitle_lbl.pack(anchor="w", pady=(2, 0))

        actions = ctk.CTkFrame(header, fg_color="transparent")
        actions.grid(row=0, column=1, sticky="e")

        ctk.CTkButton(
            actions,
            text="Nuevo Aparato",
            image=get_icon("add", (18, 18)),
            compound="left",
            fg_color=COLORS["blue_primary"],
            hover_color=COLORS["blue_hover"],
            font=FONTS["button"],
            height=36,
            command=lambda: self.on_navigate("appliances"),
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            actions,
            text="Guardar en Historial",
            image=get_icon("save", (18, 18)),
            compound="left",
            fg_color=COLORS["green_primary"],
            hover_color=COLORS["green_hover"],
            font=FONTS["button"],
            height=36,
            command=self._quick_save_history,
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            actions,
            text="Actualizar",
            image=get_icon("refresh", (18, 18)),
            compound="left",
            fg_color=COLORS["bg_card"],
            hover_color=COLORS["nav_hover"],
            text_color=COLORS["text_primary"],
            border_width=1,
            border_color=COLORS["border"],
            font=FONTS["button"],
            height=36,
            command=self.refresh,
        ).pack(side="left")

    def _build_kpis(self) -> None:
        kpi_row = ctk.CTkFrame(self, fg_color="transparent")
        kpi_row.grid(row=1, column=0, sticky="ew", pady=(0, 14))
        for col in range(4):
            kpi_row.grid_columnconfigure(col, weight=1, uniform="kpi")

        self.kpi_kwh = KPICard(
            kpi_row,
            title="Consumo Total Estimado",
            value="0.00 kWh",
            subtitle="Periodo actual registrado",
            accent_color=COLORS["blue_primary"],
        )
        self.kpi_kwh.grid(row=0, column=0, sticky="nsew", padx=(0, 8))

        self.kpi_cost = KPICard(
            kpi_row,
            title="Costo Total Estimado",
            value="$0.00",
            subtitle="Tarifa configurada",
            accent_color=COLORS["green_primary"],
        )
        self.kpi_cost.grid(row=0, column=1, sticky="nsew", padx=8)

        self.kpi_count = KPICard(
            kpi_row,
            title="Aparatos Registrados",
            value="0",
            subtitle="Equipos en el hogar",
            accent_color=COLORS["blue_accent"],
        )
        self.kpi_count.grid(row=0, column=2, sticky="nsew", padx=8)

        self.kpi_top = KPICard(
            kpi_row,
            title="Mayor Consumo",
            value="Sin registros",
            subtitle="0.00 kWh",
            accent_color=COLORS["amber"],
        )
        self.kpi_top.grid(row=0, column=3, sticky="nsew", padx=(8, 0))

    def _build_content(self) -> None:
        content = ctk.CTkFrame(self, fg_color="transparent")
        content.grid(row=2, column=0, sticky="nsew")
        content.grid_rowconfigure(1, weight=1)
        content.grid_columnconfigure(0, weight=6)
        content.grid_columnconfigure(1, weight=5)

        ctk.CTkLabel(
            content,
            text="Consumo por Aparato (kWh)",
            font=FONTS["section_title"],
            text_color=COLORS["text_primary"],
        ).grid(row=0, column=0, sticky="w", pady=(0, 8))

        ctk.CTkLabel(
            content,
            text="Resumen de Registros",
            font=FONTS["section_title"],
            text_color=COLORS["text_primary"],
        ).grid(row=0, column=1, sticky="w", padx=(14, 0), pady=(0, 8))

        self.chart_box = ChartContainer(
            content,
            empty_message="Aún no hay aparatos registrados.\nAgrega tu primer aparato para ver la gráfica de consumo.",
        )
        self.chart_box.grid(row=1, column=0, sticky="nsew", padx=(0, 7))

        self.table = DataTable(
            content,
            columns=[
                {"id": "name", "label": "Aparato", "width": 160, "anchor": "w"},
                {"id": "category", "label": "Categoría", "width": 110, "anchor": "w"},
                {"id": "kwh", "label": "kWh", "width": 80, "anchor": "e"},
                {"id": "cost", "label": "Costo", "width": 85, "anchor": "e"},
                {"id": "pct", "label": "%", "width": 60, "anchor": "e"},
            ],
            on_double_click=lambda _iid: self.on_navigate("appliances"),
        )
        self.table.grid(row=1, column=1, sticky="nsew", padx=(7, 0))

    def _quick_save_history(self) -> None:
        dialog = ctk.CTkInputDialog(
            text="Ingresa un nombre para identificar este periodo (ej. Diciembre 2026):",
            title="Guardar en Historial",
        )
        period_name = dialog.get_input()
        if period_name is None:
            return
        period_name = period_name.strip() or datetime.now().strftime("Periodo %Y-%m-%d %H:%M")
        try:
            self.db.save_calculation_snapshot(period_name)
            messagebox.showinfo(
                "Historial guardado",
                f"El cálculo '{period_name}' se guardó correctamente en el historial.",
            )
            self.on_data_changed()
        except DatabaseError as exc:
            messagebox.showwarning("No se pudo guardar", str(exc))

    def refresh_theme(self) -> None:
        self.table.refresh_theme()
        self.refresh()

    def refresh(self) -> None:
        """Recarga datos reales desde SQLite y actualiza KPIs, gráfica y tabla."""
        try:
            settings = self.db.get_all_settings()
            appliances = self.db.get_appliances()
        except DatabaseError as exc:
            messagebox.showerror("Error de base de datos", str(exc))
            return

        price = float(settings.get("price_per_kwh", "1.85"))
        currency = settings.get("currency_symbol", "$")
        household = settings.get("household_name", "Mi Hogar")

        self._subtitle_lbl.configure(
            text=f"Hogar: {household}   |   Tarifa eléctrica: {currency}{price:.2f} / kWh"
        )

        df = build_consumption_dataframe(appliances, price)
        summary = summarize_consumption(df)

        self.kpi_kwh.update_data(
            f"{summary['total_kwh']:,.2f} kWh",
            f"Promedio: {summary['avg_kwh']:,.2f} kWh por aparato",
        )
        self.kpi_cost.update_data(
            f"{currency}{summary['total_cost']:,.2f}",
            f"Tarifa: {currency}{price:.2f} / kWh",
        )
        self.kpi_count.update_data(
            str(summary["appliance_count"]),
            "Equipos registrados en SQLite",
        )

        top_name = summary["top_appliance_name"]
        if len(top_name) > 20:
            top_name_disp = top_name[:18] + "…"
        else:
            top_name_disp = top_name

        if summary["appliance_count"] > 0:
            top_pct = (
                (summary["top_appliance_kwh"] / summary["total_kwh"] * 100.0)
                if summary["total_kwh"] > 0
                else 0.0
            )
            self.kpi_top.update_data(
                top_name_disp,
                f"{summary['top_appliance_kwh']:,.2f} kWh ({top_pct:.1f}%)",
            )
        else:
            self.kpi_top.update_data("Sin registros", "Agrega un aparato")

        rows: list[tuple[Any, ...]] = []
        iids: list[str] = []
        for _, row in df.iterrows():
            rows.append(
                (
                    row["name"],
                    row["category_name"],
                    f"{row['kwh']:,.2f}",
                    f"{currency}{row['cost']:,.2f}",
                    f"{row['percentage']:.1f}%",
                )
            )
            iids.append(str(row["id"]))
        self.table.set_rows(rows, iids)

        self._render_chart(df)

    def _render_chart(self, df: Any) -> None:
        if df.empty:
            self.chart_box.clear()
            return

        palette = get_chart_colors()
        top_df = df.head(10).iloc[::-1]  # Top 10 ordenados de abajo hacia arriba

        fig = Figure(figsize=(6.2, 4.2), dpi=100, facecolor=palette["fig_bg"])
        ax = fig.add_subplot(111)
        ax.set_facecolor(palette["ax_bg"])

        names = [
            n if len(n) <= 22 else n[:20] + "…"
            for n in top_df["name"].tolist()
        ]
        values = top_df["kwh"].tolist()
        bar_colors = [
            CHART_PALETTE[i % len(CHART_PALETTE)] for i in range(len(names))
        ][::-1]

        bars = ax.barh(names, values, color=bar_colors, height=0.62, edgecolor="none")
        ax.set_xlabel("Consumo (kWh)", color=palette["text"], fontsize=9, fontweight="bold")
        ax.tick_params(colors=palette["text"], labelsize=8.5)
        ax.grid(axis="x", linestyle="--", alpha=0.35, color=palette["grid"])
        ax.set_axisbelow(True)

        for spine in ("top", "right"):
            ax.spines[spine].set_visible(False)
        ax.spines["bottom"].set_color(palette["grid"])
        ax.spines["left"].set_color(palette["grid"])

        max_val = max(values) if values else 1.0
        ax.set_xlim(0, max_val * 1.22 if max_val > 0 else 1.0)

        for bar, val in zip(bars, values):
            ax.text(
                bar.get_width() + max_val * 0.02,
                bar.get_y() + bar.get_height() / 2,
                f"{val:.2f} kWh",
                va="center",
                ha="left",
                color=palette["text"],
                fontsize=8,
                fontweight="bold",
            )

        fig.tight_layout(pad=1.2)
        self.chart_box.set_figure(fig)
