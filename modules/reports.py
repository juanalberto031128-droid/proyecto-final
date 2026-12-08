"""Módulo de generación de reportes PDF (ReportLab) y exportación CSV (Pandas)."""

from __future__ import annotations

import os
import tempfile
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox
from typing import Any, Callable

import customtkinter as ctk
import pandas as pd
from matplotlib.figure import Figure
from reportlab.lib import colors as rl_colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Image as RLImage,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from database.database import DatabaseError, DatabaseManager
from modules.calculations import (
    build_consumption_dataframe,
    group_consumption_by_category,
    summarize_consumption,
)
from modules.icons import get_icon
from modules.ui_theme import CHART_PALETTE, COLORS, FONTS
from modules.widgets import DataTable

REPORTS_DIR = Path(__file__).resolve().parent.parent / "reports"


def _create_report_chart_image(df: pd.DataFrame, output_png: Path) -> None:
    """Genera una imagen PNG limpia con gráficas de barras y circular para el PDF."""
    cat_df = group_consumption_by_category(df)
    fig = Figure(figsize=(8.6, 3.6), dpi=180, facecolor="#FFFFFF")

    ax1 = fig.add_subplot(121)
    ax1.set_facecolor("#FFFFFF")
    top_df = df.head(7).iloc[::-1]
    names = [n if len(n) <= 18 else n[:16] + "…" for n in top_df["name"].tolist()]
    vals = top_df["kwh"].tolist()
    colors1 = [CHART_PALETTE[i % len(CHART_PALETTE)] for i in range(len(names))][::-1]
    bars = ax1.barh(names, vals, color=colors1, height=0.6)
    ax1.set_title("Consumo por Aparato (kWh)", fontsize=10, fontweight="bold", color="#0F172A")
    ax1.tick_params(labelsize=8, colors="#334155")
    ax1.grid(axis="x", linestyle="--", alpha=0.4)
    ax1.set_axisbelow(True)
    for spine in ("top", "right"):
        ax1.spines[spine].set_visible(False)
    max_v = max(vals) if vals else 1.0
    ax1.set_xlim(0, max_v * 1.24 if max_v > 0 else 1.0)
    for bar, v in zip(bars, vals):
        ax1.text(
            bar.get_width() + max_v * 0.02,
            bar.get_y() + bar.get_height() / 2,
            f"{v:.1f}",
            va="center",
            fontsize=7.5,
            color="#0F172A",
        )

    ax2 = fig.add_subplot(122)
    ax2.set_facecolor("#FFFFFF")
    sizes = cat_df["kwh"].tolist()
    labels = [f"{r['category_name']} ({r['percentage']:.1f}%)" for _, r in cat_df.iterrows()]
    colors2 = [CHART_PALETTE[i % len(CHART_PALETTE)] for i in range(len(sizes))]
    wedges, _ = ax2.pie(
        sizes,
        colors=colors2,
        startangle=140,
        wedgeprops={"width": 0.5, "edgecolor": "#FFFFFF", "linewidth": 1.5},
    )
    ax2.set_title("Distribución por Categoría", fontsize=10, fontweight="bold", color="#0F172A")
    ax2.legend(
        wedges,
        labels,
        loc="center left",
        bbox_to_anchor=(0.95, 0.5),
        frameon=False,
        fontsize=7,
    )

    fig.tight_layout(pad=1.2)
    fig.savefig(output_png, dpi=180, bbox_inches="tight")


