"""Catálogo de potencias eléctricas típicas: utilidades, panel informativo y ventana de consulta."""

from __future__ import annotations

from typing import Any, Callable

import customtkinter as ctk

from database.database import DatabaseError, DatabaseManager
from modules.icons import get_icon
from modules.ui_theme import COLORS, FONTS
from modules.widgets import DataTable

CATALOG_DISCLAIMER = (
    "Referencia orientativa: la potencia real depende del modelo y las condiciones "
    "de funcionamiento. Consulta la etiqueta del fabricante para mayor precisión."
)

CATEGORY_ICON_MAP: dict[str, str] = {
    "refrigeración y cocina": "cat_refrigeration",
    "refrigeración": "cat_refrigeration",
    "cocina": "cat_refrigeration",
    "climatización y ventilación": "cat_climate",
    "climatización": "cat_climate",
    "entretenimiento y electrónica": "cat_entertainment",
    "entretenimiento": "cat_entertainment",
    "cómputo y oficina": "cat_entertainment",
    "lavado y limpieza": "cat_cleaning",
    "iluminación": "cat_lighting",
    "otros": "cat_other",
}


def get_category_icon_name(categoria: str) -> str:
    """Devuelve el nombre del icono correspondiente a una categoría del catálogo."""
    key = categoria.strip().lower()
    if key in CATEGORY_ICON_MAP:
        return CATEGORY_ICON_MAP[key]
    if "refrig" in key or "cocin" in key:
        return "cat_refrigeration"
    if "clima" in key or "ventil" in key:
        return "cat_climate"
    if "entreten" in key or "electr" in key or "cómp" in key:
        return "cat_entertainment"
    if "lavad" in key or "limp" in key:
        return "cat_cleaning"
    if "ilumin" in key or "foco" in key or "luz" in key:
        return "cat_lighting"
    return "cat_other"


def format_watts_number(value: float) -> str:
    """Formatea un valor numérico de watts sin decimales innecesarios."""
    rounded = round(float(value), 2)
    if rounded.is_integer():
        return str(int(rounded))
    return f"{rounded:g}"


def map_catalog_to_app_category(
    catalog_category: str,
    appliance_name: str,
    available_categories: list[str],
) -> str:
    """Sugiere la categoría del inventario que mejor corresponde al aparato del catálogo."""
    if not available_categories:
        return "Otros"

    if catalog_category in available_categories:
        return catalog_category

    lower_name = appliance_name.strip().lower()
    lower_cat = catalog_category.strip().lower()

    if "refrigeración y cocina" in lower_cat:
        preferred = (
            "Refrigeración"
            if any(w in lower_name for w in ("refrigerador", "congelador"))
            else "Cocina"
        )
    elif "climatización" in lower_cat:
        preferred = "Climatización"
    elif "entretenimiento y electrónica" in lower_cat:
        preferred = (
            "Cómputo y oficina"
            if any(w in lower_name for w in ("computadora", "laptop", "monitor", "router"))
            else "Entretenimiento"
        )
    elif "lavado" in lower_cat:
        preferred = "Lavado y limpieza"
    elif "iluminación" in lower_cat:
        preferred = "Iluminación"
    else:
        preferred = "Otros"

    if preferred in available_categories:
        return preferred
    for cat in available_categories:
        if cat.lower() == preferred.lower():
            return cat
    return available_categories[0]


