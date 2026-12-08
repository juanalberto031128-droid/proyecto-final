"""Módulo de análisis y estadísticas con Pandas y Matplotlib."""

from __future__ import annotations

from tkinter import messagebox
from typing import Any, Callable

import customtkinter as ctk
from matplotlib.figure import Figure

from database.database import DatabaseError, DatabaseManager
from modules.calculations import (
    build_consumption_dataframe,
    compare_periods,
    group_consumption_by_category,
    summarize_consumption,
)
from modules.ui_theme import CHART_PALETTE, COLORS, FONTS, get_chart_colors
from modules.widgets import ChartContainer, DataTable, KPICard


class StatisticsView(ctk.CTkFrame):
    """Análisis detallado: ranking de consumo, gráficas de barras/pastel y comparación de periodos."""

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
        self._period_map: dict[str, dict[str, Any]] = {}

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self._build_header()
        self._build_tabs()

    def _build_header(self) -> None:
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 10))

        ctk.CTkLabel(
            header,
            text="Análisis y Estadísticas",
            font=FONTS["page_title"],
            text_color=COLORS["text_primary"],
        ).pack(anchor="w")

        ctk.CTkLabel(
            header,
            text="Identifica los aparatos de mayor gasto, visualiza gráficas y compara periodos.",
            font=FONTS["page_subtitle"],
            text_color=COLORS["text_secondary"],
        ).pack(anchor="w", pady=(2, 0))

    def _build_tabs(self) -> None:
        self.tabview = ctk.CTkTabview(
            self,
            fg_color=COLORS["bg_card"],
            segmented_button_fg_color=COLORS["bg_sidebar"],
            segmented_button_selected_color=COLORS["blue_primary"],
            segmented_button_selected_hover_color=COLORS["blue_hover"],
            segmented_button_unselected_color=COLORS["bg_sidebar"],
            border_width=1,
            border_color=COLORS["border"],
            corner_radius=12,
        )
        self.tabview.grid(row=1, column=0, sticky="nsew")

        self.tab_current = self.tabview.add("Consumo Actual y Gráficas")
        self.tab_compare = self.tabview.add("Comparar Periodos")

        self._build_current_tab()
        self._build_compare_tab()

    def _build_current_tab(self) -> None:
        self.tab_current.grid_columnconfigure(0, weight=1)
        self.tab_current.grid_rowconfigure(1, weight=5)
        self.tab_current.grid_rowconfigure(2, weight=4)

        # KPIs
        kpi_bar = ctk.CTkFrame(self.tab_current, fg_color="transparent")
        kpi_bar.grid(row=0, column=0, sticky="ew", padx=8, pady=(6, 10))
        for i in range(3):
            kpi_bar.grid_columnconfigure(i, weight=1, uniform="statkpi")

        self.stat_total_kwh = KPICard(kpi_bar, "Consumo Total Estimado", "0.00 kWh", "", COLORS["blue_primary"])
        self.stat_total_kwh.grid(row=0, column=0, sticky="nsew", padx=(0, 6))

        self.stat_top_spend = KPICard(kpi_bar, "Mayor Gasto Individual", "Sin datos", "$0.00", COLORS["amber"])
        self.stat_top_spend.grid(row=0, column=1, sticky="nsew", padx=6)

        self.stat_top_cat = KPICard(kpi_bar, "Categoría Principal", "Sin datos", "0.00 kWh", COLORS["green_primary"])
        self.stat_top_cat.grid(row=0, column=2, sticky="nsew", padx=(6, 0))

        # Gráficas lado a lado (Barras + Circular)
        charts_row = ctk.CTkFrame(self.tab_current, fg_color="transparent")
        charts_row.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 10))
        charts_row.grid_rowconfigure(0, weight=1)
        charts_row.grid_columnconfigure(0, weight=1)
        charts_row.grid_columnconfigure(1, weight=1)

        self.bar_chart = ChartContainer(charts_row, empty_message="Sin aparatos para gráfica de barras.")
        self.bar_chart.grid(row=0, column=0, sticky="nsew", padx=(0, 6))

        self.pie_chart = ChartContainer(charts_row, empty_message="Sin aparatos para gráfica circular.")
        self.pie_chart.grid(row=0, column=1, sticky="nsew", padx=(6, 0))

        # Tabla ordenada de mayor a menor consumo
        self.ranking_table = DataTable(
            self.tab_current,
            height=7,
            columns=[
                {"id": "rank", "label": "#", "width": 45, "anchor": "center", "stretch": False},
                {"id": "name", "label": "Aparato", "width": 175, "anchor": "w"},
                {"id": "category", "label": "Categoría", "width": 125, "anchor": "w"},
                {"id": "watts", "label": "Potencia (W)", "width": 90, "anchor": "e"},
                {"id": "kwh", "label": "Consumo (kWh)", "width": 110, "anchor": "e"},
                {"id": "cost", "label": "Costo", "width": 95, "anchor": "e"},
                {"id": "pct", "label": "% del Total", "width": 85, "anchor": "e"},
                {"id": "impact", "label": "Impacto", "width": 85, "anchor": "center"},
            ],
        )
        self.ranking_table.grid(row=2, column=0, sticky="nsew", padx=8, pady=(0, 6))

    def _build_compare_tab(self) -> None:
        self.tab_compare.grid_columnconfigure(0, weight=1)
        self.tab_compare.grid_rowconfigure(2, weight=1)
        self.tab_compare.grid_rowconfigure(3, weight=1)

        controls = ctk.CTkFrame(
            self.tab_compare,
            fg_color=COLORS["bg_card_alt"],
            corner_radius=10,
            border_width=1,
            border_color=COLORS["border"],
        )
        controls.grid(row=0, column=0, sticky="ew", padx=8, pady=(8, 10))

        ctk.CTkLabel(controls, text="Periodo Base (A):", font=FONTS["body_bold"], text_color=COLORS["text_primary"]).pack(
            side="left", padx=(12, 6), pady=10
        )
        self.period_a_menu = ctk.CTkOptionMenu(
            controls,
            values=["Estado Actual (Inventario)"],
            width=230,
            fg_color=COLORS["bg_input"],
            button_color=COLORS["blue_primary"],
            text_color=COLORS["text_primary"],
            command=lambda _v: self._update_comparison(),
        )
        self.period_a_menu.pack(side="left", padx=(0, 16), pady=10)

        ctk.CTkLabel(controls, text="Comparar con (B):", font=FONTS["body_bold"], text_color=COLORS["text_primary"]).pack(
            side="left", padx=(0, 6), pady=10
        )
        self.period_b_menu = ctk.CTkOptionMenu(
            controls,
            values=["Estado Actual (Inventario)"],
            width=230,
            fg_color=COLORS["bg_input"],
            button_color=COLORS["green_primary"],
            text_color=COLORS["text_primary"],
            command=lambda _v: self._update_comparison(),
        )
        self.period_b_menu.pack(side="left", padx=(0, 12), pady=10)

        ctk.CTkButton(
            controls,
            text="Comparar",
            width=100,
            fg_color=COLORS["blue_primary"],
            hover_color=COLORS["blue_hover"],
            font=FONTS["button"],
            command=self._update_comparison,
        ).pack(side="left", pady=10)

        # KPIs de comparación
        comp_kpis = ctk.CTkFrame(self.tab_compare, fg_color="transparent")
        comp_kpis.grid(row=1, column=0, sticky="ew", padx=8, pady=(0, 10))
        for i in range(3):
            comp_kpis.grid_columnconfigure(i, weight=1, uniform="compkpi")

        self.comp_kwh_card = KPICard(comp_kpis, "Diferencia en Consumo", "0.00 kWh", "Periodo B vs A", COLORS["blue_primary"])
        self.comp_kwh_card.grid(row=0, column=0, sticky="nsew", padx=(0, 6))

        self.comp_cost_card = KPICard(comp_kpis, "Diferencia en Costo", "$0.00", "Variación estimada", COLORS["green_primary"])
        self.comp_cost_card.grid(row=0, column=1, sticky="nsew", padx=6)

        self.comp_pct_card = KPICard(comp_kpis, "Variación Porcentual", "0.0%", "Cambio relativo en kWh", COLORS["amber"])
        self.comp_pct_card.grid(row=0, column=2, sticky="nsew", padx=(6, 0))

        self.compare_chart = ChartContainer(
            self.tab_compare,
            empty_message="Guarda al menos un periodo en el historial para comparar cambios de consumo.",
        )
        self.compare_chart.grid(row=2, column=0, sticky="nsew", padx=8, pady=(0, 8))

        self.compare_table = DataTable(
            self.tab_compare,
            height=6,
            columns=[
                {"id": "appliance", "label": "Aparato", "width": 200, "anchor": "w"},
                {"id": "kwh_a", "label": "Periodo A (kWh)", "width": 120, "anchor": "e"},
                {"id": "kwh_b", "label": "Periodo B (kWh)", "width": 120, "anchor": "e"},
                {"id": "diff", "label": "Diferencia (kWh)", "width": 130, "anchor": "e"},
                {"id": "cost_diff", "label": "Diferencia Costo", "width": 130, "anchor": "e"},
            ],
        )
        self.compare_table.grid(row=3, column=0, sticky="nsew", padx=8, pady=(0, 6))

    def refresh_theme(self) -> None:
        self.ranking_table.refresh_theme()
        self.compare_table.refresh_theme()
        self.refresh()

    def refresh(self) -> None:
        try:
            settings = self.db.get_all_settings()
            appliances = self.db.get_appliances()
            history = self.db.get_history()
        except DatabaseError as exc:
            messagebox.showerror("Error de base de datos", str(exc))
            return

        self._price = float(settings.get("price_per_kwh", "1.85"))
        self._currency = settings.get("currency_symbol", "$")

        df = build_consumption_dataframe(appliances, self._price)
        summary = summarize_consumption(df)
        cat_df = group_consumption_by_category(df)

        self.stat_total_kwh.update_data(
            f"{summary['total_kwh']:,.2f} kWh",
            f"Costo total: {self._currency}{summary['total_cost']:,.2f}",
        )

        if summary["appliance_count"] > 0:
            top_name = summary["top_appliance_name"]
            self.stat_top_spend.update_data(
                top_name if len(top_name) <= 22 else top_name[:20] + "…",
                f"{self._currency}{summary['top_appliance_cost']:,.2f} ({summary['top_appliance_kwh']:,.2f} kWh)",
            )
            top_cat = cat_df.iloc[0]
            self.stat_top_cat.update_data(
                str(top_cat["category_name"]),
                f"{top_cat['kwh']:,.2f} kWh ({top_cat['percentage']:.1f}%)",
            )
        else:
            self.stat_top_spend.update_data("Sin datos", f"{self._currency}0.00")
            self.stat_top_cat.update_data("Sin datos", "0.00 kWh")

        # Llenar tabla ranking
        rows: list[tuple[Any, ...]] = []
        iids: list[str] = []
        for idx, row in df.iterrows():
            pct = float(row["percentage"])
            impact = "Alto" if pct >= 25 else ("Medio" if pct >= 10 else "Bajo")
            rows.append(
                (
                    idx + 1,
                    row["name"],
                    row["category_name"],
                    f"{row['power_watts']:,.1f}",
                    f"{row['kwh']:,.2f}",
                    f"{self._currency}{row['cost']:,.2f}",
                    f"{pct:.1f}%",
                    impact,
                )
            )
            iids.append(str(row["id"]))
        self.ranking_table.set_rows(rows, iids)

        self._render_bar_chart(df)
        self._render_pie_chart(cat_df)

        # Preparar opciones de comparación
        current_records = [
            {
                "appliance_name": r["name"],
                "kwh": float(r["kwh"]),
                "cost": float(r["cost"]),
            }
            for _, r in df.iterrows()
        ]
        self._period_map = {
            "Estado Actual (Inventario)": {
                "period_name": "Estado Actual",
                "total_kwh": summary["total_kwh"],
                "total_cost": summary["total_cost"],
                "records": current_records,
            }
        }
        for h in history:
            label = f"#{h['id']} - {h['period_name']} ({h['created_at'][:10]})"
            _, items = self.db.get_history_detail(h["id"])
            self._period_map[label] = {
                "period_name": h["period_name"],
                "total_kwh": float(h["total_kwh"]),
                "total_cost": float(h["total_cost"]),
                "records": items,
            }

        labels = list(self._period_map.keys())
        sel_a = self.period_a_menu.get()
        sel_b = self.period_b_menu.get()
        self.period_a_menu.configure(values=labels)
        self.period_b_menu.configure(values=labels)

        if sel_a in labels:
            self.period_a_menu.set(sel_a)
        else:
            self.period_a_menu.set(labels[-1] if len(labels) > 1 else labels[0])

        if sel_b in labels:
            self.period_b_menu.set(sel_b)
        else:
            self.period_b_menu.set(labels[0])

        self._update_comparison()

    def _render_bar_chart(self, df: Any) -> None:
        if df.empty:
            self.bar_chart.clear()
            return

        palette = get_chart_colors()
        top_df = df.head(8)
        fig = Figure(figsize=(5.2, 3.4), dpi=100, facecolor=palette["fig_bg"])
        ax = fig.add_subplot(111)
        ax.set_facecolor(palette["ax_bg"])

        names = [n if len(n) <= 13 else n[:11] + "…" for n in top_df["name"].tolist()]
        values = top_df["kwh"].tolist()
        colors = [CHART_PALETTE[i % len(CHART_PALETTE)] for i in range(len(names))]

        bars = ax.bar(names, values, color=colors, width=0.58)
        ax.set_title("Consumo por Aparato (kWh)", color=palette["text"], fontsize=10, fontweight="bold", pad=10)
        ax.tick_params(axis="x", colors=palette["text"], labelsize=8, rotation=22)
        ax.tick_params(axis="y", colors=palette["text"], labelsize=8)
        ax.grid(axis="y", linestyle="--", alpha=0.35, color=palette["grid"])
        ax.set_axisbelow(True)

        for spine in ("top", "right"):
            ax.spines[spine].set_visible(False)
        ax.spines["bottom"].set_color(palette["grid"])
        ax.spines["left"].set_color(palette["grid"])

        max_v = max(values) if values else 1.0
        ax.set_ylim(0, max_v * 1.18 if max_v > 0 else 1.0)
        for bar, val in zip(bars, values):
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height() + max_v * 0.02,
                f"{val:.1f}",
                ha="center",
                va="bottom",
                color=palette["text"],
                fontsize=7.5,
                fontweight="bold",
            )

        fig.tight_layout(pad=1.0)
        self.bar_chart.set_figure(fig)

    def _render_pie_chart(self, cat_df: Any) -> None:
        if cat_df.empty or float(cat_df["kwh"].sum()) <= 0:
            self.pie_chart.clear()
            return

        palette = get_chart_colors()
        fig = Figure(figsize=(5.2, 3.4), dpi=100, facecolor=palette["fig_bg"])
        ax = fig.add_subplot(111)
        ax.set_facecolor(palette["ax_bg"])

        labels = [
            f"{row['category_name']} ({row['percentage']:.1f}%)"
            for _, row in cat_df.iterrows()
        ]
        sizes = cat_df["kwh"].tolist()
        colors = [CHART_PALETTE[i % len(CHART_PALETTE)] for i in range(len(sizes))]

        wedges, _ = ax.pie(
            sizes,
            colors=colors,
            startangle=140,
            wedgeprops={"width": 0.48, "edgecolor": palette["fig_bg"], "linewidth": 2},
        )
        ax.set_title("Distribución por Categoría", color=palette["text"], fontsize=10, fontweight="bold", pad=10)
        ax.legend(
            wedges,
            labels,
            loc="center left",
            bbox_to_anchor=(0.92, 0.5),
            frameon=False,
            fontsize=7.8,
            labelcolor=palette["text"],
        )

        fig.tight_layout(pad=1.0)
        self.pie_chart.set_figure(fig)

    def _update_comparison(self) -> None:
        key_a = self.period_a_menu.get()
        key_b = self.period_b_menu.get()
        period_a = self._period_map.get(key_a)
        period_b = self._period_map.get(key_b)

        if period_a is None or period_b is None:
            self.compare_chart.clear()
            self.compare_table.set_rows([])
            return

        diff = compare_periods(period_a, period_b)
        sign_kwh = "+" if diff["kwh_diff"] >= 0 else ""
        sign_cost = "+" if diff["cost_diff"] >= 0 else ""
        sign_pct = "+" if diff["kwh_pct"] >= 0 else ""

        self.comp_kwh_card.update_data(
            f"{sign_kwh}{diff['kwh_diff']:,.2f} kWh",
            f"A: {period_a['total_kwh']:,.2f}  →  B: {period_b['total_kwh']:,.2f}",
        )
        self.comp_cost_card.update_data(
            f"{sign_cost}{self._currency}{diff['cost_diff']:,.2f}",
            f"A: {self._currency}{period_a['total_cost']:,.2f}  →  B: {self._currency}{period_b['total_cost']:,.2f}",
        )
        self.comp_pct_card.update_data(
            f"{sign_pct}{diff['kwh_pct']:.1f}%",
            "Incremento" if diff["kwh_diff"] > 0 else ("Ahorro" if diff["kwh_diff"] < 0 else "Sin cambio"),
        )

        # Tabla por aparato
        map_a: dict[str, tuple[float, float]] = {}
        for rec in period_a["records"]:
            name = rec["appliance_name"]
            prev_k, prev_c = map_a.get(name, (0.0, 0.0))
            map_a[name] = (prev_k + float(rec["kwh"]), prev_c + float(rec["cost"]))

        map_b: dict[str, tuple[float, float]] = {}
        for rec in period_b["records"]:
            name = rec["appliance_name"]
            prev_k, prev_c = map_b.get(name, (0.0, 0.0))
            map_b[name] = (prev_k + float(rec["kwh"]), prev_c + float(rec["cost"]))

        all_names = sorted(set(map_a.keys()) | set(map_b.keys()))
        comp_rows: list[tuple[Any, ...]] = []
        for name in all_names:
            ka, ca = map_a.get(name, (0.0, 0.0))
            kb, cb = map_b.get(name, (0.0, 0.0))
            dk = kb - ka
            dc = cb - ca
            comp_rows.append(
                (
                    name,
                    f"{ka:,.2f}",
                    f"{kb:,.2f}",
                    f"{'+' if dk >= 0 else ''}{dk:,.2f}",
                    f"{'+' if dc >= 0 else ''}{self._currency}{dc:,.2f}",
                )
            )
        self.compare_table.set_rows(comp_rows)

        # Gráfica comparativa
        palette = get_chart_colors()
        fig = Figure(figsize=(8.0, 2.7), dpi=100, facecolor=palette["fig_bg"])
        ax = fig.add_subplot(111)
        ax.set_facecolor(palette["ax_bg"])

        metrics = ["Consumo Total (kWh)", f"Costo Estimado ({self._currency})"]
        vals_a = [period_a["total_kwh"], period_a["total_cost"]]
        vals_b = [period_b["total_kwh"], period_b["total_cost"]]
        x = [0, 1]
        width = 0.32

        bars_a = ax.bar([i - width / 2 for i in x], vals_a, width, label=f"A: {period_a['period_name']}", color=palette["bar_blue"])
        bars_b = ax.bar([i + width / 2 for i in x], vals_b, width, label=f"B: {period_b['period_name']}", color=palette["bar_green"])

        ax.set_xticks(x)
        ax.set_xticklabels(metrics, color=palette["text"], fontsize=9, fontweight="bold")
        ax.tick_params(axis="y", colors=palette["text"], labelsize=8.5)
        ax.grid(axis="y", linestyle="--", alpha=0.35, color=palette["grid"])
        ax.set_axisbelow(True)
        for spine in ("top", "right"):
            ax.spines[spine].set_visible(False)
        ax.spines["bottom"].set_color(palette["grid"])
        ax.spines["left"].set_color(palette["grid"])
        ax.legend(frameon=False, labelcolor=palette["text"], fontsize=8.5)

        max_val = max(vals_a + vals_b + [1.0])
        ax.set_ylim(0, max_val * 1.22)
        for bar in list(bars_a) + list(bars_b):
            h = bar.get_height()
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                h + max_val * 0.02,
                f"{h:,.2f}",
                ha="center",
                va="bottom",
                color=palette["text"],
                fontsize=8,
            )

        fig.tight_layout(pad=1.0)
        self.compare_chart.set_figure(fig)