def generate_pdf_report(
    db: DatabaseManager,
    output_path: str | Path,
    report_name: str = "Reporte de Consumo Eléctrico Doméstico",
    include_charts: bool = True,
) -> Path:
    """Genera un documento PDF completo con ReportLab y gráficas de Matplotlib."""
    appliances = db.get_appliances()
    if not appliances:
        raise ValueError("No hay aparatos registrados para generar el reporte.")

    settings = db.get_all_settings()
    price = float(settings.get("price_per_kwh", "1.85"))
    currency = settings.get("currency_symbol", "$")
    household = settings.get("household_name", "Mi Hogar")
    generated_at = datetime.now().strftime("%d/%m/%Y %H:%M:%S")

    df = build_consumption_dataframe(appliances, price)
    summary = summarize_consumption(df)

    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=18,
        textColor=rl_colors.HexColor("#0F172A"),
        spaceAfter=6,
    )
    subtitle_style = ParagraphStyle(
        "ReportSubtitle",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=10,
        textColor=rl_colors.HexColor("#475569"),
        spaceAfter=14,
    )
    section_style = ParagraphStyle(
        "SectionHeader",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=12,
        textColor=rl_colors.HexColor("#1D4ED8"),
        spaceBefore=10,
        spaceAfter=6,
    )
    cell_style = ParagraphStyle(
        "CellText",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.5,
        textColor=rl_colors.HexColor("#0F172A"),
    )

    story: list[Any] = []
    story.append(Paragraph(report_name.strip() or "Reporte de Consumo Eléctrico", title_style))
    story.append(
        Paragraph(
            f"<b>Hogar / Usuario:</b> {household} &nbsp;&nbsp;|&nbsp;&nbsp; "
            f"<b>Fecha de generación:</b> {generated_at} &nbsp;&nbsp;|&nbsp;&nbsp; "
            f"<b>Tarifa eléctrica:</b> {currency}{price:.2f} / kWh",
            subtitle_style,
        )
    )

    # Resumen ejecutivo
    summary_data = [
        ["Consumo Total Estimado", "Costo Total Estimado", "Aparatos Registrados", "Mayor Consumidor"],
        [
            f"{summary['total_kwh']:,.2f} kWh",
            f"{currency}{summary['total_cost']:,.2f}",
            str(summary["appliance_count"]),
            f"{summary['top_appliance_name']} ({summary['top_appliance_kwh']:,.2f} kWh)",
        ],
    ]
    summary_table = Table(summary_data, colWidths=[1.6 * inch, 1.6 * inch, 1.4 * inch, 2.6 * inch])
    summary_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), rl_colors.HexColor("#1E3A8A")),
                ("TEXTCOLOR", (0, 0), (-1, 0), rl_colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 9),
                ("BACKGROUND", (0, 1), (-1, 1), rl_colors.HexColor("#EFF6FF")),
                ("TEXTCOLOR", (0, 1), (-1, 1), rl_colors.HexColor("#0F172A")),
                ("FONTNAME", (0, 1), (-1, 1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 1), (-1, 1), 9.5),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("BOX", (0, 0), (-1, -1), 0.75, rl_colors.HexColor("#BFDBFE")),
                ("INNERGRID", (0, 0), (-1, -1), 0.5, rl_colors.HexColor("#BFDBFE")),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    story.append(summary_table)
    story.append(Spacer(1, 14))

    # Tabla de aparatos
    story.append(Paragraph("Detalle de Aparatos Eléctricos", section_style))
    table_rows: list[list[Any]] = [
        ["Aparato", "Categoría", "Potencia (W)", "Hrs/día", "Días", "Consumo (kWh)", "Costo Est.", "%"]
    ]
    for _, r in df.iterrows():
        table_rows.append(
            [
                Paragraph(str(r["name"]), cell_style),
                Paragraph(str(r["category_name"]), cell_style),
                f"{r['power_watts']:,.1f}",
                f"{r['daily_hours']:,.2f}",
                f"{r['usage_days']:,.1f}",
                f"{r['kwh']:,.2f}",
                f"{currency}{r['cost']:,.2f}",
                f"{r['percentage']:.1f}%",
            ]
        )
    table_rows.append(
        [
            "TOTAL",
            "",
            "",
            "",
            "",
            f"{summary['total_kwh']:,.2f} kWh",
            f"{currency}{summary['total_cost']:,.2f}",
            "100.0%",
        ]
    )

    detail_table = Table(
        table_rows,
        colWidths=[1.65 * inch, 1.1 * inch, 0.75 * inch, 0.6 * inch, 0.5 * inch, 0.95 * inch, 0.85 * inch, 0.55 * inch],
        repeatRows=1,
    )
    detail_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), rl_colors.HexColor("#0F172A")),
                ("TEXTCOLOR", (0, 0), (-1, 0), rl_colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 8.5),
                ("ROWBACKGROUNDS", (0, 1), (-1, -2), [rl_colors.white, rl_colors.HexColor("#F8FAFC")]),
                ("BACKGROUND", (0, -1), (-1, -1), rl_colors.HexColor("#DCFCE7")),
                ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
                ("TEXTCOLOR", (0, -1), (-1, -1), rl_colors.HexColor("#065F46")),
                ("FONTSIZE", (0, 1), (-1, -1), 8.5),
                ("ALIGN", (2, 0), (-1, -1), "RIGHT"),
                ("ALIGN", (0, 0), (1, -1), "LEFT"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("GRID", (0, 0), (-1, -1), 0.4, rl_colors.HexColor("#CBD5E1")),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(detail_table)

    temp_chart: Path | None = None
    try:
        if include_charts:
            story.append(Spacer(1, 14))
            story.append(Paragraph("Gráficas Estadísticas de Consumo", section_style))
            with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
                temp_chart = Path(tmp.name)
            _create_report_chart_image(df, temp_chart)
            story.append(RLImage(str(temp_chart), width=7.0 * inch, height=2.93 * inch))

        doc = SimpleDocTemplate(
            str(out),
            pagesize=letter,
            leftMargin=0.6 * inch,
            rightMargin=0.6 * inch,
            topMargin=0.55 * inch,
            bottomMargin=0.55 * inch,
            title=report_name,
        )
        doc.build(story)
    finally:
        if temp_chart is not None and temp_chart.exists():
            try:
                temp_chart.unlink()
            except OSError:
                pass

    return out


def export_appliances_csv(db: DatabaseManager, output_path: str | Path) -> Path:
    """Exporta los aparatos y su cálculo de consumo a CSV usando Pandas."""
    appliances = db.get_appliances()
    if not appliances:
        raise ValueError("No hay aparatos registrados para exportar a CSV.")

    settings = db.get_all_settings()
    price = float(settings.get("price_per_kwh", "1.85"))
    df = build_consumption_dataframe(appliances, price)

    export_df = df.rename(
        columns={
            "id": "ID",
            "name": "Aparato",
            "category_name": "Categoria",
            "power_watts": "Potencia_Watts",
            "daily_hours": "Horas_Diarias",
            "usage_days": "Dias_Uso",
            "kwh": "Consumo_kWh",
            "cost": "Costo_Estimado",
            "percentage": "Porcentaje_Consumo",
            "observations": "Observaciones",
        }
    )
    export_df["Consumo_kWh"] = export_df["Consumo_kWh"].round(4)
    export_df["Costo_Estimado"] = export_df["Costo_Estimado"].round(2)
    export_df["Porcentaje_Consumo"] = export_df["Porcentaje_Consumo"].round(2)

    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    export_df.to_csv(out, index=False, encoding="utf-8-sig")
    return out


def export_history_csv(db: DatabaseManager, output_path: str | Path) -> Path:
    """Exporta el historial de cálculos a CSV usando Pandas."""
    history = db.get_history()
    if not history:
        raise ValueError("No hay registros en el historial para exportar.")

    df = pd.DataFrame(history).rename(
        columns={
            "id": "ID",
            "period_name": "Periodo",
            "household_name": "Hogar",
            "price_per_kwh": "Tarifa_kWh",
            "total_kwh": "Consumo_Total_kWh",
            "total_cost": "Costo_Total",
            "appliance_count": "Cantidad_Aparatos",
            "notes": "Notas",
            "created_at": "Fecha_Registro",
        }
    )
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False, encoding="utf-8-sig")
    return out