class CatalogDetailPanel(ctk.CTkFrame):
    """Panel reutilizable que muestra los rangos orientativos y el botón 'Usar este valor'."""

    def __init__(
        self,
        master: Any,
        on_use_value: Callable[[dict[str, Any]], None],
        compact: bool = True,
        **kwargs: Any,
    ) -> None:
        super().__init__(
            master,
            fg_color=COLORS["bg_card_alt"],
            corner_radius=10,
            border_width=1,
            border_color=COLORS["border"],
            **kwargs,
        )
        self._on_use_value = on_use_value
        self._compact = compact
        self._current_item: dict[str, Any] | None = None

        self.grid_columnconfigure(0, weight=1)
        pad_x = 12 if compact else 16
        pad_y_top = 10 if compact else 12

        # Encabezado: icono + nombre del aparato + badge "Valor aproximado"
        top_row = ctk.CTkFrame(self, fg_color="transparent")
        top_row.grid(row=0, column=0, sticky="ew", padx=pad_x, pady=(pad_y_top, 4))
        top_row.grid_columnconfigure(1, weight=1)

        self._icon_lbl = ctk.CTkLabel(
            top_row,
            text="",
            image=get_icon("cat_other", (20, 20)),
        )
        self._icon_lbl.grid(row=0, column=0, padx=(0, 8), sticky="w")

        self._name_lbl = ctk.CTkLabel(
            top_row,
            text="Aparato: Selecciona un dispositivo",
            font=FONTS["body_bold"],
            text_color=COLORS["text_primary"],
            anchor="w",
            wraplength=190 if compact else 360,
            justify="left",
        )
        self._name_lbl.grid(row=0, column=1, sticky="ew")

        badge = ctk.CTkLabel(
            top_row,
            text="Valor aproximado",
            font=("Segoe UI", 10, "bold"),
            text_color=COLORS["amber"],
            fg_color=COLORS["bg_card"],
            corner_radius=6,
            padx=8,
            pady=2,
        )
        badge.grid(row=0, column=2, padx=(6, 0), sticky="e")

        self._category_lbl = ctk.CTkLabel(
            self,
            text="Categoría: —",
            font=FONTS["small"],
            text_color=COLORS["blue_accent"],
            anchor="w",
        )
        self._category_lbl.grid(row=1, column=0, sticky="ew", padx=pad_x, pady=(0, 6))

        # Métricas: mínima, máxima, sugerida
        metrics = ctk.CTkFrame(
            self,
            fg_color=COLORS["bg_card"],
            corner_radius=8,
            border_width=1,
            border_color=COLORS["border"],
        )
        metrics.grid(row=2, column=0, sticky="ew", padx=pad_x, pady=(0, 6))
        for col in range(3):
            metrics.grid_columnconfigure(col, weight=1)

        self._min_val_lbl = self._add_metric_box(metrics, 0, "Potencia mínima", "—")
        self._max_val_lbl = self._add_metric_box(metrics, 1, "Potencia máxima", "—")
        self._sug_val_lbl = self._add_metric_box(
            metrics, 2, "Potencia sugerida", "—", highlight=True
        )

        # Nota orientativa del fabricante
        self._note_lbl = ctk.CTkLabel(
            self,
            text=CATALOG_DISCLAIMER,
            font=("Segoe UI", 10 if compact else 11),
            text_color=COLORS["text_secondary"],
            justify="left",
            wraplength=310 if compact else 640,
            anchor="w",
        )
        self._note_lbl.grid(row=3, column=0, sticky="ew", padx=pad_x, pady=(2, 8))

        self._use_btn = ctk.CTkButton(
            self,
            text="Usar este valor",
            height=34,
            fg_color=COLORS["blue_primary"],
            hover_color=COLORS["blue_hover"],
            font=FONTS["button"],
            command=self._handle_use,
        )
        self._use_btn.grid(row=4, column=0, sticky="ew", padx=pad_x, pady=(0, pad_y_top))
        self._use_btn.configure(state="disabled")

    def _add_metric_box(
        self,
        parent: ctk.CTkFrame,
        col: int,
        title: str,
        initial: str,
        highlight: bool = False,
    ) -> ctk.CTkLabel:
        box = ctk.CTkFrame(parent, fg_color="transparent")
        box.grid(row=0, column=col, sticky="ew", padx=6, pady=6)
        ctk.CTkLabel(
            box,
            text=title,
            font=("Segoe UI", 10),
            text_color=COLORS["text_muted"],
        ).pack(anchor="center")
        val_lbl = ctk.CTkLabel(
            box,
            text=initial,
            font=FONTS["body_bold"],
            text_color=COLORS["green_accent"] if highlight else COLORS["text_primary"],
        )
        val_lbl.pack(anchor="center")
        return val_lbl

    def set_appliance(self, item: dict[str, Any] | None) -> None:
        """Actualiza la información mostrada para el aparato del catálogo."""
        self._current_item = item
        if item is None:
            self._icon_lbl.configure(image=get_icon("cat_other", (20, 20)))
            self._name_lbl.configure(text="Aparato: Selecciona un dispositivo")
            self._category_lbl.configure(text="Categoría: —")
            self._min_val_lbl.configure(text="—")
            self._max_val_lbl.configure(text="—")
            self._sug_val_lbl.configure(text="—")
            self._use_btn.configure(state="disabled")
            return

        icon_name = get_category_icon_name(item["categoria"])
        self._icon_lbl.configure(image=get_icon(icon_name, (20, 20)))
        self._name_lbl.configure(text=f"Aparato: {item['nombre']}")
        self._category_lbl.configure(text=f"Categoría: {item['categoria']}")
        self._min_val_lbl.configure(text=f"{format_watts_number(item['potencia_minima'])} W")
        self._max_val_lbl.configure(text=f"{format_watts_number(item['potencia_maxima'])} W")
        self._sug_val_lbl.configure(text=f"{format_watts_number(item['potencia_sugerida'])} W")
        self._use_btn.configure(state="normal")

    def get_current_item(self) -> dict[str, Any] | None:
        return self._current_item

    def _handle_use(self) -> None:
        if self._current_item is not None:
            self._on_use_value(self._current_item)


