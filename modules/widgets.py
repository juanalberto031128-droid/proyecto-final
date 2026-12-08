"""Widgets reutilizables (tarjetas KPI, tablas ordenables y lienzos Matplotlib)."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Any, Callable

import customtkinter as ctk
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from modules.ui_theme import COLORS, FONTS, is_dark_mode


class KPICard(ctk.CTkFrame):
    """Tarjeta visual para mostrar indicadores clave del panel."""

    def __init__(
        self,
        master: Any,
        title: str,
        value: str = "0",
        subtitle: str = "",
        accent_color: str | tuple[str, str] = COLORS["blue_primary"],
        **kwargs: Any,
    ) -> None:
        super().__init__(
            master,
            fg_color=COLORS["bg_card"],
            corner_radius=12,
            border_width=1,
            border_color=COLORS["border"],
            **kwargs,
        )
        self.grid_columnconfigure(0, weight=1)

        self._accent = ctk.CTkFrame(
            self,
            height=4,
            corner_radius=2,
            fg_color=accent_color,
        )
        self._accent.grid(row=0, column=0, sticky="ew", padx=14, pady=(10, 6))

        self._title_lbl = ctk.CTkLabel(
            self,
            text=title,
            font=FONTS["card_title"],
            text_color=COLORS["text_secondary"],
            anchor="w",
        )
        self._title_lbl.grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 2))

        self._value_lbl = ctk.CTkLabel(
            self,
            text=value,
            font=FONTS["kpi_value"],
            text_color=COLORS["text_primary"],
            anchor="w",
        )
        self._value_lbl.grid(row=2, column=0, sticky="ew", padx=16, pady=(0, 2))

        self._sub_lbl = ctk.CTkLabel(
            self,
            text=subtitle,
            font=FONTS["kpi_sub"],
            text_color=COLORS["text_muted"],
            anchor="w",
        )
        self._sub_lbl.grid(row=3, column=0, sticky="ew", padx=16, pady=(0, 12))

    def update_data(self, value: str, subtitle: str | None = None) -> None:
        """Actualiza el valor y subtítulo de la tarjeta."""
        self._value_lbl.configure(text=value)
        if subtitle is not None:
            self._sub_lbl.configure(text=subtitle)


class DataTable(ctk.CTkFrame):
    """Tabla profesional basada en ttk.Treeview adaptada a CustomTkinter."""

    _style_counter = 0

    def __init__(
        self,
        master: Any,
        columns: list[dict[str, Any]],
        height: int = 10,
        on_select: Callable[[str | None], None] | None = None,
        on_double_click: Callable[[str | None], None] | None = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(
            master,
            fg_color=COLORS["bg_card"],
            corner_radius=12,
            border_width=1,
            border_color=COLORS["border"],
            **kwargs,
        )
        DataTable._style_counter += 1
        self._style_name = f"EnergyTable{DataTable._style_counter}.Treeview"
        self._columns = columns
        self._on_select = on_select
        self._on_double_click = on_double_click
        self._sort_reverse: dict[str, bool] = {}

        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        col_ids = [c["id"] for c in columns]
        self.tree = ttk.Treeview(
            self,
            columns=col_ids,
            show="headings",
            height=height,
            style=self._style_name,
            selectmode="browse",
        )

        for col in columns:
            cid = col["id"]
            self.tree.heading(
                cid,
                text=col["label"],
                command=lambda c=cid: self._sort_by_column(c),
            )
            self.tree.column(
                cid,
                width=col.get("width", 120),
                minwidth=col.get("minwidth", 60),
                anchor=col.get("anchor", "w"),
                stretch=col.get("stretch", True),
            )

        self._v_scroll = ctk.CTkScrollbar(self, orientation="vertical", command=self.tree.yview)
        self._h_scroll = ctk.CTkScrollbar(self, orientation="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=self._v_scroll.set, xscrollcommand=self._h_scroll.set)

        self.tree.grid(row=0, column=0, sticky="nsew", padx=(8, 0), pady=(8, 0))
        self._v_scroll.grid(row=0, column=1, sticky="ns", padx=(2, 6), pady=(8, 0))
        self._h_scroll.grid(row=1, column=0, sticky="ew", padx=(8, 0), pady=(2, 6))

        self.tree.bind("<<TreeviewSelect>>", self._handle_select)
        self.tree.bind("<Double-1>", self._handle_double_click)

        self.refresh_theme()

    def refresh_theme(self) -> None:
        """Sincroniza los colores del Treeview con el modo claro/oscuro actual."""
        dark = is_dark_mode()
        bg = "#151F32" if dark else "#FFFFFF"
        alt_bg = "#1A2639" if dark else "#F8FAFC"
        fg = "#F8FAFC" if dark else "#0F172A"
        header_bg = "#1E293B" if dark else "#E2E8F0"
        header_fg = "#38BDF8" if dark else "#1E3A8A"
        select_bg = "#1D4ED8" if dark else "#2563EB"

        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure(
            self._style_name,
            background=bg,
            foreground=fg,
            fieldbackground=bg,
            rowheight=32,
            borderwidth=0,
            font=("Segoe UI", 10),
        )
        style.map(
            self._style_name,
            background=[("selected", select_bg)],
            foreground=[("selected", "#FFFFFF")],
        )
        style.configure(
            f"{self._style_name}.Heading",
            background=header_bg,
            foreground=header_fg,
            relief="flat",
            borderwidth=0,
            padding=(8, 6),
            font=("Segoe UI", 10, "bold"),
        )
        style.map(
            f"{self._style_name}.Heading",
            background=[("active", "#263549" if dark else "#CBD5E1")],
        )

        self.tree.tag_configure("odd", background=alt_bg)
        self.tree.tag_configure("even", background=bg)

    def set_rows(self, rows: list[tuple[Any, ...]], iids: list[str] | None = None) -> None:
        """Reemplaza el contenido de la tabla."""
        self.tree.delete(*self.tree.get_children())
        for idx, row in enumerate(rows):
            tag = "even" if idx % 2 == 0 else "odd"
            iid = str(iids[idx]) if iids is not None else f"row_{idx}"
            self.tree.insert("", "end", iid=iid, values=row, tags=(tag,))

    def get_selected_iid(self) -> str | None:
        """Devuelve el ID de la fila seleccionada o None."""
        sel = self.tree.selection()
        return str(sel[0]) if sel else None

    def _handle_select(self, _event: Any) -> None:
        if self._on_select:
            self._on_select(self.get_selected_iid())

    def _handle_double_click(self, _event: Any) -> None:
        if self._on_double_click:
            self._on_double_click(self.get_selected_iid())

    def _sort_by_column(self, col_id: str) -> None:
        reverse = self._sort_reverse.get(col_id, False)
        items = [(self.tree.set(k, col_id), k) for k in self.tree.get_children("")]

        def sort_key(pair: tuple[str, str]) -> tuple[int, Any]:
            raw = pair[0].replace("$", "").replace("kWh", "").replace("%", "").replace("W", "").replace(",", "").strip()
            try:
                return (0, float(raw))
            except ValueError:
                return (1, pair[0].lower())

        items.sort(key=sort_key, reverse=reverse)
        for index, (_, k) in enumerate(items):
            self.tree.move(k, "", index)
            self.tree.item(k, tags=("even" if index % 2 == 0 else "odd",))
        self._sort_reverse[col_id] = not reverse


class ChartContainer(ctk.CTkFrame):
    """Contenedor seguro para embeber figuras de Matplotlib en CustomTkinter."""

    def __init__(self, master: Any, empty_message: str = "No hay datos suficientes para graficar.", **kwargs: Any) -> None:
        super().__init__(
            master,
            fg_color=COLORS["bg_card"],
            corner_radius=12,
            border_width=1,
            border_color=COLORS["border"],
            **kwargs,
        )
        self._empty_message = empty_message
        self._canvas: FigureCanvasTkAgg | None = None
        self._fig: plt.Figure | None = None

        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self._empty_label = ctk.CTkLabel(
            self,
            text=self._empty_message,
            font=FONTS["body"],
            text_color=COLORS["text_muted"],
        )

    def clear(self, message: str | None = None) -> None:
        """Limpia la gráfica actual y muestra un mensaje vacío."""
        if self._canvas is not None:
            self._canvas.get_tk_widget().destroy()
            self._canvas = None
        if self._fig is not None:
            plt.close(self._fig)
            self._fig = None
        if message is not None:
            self._empty_label.configure(text=message)
        else:
            self._empty_label.configure(text=self._empty_message)
        self._empty_label.grid(row=0, column=0, sticky="nsew", padx=20, pady=20)

    def set_figure(self, fig: plt.Figure) -> None:
        """Renderiza una nueva figura de Matplotlib cerrando la anterior."""
        self._empty_label.grid_forget()
        if self._canvas is not None:
            self._canvas.get_tk_widget().destroy()
            self._canvas = None
        if self._fig is not None:
            plt.close(self._fig)

        self._fig = fig
        self._canvas = FigureCanvasTkAgg(fig, master=self)
        widget = self._canvas.get_tk_widget()
        widget.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)
        self._canvas.draw()