class ReportsView(ctk.CTkFrame):
    """Interfaz para generar reportes PDF, exportar CSV y administrar reportes generados."""

    def __init__(
        self,
        master: Any,
        db: DatabaseManager,
        on_data_changed: Callable[[], None],
    ) -> None:
        super().__init__(master, fg_color="transparent")
        self.db = db
        self.on_data_changed = on_data_changed
        REPORTS_DIR.mkdir(parents=True, exist_ok=True)

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        self._build_header()
        self._build_generator_card()
        self._build_files_table()

    def _build_header(self) -> None:
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 12))

        ctk.CTkLabel(
            header,
            text="Generación de Reportes y Exportación",
            font=FONTS["page_title"],
            text_color=COLORS["text_primary"],
        ).pack(anchor="w")

        ctk.CTkLabel(
            header,
            text="Crea documentos PDF con gráficas estadísticas o exporta tus datos a CSV.",
            font=FONTS["page_subtitle"],
            text_color=COLORS["text_secondary"],
        ).pack(anchor="w", pady=(2, 0))

    def _build_generator_card(self) -> None:
        card = ctk.CTkFrame(
            self,
            fg_color=COLORS["bg_card"],
            corner_radius=12,
            border_width=1,
            border_color=COLORS["border"],
        )
        card.grid(row=1, column=0, sticky="ew", pady=(0, 14))
        card.grid_columnconfigure(0, weight=2)
        card.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            card,
            text="Configuración del Reporte",
            font=FONTS["section_title"],
            text_color=COLORS["blue_accent"],
        ).grid(row=0, column=0, columnspan=2, sticky="w", padx=16, pady=(14, 8))

        ctk.CTkLabel(
            card,
            text="Nombre del reporte:",
            font=FONTS["body_bold"],
            text_color=COLORS["text_primary"],
        ).grid(row=1, column=0, sticky="w", padx=16)

        self.report_title_entry = ctk.CTkEntry(
            card,
            height=36,
            fg_color=COLORS["bg_input"],
            border_color=COLORS["border"],
        )
        self.report_title_entry.insert(0, "Reporte de Consumo Eléctrico Doméstico")
        self.report_title_entry.grid(row=2, column=0, sticky="ew", padx=16, pady=(4, 10))

        self.include_charts_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(
            card,
            text="Incluir gráficas estadísticas en el PDF",
            variable=self.include_charts_var,
            font=FONTS["body"],
            text_color=COLORS["text_primary"],
            fg_color=COLORS["blue_primary"],
        ).grid(row=2, column=1, sticky="w", padx=16, pady=(4, 10))

        btn_row = ctk.CTkFrame(card, fg_color="transparent")
        btn_row.grid(row=3, column=0, columnspan=2, sticky="ew", padx=16, pady=(4, 16))

        ctk.CTkButton(
            btn_row,
            text="Generar Reporte PDF",
            image=get_icon("reports", (18, 18)),
            compound="left",
            height=40,
            fg_color=COLORS["blue_primary"],
            hover_color=COLORS["blue_hover"],
            font=FONTS["button"],
            command=self._handle_generate_pdf,
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            btn_row,
            text="Exportar Aparatos a CSV",
            image=get_icon("export", (18, 18)),
            compound="left",
            height=40,
            fg_color=COLORS["green_primary"],
            hover_color=COLORS["green_hover"],
            font=FONTS["button"],
            command=self._handle_export_csv,
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            btn_row,
            text="Exportar Historial a CSV",
            image=get_icon("export", (18, 18)),
            compound="left",
            height=40,
            fg_color=COLORS["bg_card_alt"],
            hover_color=COLORS["nav_hover"],
            text_color=COLORS["text_primary"],
            border_width=1,
            border_color=COLORS["border"],
            font=FONTS["button"],
            command=self._handle_export_history_csv,
        ).pack(side="left")

    def _build_files_table(self) -> None:
        bottom = ctk.CTkFrame(self, fg_color="transparent")
        bottom.grid(row=2, column=0, sticky="nsew")
        bottom.grid_rowconfigure(1, weight=1)
        bottom.grid_columnconfigure(0, weight=1)

        top_bar = ctk.CTkFrame(bottom, fg_color="transparent")
        top_bar.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        top_bar.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            top_bar,
            text=f"Reportes Guardados ({REPORTS_DIR.name}/)",
            font=FONTS["section_title"],
            text_color=COLORS["text_primary"],
        ).grid(row=0, column=0, sticky="w")

        ctk.CTkButton(
            top_bar,
            text="Abrir Archivo Seleccionado",
            height=32,
            fg_color=COLORS["blue_primary"],
            hover_color=COLORS["blue_hover"],
            font=FONTS["button"],
            command=self._open_selected_file,
        ).grid(row=0, column=1, padx=(0, 8))

        ctk.CTkButton(
            top_bar,
            text="Abrir Carpeta",
            height=32,
            fg_color=COLORS["bg_card"],
            hover_color=COLORS["nav_hover"],
            text_color=COLORS["text_primary"],
            border_width=1,
            border_color=COLORS["border"],
            font=FONTS["button"],
            command=self._open_reports_folder,
        ).grid(row=0, column=2)

        self.files_table = DataTable(
            bottom,
            columns=[
                {"id": "filename", "label": "Archivo", "width": 320, "anchor": "w"},
                {"id": "type", "label": "Formato", "width": 90, "anchor": "center"},
                {"id": "size", "label": "Tamaño", "width": 100, "anchor": "e"},
                {"id": "modified", "label": "Fecha de Creación", "width": 160, "anchor": "center"},
            ],
            on_double_click=lambda _iid: self._open_selected_file(),
        )
        self.files_table.grid(row=1, column=0, sticky="nsew")

    def _handle_generate_pdf(self) -> None:
        title = self.report_title_entry.get().strip() or "Reporte de Consumo Eléctrico Doméstico"
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        default_name = f"reporte_consumo_{stamp}.pdf"

        file_path = filedialog.asksaveasfilename(
            initialdir=str(REPORTS_DIR),
            initialfile=default_name,
            defaultextension=".pdf",
            filetypes=[("Documentos PDF", "*.pdf")],
            title="Guardar Reporte PDF",
        )
        if not file_path:
            return

        try:
            out = generate_pdf_report(
                self.db,
                output_path=file_path,
                report_name=title,
                include_charts=self.include_charts_var.get(),
            )
        except (ValueError, DatabaseError, OSError) as exc:
            messagebox.showwarning("No se pudo generar el PDF", str(exc))
            return

        self.refresh()
        if messagebox.askyesno(
            "PDF generado",
            f"El reporte se guardó en:\n{out}\n\n¿Deseas abrirlo ahora?",
        ):
            self._launch_path(out)

    def _handle_export_csv(self) -> None:
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        file_path = filedialog.asksaveasfilename(
            initialdir=str(REPORTS_DIR),
            initialfile=f"consumo_aparatos_{stamp}.csv",
            defaultextension=".csv",
            filetypes=[("Archivo CSV", "*.csv")],
            title="Exportar Aparatos a CSV",
        )
        if not file_path:
            return

        try:
            out = export_appliances_csv(self.db, file_path)
        except (ValueError, DatabaseError, OSError) as exc:
            messagebox.showwarning("No se pudo exportar", str(exc))
            return

        self.refresh()
        messagebox.showinfo("CSV exportado", f"Datos exportados correctamente a:\n{out}")

    def _handle_export_history_csv(self) -> None:
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        file_path = filedialog.asksaveasfilename(
            initialdir=str(REPORTS_DIR),
            initialfile=f"historial_consumo_{stamp}.csv",
            defaultextension=".csv",
            filetypes=[("Archivo CSV", "*.csv")],
            title="Exportar Historial a CSV",
        )
        if not file_path:
            return

        try:
            out = export_history_csv(self.db, file_path)
        except (ValueError, DatabaseError, OSError) as exc:
            messagebox.showwarning("No se pudo exportar", str(exc))
            return

        self.refresh()
        messagebox.showinfo("CSV exportado", f"Historial exportado correctamente a:\n{out}")

    def _open_selected_file(self) -> None:
        selected = self.files_table.get_selected_iid()
        if selected is None:
            messagebox.showinfo("Selecciona un archivo", "Selecciona un archivo de la tabla para abrirlo.")
            return
        self._launch_path(Path(selected))

    def _open_reports_folder(self) -> None:
        REPORTS_DIR.mkdir(parents=True, exist_ok=True)
        self._launch_path(REPORTS_DIR)

    @staticmethod
    def _launch_path(path: Path) -> None:
        try:
            if hasattr(os, "startfile"):
                os.startfile(str(path))  # type: ignore[attr-defined]
        except OSError as exc:
            messagebox.showerror("Error al abrir", f"No se pudo abrir '{path}': {exc}")

    def refresh_theme(self) -> None:
        self.files_table.refresh_theme()

    def refresh(self) -> None:
        REPORTS_DIR.mkdir(parents=True, exist_ok=True)
        files = sorted(
            [p for p in REPORTS_DIR.iterdir() if p.is_file() and p.suffix.lower() in (".pdf", ".csv")],
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        rows: list[tuple[Any, ...]] = []
        iids: list[str] = []
        for f in files:
            stat = f.stat()
            size_kb = stat.st_size / 1024.0
            mod = datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S")
            rows.append((f.name, f.suffix.upper().lstrip("."), f"{size_kb:,.1f} KB", mod))
            iids.append(str(f))
        self.files_table.set_rows(rows, iids)