class PowerCatalogDialog(ctk.CTkToplevel):
    """Ventana modal de consulta del catálogo de potencias eléctricas típicas."""

    def __init__(
        self,
        master: Any,
        db: DatabaseManager,
        on_select_appliance: Callable[[dict[str, Any]], None],
        initial_category: str | None = None,
        initial_appliance_name: str | None = None,
    ) -> None:
        super().__init__(master)
        self.db = db
        self._on_select_appliance = on_select_appliance
        self._items_by_id: dict[str, dict[str, Any]] = {}

        self.title("Consulta de Potencias Eléctricas Típicas")
        self.geometry("760x620")
        self.minsize(680, 540)
        self.configure(fg_color=COLORS["bg_app"])
        self.transient(master)

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        self._build_header()
        self._build_filters(initial_category)
        self._build_table()
        self._build_detail_footer()

        self._load_catalog(preselect_name=initial_appliance_name)

        self.after(20, self._center_over_parent)

    def _center_over_parent(self) -> None:
        try:
            self.update_idletasks()
            parent = self.master.winfo_toplevel()
            px = parent.winfo_rootx()
            py = parent.winfo_rooty()
            pw = parent.winfo_width()
            ph = parent.winfo_height()
            w = self.winfo_width()
            h = self.winfo_height()
            x = max(0, px + (pw - w) // 2)
            y = max(0, py + (ph - h) // 2)
            self.geometry(f"+{x}+{y}")
        except Exception:
            pass

    def _build_header(self) -> None:
        header = ctk.CTkFrame(
            self,
            fg_color=COLORS["bg_card"],
            corner_radius=12,
            border_width=1,
            border_color=COLORS["border"],
        )
        header.grid(row=0, column=0, sticky="ew", padx=16, pady=(16, 10))
        header.grid_columnconfigure(0, weight=1)

        title_row = ctk.CTkFrame(header, fg_color="transparent")
        title_row.grid(row=0, column=0, sticky="ew", padx=16, pady=(12, 4))
        title_row.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            title_row,
            text="Catálogo de Potencias Eléctricas Típicas",
            font=FONTS["section_title"],
            text_color=COLORS["blue_accent"],
            anchor="w",
        ).grid(row=0, column=0, sticky="w")

        ctk.CTkLabel(
            title_row,
            text="Valor aproximado",
            font=("Segoe UI", 11, "bold"),
            text_color=COLORS["amber"],
            fg_color=COLORS["bg_card_alt"],
            corner_radius=6,
            padx=10,
            pady=3,
        ).grid(row=0, column=1, sticky="e")

        ctk.CTkLabel(
            header,
            text=CATALOG_DISCLAIMER,
            font=FONTS["small"],
            text_color=COLORS["text_secondary"],
            wraplength=700,
            justify="left",
            anchor="w",
        ).grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 12))

    def _build_filters(self, initial_category: str | None) -> None:
        bar = ctk.CTkFrame(
            self,
            fg_color=COLORS["bg_card"],
            corner_radius=10,
            border_width=1,
            border_color=COLORS["border"],
        )
        bar.grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 10))
        bar.grid_columnconfigure(2, weight=1)

        self._filter_icon = ctk.CTkLabel(bar, text="", image=get_icon("cat_other", (20, 20)))
        self._filter_icon.grid(row=0, column=0, padx=(12, 6), pady=10)

        try:
            cats = self.db.get_catalog_categories()
        except DatabaseError:
            cats = []
        cat_values = ["Todas"] + cats

        self.cat_filter = ctk.CTkOptionMenu(
            bar,
            values=cat_values,
            width=230,
            height=34,
            fg_color=COLORS["bg_input"],
            button_color=COLORS["blue_primary"],
            button_hover_color=COLORS["blue_hover"],
            text_color=COLORS["text_primary"],
            command=self._on_filter_changed,
        )
        self.cat_filter.grid(row=0, column=1, padx=(0, 10), pady=10)
        if initial_category and initial_category in cat_values:
            self.cat_filter.set(initial_category)
        else:
            self.cat_filter.set("Todas")
        self._update_filter_icon(self.cat_filter.get())

        self.search_entry = ctk.CTkEntry(
            bar,
            placeholder_text="Buscar aparato en el catálogo...",
            height=34,
            fg_color=COLORS["bg_input"],
            border_color=COLORS["border"],
        )
        self.search_entry.grid(row=0, column=2, sticky="ew", padx=(0, 12), pady=10)
        self.search_entry.bind("<KeyRelease>", lambda _e: self._load_catalog())

    def _build_table(self) -> None:
        self.table = DataTable(
            self,
            columns=[
                {"id": "nombre", "label": "Aparato", "width": 220, "anchor": "w"},
                {"id": "categoria", "label": "Categoría", "width": 185, "anchor": "w"},
                {"id": "min", "label": "Mín. (W)", "width": 85, "anchor": "e"},
                {"id": "max", "label": "Máx. (W)", "width": 85, "anchor": "e"},
                {"id": "sug", "label": "Sugerida (W)", "width": 95, "anchor": "e"},
            ],
            height=7,
            on_select=self._on_table_select,
            on_double_click=self._on_table_double_click,
        )
        self.table.grid(row=2, column=0, sticky="nsew", padx=16, pady=(0, 10))

    def _build_detail_footer(self) -> None:
        bottom = ctk.CTkFrame(self, fg_color="transparent")
        bottom.grid(row=3, column=0, sticky="ew", padx=16, pady=(0, 16))
        bottom.grid_columnconfigure(0, weight=1)

        self.detail_panel = CatalogDetailPanel(
            bottom,
            on_use_value=self._use_and_close,
            compact=False,
        )
        self.detail_panel.grid(row=0, column=0, sticky="ew")

        ctk.CTkButton(
            bottom,
            text="Cerrar",
            height=32,
            fg_color=COLORS["bg_card"],
            hover_color=COLORS["nav_hover"],
            text_color=COLORS["text_primary"],
            border_width=1,
            border_color=COLORS["border"],
            font=FONTS["body"],
            command=self.destroy,
        ).grid(row=1, column=0, sticky="e", pady=(8, 0))

    def _update_filter_icon(self, category: str) -> None:
        icon_name = "catalog" if category == "Todas" else get_category_icon_name(category)
        if category == "Todas":
            icon_name = "cat_other"
        self._filter_icon.configure(image=get_icon(icon_name, (20, 20)))

    def _on_filter_changed(self, category: str) -> None:
        self._update_filter_icon(category)
        self._load_catalog()

    def _load_catalog(self, preselect_name: str | None = None) -> None:
        try:
            items = self.db.get_catalog_appliances(
                categoria=self.cat_filter.get(),
                search_query=self.search_entry.get(),
            )
        except DatabaseError:
            items = []

        self._items_by_id = {str(it["id"]): it for it in items}
        rows: list[tuple[Any, ...]] = []
        iids: list[str] = []
        target_iid: str | None = None

        for it in items:
            iid = str(it["id"])
            rows.append(
                (
                    it["nombre"],
                    it["categoria"],
                    f"{format_watts_number(it['potencia_minima'])} W",
                    f"{format_watts_number(it['potencia_maxima'])} W",
                    f"{format_watts_number(it['potencia_sugerida'])} W",
                )
            )
            iids.append(iid)
            if preselect_name and it["nombre"].lower() == preselect_name.lower():
                target_iid = iid

        self.table.set_rows(rows, iids)

        if target_iid is None and iids:
            target_iid = iids[0]

        if target_iid is not None:
            self.table.tree.selection_set(target_iid)
            self.table.tree.see(target_iid)
            self.detail_panel.set_appliance(self._items_by_id.get(target_iid))
        else:
            self.detail_panel.set_appliance(None)

    def _on_table_select(self, iid: str | None) -> None:
        if iid is None:
            self.detail_panel.set_appliance(None)
            return
        self.detail_panel.set_appliance(self._items_by_id.get(iid))

    def _on_table_double_click(self, iid: str | None) -> None:
        if iid is not None and iid in self._items_by_id:
            self._use_and_close(self._items_by_id[iid])

    def _use_and_close(self, item: dict[str, Any]) -> None:
        self._on_select_appliance(item)
        self.destroy()
