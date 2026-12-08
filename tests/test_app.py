"""Pruebas integrales de cálculos, SQLite, Pandas, ReportLab PDF y GUI."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from database.database import DatabaseError, DatabaseManager
from modules.calculations import (
    build_consumption_dataframe,
    calculate_cost,
    calculate_kwh,
    compare_periods,
    group_consumption_by_category,
    summarize_consumption,
    validate_appliance_input,
    validate_positive_number,
)
from modules.reports import export_appliances_csv, export_history_csv, generate_pdf_report


def test_electrical_formulas() -> None:
    # kWh = (Watts * Horas * Días) / 1000
    kwh = calculate_kwh(1000, 5, 30)
    assert kwh == pytest.approx(150.0)
    assert calculate_cost(kwh, 2.5) == pytest.approx(375.0)

    # Caso fraccionario
    kwh2 = calculate_kwh(180, 24, 30)
    assert kwh2 == pytest.approx(129.6)
    assert calculate_cost(kwh2, 1.85) == pytest.approx(239.76)


def test_validations_reject_bad_inputs() -> None:
    ok, _, _ = validate_positive_number("-5", "Potencia")
    assert not ok

    ok, _, _ = validate_positive_number("0", "Potencia", allow_zero=False)
    assert not ok

    ok, _, _ = validate_positive_number("abc", "Potencia")
    assert not ok

    ok, _, _ = validate_appliance_input("", "Cocina", "500", "2", "30")
    assert not ok

    ok, _, _ = validate_appliance_input("Horno", "Cocina", "500", "25", "30")
    assert not ok

    ok, _, parsed = validate_appliance_input("  Horno   Microondas ", "Cocina", "1200", "0.5", "30", "Uso diario")
    assert ok
    assert parsed is not None
    assert parsed["name"] == "Horno Microondas"
    assert parsed["power_watts"] == 1200.0


def test_database_crud_history_and_settings(tmp_path: Path) -> None:
    db_file = tmp_path / "test_energy.db"
    db = DatabaseManager(db_file)

    # Categorías predeterminadas y personalizadas
    cats = db.get_categories()
    assert len(cats) >= 8
    new_cat_id = db.add_category("Jardinería", "Bombas y podadoras")
    assert db.get_category_by_name("Jardinería") is not None

    # Agregar, buscar, editar aparatos
    id1 = db.add_appliance("Refrigerador", "Refrigeración", 200, 24, 30, "Cocina")
    id2 = db.add_appliance("Bomba de Agua", "Jardinería", 750, 1, 30, "Patio")
    assert len(db.get_appliances()) == 2
    assert len(db.get_appliances(search_query="Bomba")) == 1
    assert len(db.get_appliances(category_name="Refrigeración")) == 1

    # No permitir borrar categoría en uso
    with pytest.raises(DatabaseError):
        db.delete_category(new_cat_id)

    db.update_appliance(id1, "Refrigerador Inverter", "Refrigeración", 150, 24, 30, "Actualizado")
    updated = db.get_appliance_by_id(id1)
    assert updated is not None
    assert updated["name"] == "Refrigerador Inverter"
    assert updated["power_watts"] == 150.0

    # Configuración
    db.update_settings({"price_per_kwh": "2.00", "household_name": "Casa Pruebas"})
    settings = db.get_all_settings()
    assert settings["household_name"] == "Casa Pruebas"
    assert float(settings["price_per_kwh"]) == pytest.approx(2.0)

    # Historial y comparación
    h1 = db.save_calculation_snapshot("Mes Base", notes="Primer periodo")
    db.update_appliance(id2, "Bomba de Agua", "Jardinería", 900, 2, 30, "Mayor uso")
    h2 = db.save_calculation_snapshot("Mes Dos", notes="Segundo periodo")

    history = db.get_history()
    assert len(history) == 2
    header1, items1 = db.get_history_detail(h1)
    header2, items2 = db.get_history_detail(h2)
    assert header1 is not None and header2 is not None
    assert len(items1) == 2 and len(items2) == 2
    diff = compare_periods(header1, header2)
    assert diff["kwh_diff"] > 0

    # Eliminar aparato y verificar
    db.delete_appliance(id2)
    assert len(db.get_appliances()) == 1
    db.delete_category(new_cat_id)
    db.delete_history(h1)
    assert len(db.get_history()) == 1


def test_pandas_analysis_and_reports(tmp_path: Path) -> None:
    db = DatabaseManager(tmp_path / "reports_test.db")
    db.load_demo_data()
    db.save_calculation_snapshot("Demo Periodo 1")

    appliances = db.get_appliances()
    df = build_consumption_dataframe(appliances, 2.0)
    assert not df.empty
    summary = summarize_consumption(df)
    assert summary["appliance_count"] == len(appliances)
    assert summary["total_kwh"] > 0
    assert df["percentage"].sum() == pytest.approx(100.0)

    cat_df = group_consumption_by_category(df)
    assert not cat_df.empty
    assert cat_df["percentage"].sum() == pytest.approx(100.0)

    pdf_path = generate_pdf_report(db, tmp_path / "reporte.pdf", report_name="Reporte Prueba", include_charts=True)
    assert pdf_path.exists()
    assert pdf_path.stat().st_size > 5000
    with open(pdf_path, "rb") as f:
        assert f.read(4) == b"%PDF"

    csv_path = export_appliances_csv(db, tmp_path / "aparatos.csv")
    assert csv_path.exists()
    read_df = pd.read_csv(csv_path)
    assert len(read_df) == len(appliances)

    hist_csv = export_history_csv(db, tmp_path / "historial.csv")
    assert hist_csv.exists()
    hist_df = pd.read_csv(hist_csv)
    assert len(hist_df) == 1


def test_gui_app_all_views_and_theme_switch(tmp_path: Path) -> None:
    from main import EnergyCalculatorApp

    app = EnergyCalculatorApp(db_path=str(tmp_path / "gui_test.db"))
    try:
        app.update()
        # Recorrer todas las vistas en estado vacío
        for key in ("dashboard", "appliances", "calculator", "statistics", "history", "reports", "settings"):
            app.show_view(key)
            app.update()

        # Cargar datos de demostración y guardar snapshot histórico para probar gráficas y tablas con datos
        app.db.load_demo_data()
        app.db.save_calculation_snapshot("Periodo GUI Test")

        for key in ("dashboard", "appliances", "calculator", "statistics", "history", "reports", "settings"):
            app.show_view(key)
            app.update()

        # Cambiar tema claro y volver a oscuro
        app._on_theme_changed("Light")
        app.update()
        app._refresh_all_themes()
        app._on_theme_changed("Dark")
        app.update()
        app._refresh_all_themes()
    finally:
        app.destroy()


def test_appliance_catalog_schema_extensibility_and_validations(tmp_path: Path) -> None:
    db = DatabaseManager(tmp_path / "catalog_test.db")

    # Verificar los 6 campos requeridos de appliance_catalog
    with db._connect() as conn:
        cols = [row["name"] for row in conn.execute("PRAGMA table_info(appliance_catalog)").fetchall()]
    assert cols == [
        "id",
        "nombre",
        "categoria",
        "potencia_minima",
        "potencia_maxima",
        "potencia_sugerida",
    ]

    # Verificar las 6 categorías y los 30 aparatos iniciales
    categories = db.get_catalog_categories()
    assert categories == [
        "Refrigeración y cocina",
        "Climatización y ventilación",
        "Entretenimiento y electrónica",
        "Lavado y limpieza",
        "Iluminación",
        "Otros",
    ]
    all_items = db.get_catalog_appliances()
    assert len(all_items) == 30

    fan = db.get_catalog_appliance_by_name("Ventilador de mesa")
    assert fan is not None
    assert fan["categoria"] == "Climatización y ventilación"
    assert fan["potencia_minima"] == 30.0
    assert fan["potencia_maxima"] == 60.0
    assert fan["potencia_sugerida"] == 45.0

    # Extensibilidad del catálogo y preservación de datos de usuario
    app_id = db.add_appliance("Ventilador de mesa", "Climatización", 45.0, 6.0, 30.0, "Desde catálogo")
    new_cat_item_id = db.add_catalog_appliance("Horno eléctrico", "Refrigeración y cocina", 1000.0, 2000.0)
    assert new_cat_item_id > 0
    assert len(db.get_catalog_appliances()) == 31

    # Modificar o eliminar entrada del catálogo no altera los aparatos guardados del usuario
    with db._connect() as conn:
        conn.execute("UPDATE appliance_catalog SET potencia_sugerida = 50 WHERE id = ?", (fan["id"],))
        conn.execute("DELETE FROM appliance_catalog WHERE id = ?", (fan["id"],))

    saved_user_appliance = db.get_appliance_by_id(app_id)
    assert saved_user_appliance is not None
    assert saved_user_appliance["name"] == "Ventilador de mesa"
    assert saved_user_appliance["power_watts"] == 45.0

    # Validaciones contra potencias <= 0
    for bad_watts in ("0", "-10", "0.0"):
        ok, _, _ = validate_appliance_input("Prueba", "Otros", bad_watts, "2", "30")
        assert not ok
    with pytest.raises(DatabaseError):
        db.add_appliance("Invalido 0", "Otros", 0, 2, 30)
    with pytest.raises(DatabaseError):
        db.add_appliance("Invalido negativo", "Otros", -25, 2, 30)
    with pytest.raises(DatabaseError):
        db.update_appliance(app_id, "Ventilador de mesa", "Climatización", 0, 6, 30)
    with pytest.raises(DatabaseError):
        db.add_catalog_appliance("Catalogo invalido", "Otros", 0, 100)


def test_gui_catalog_all_appliances_and_capture_modes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from main import EnergyCalculatorApp
    from modules.catalog import format_watts_number

    # Evitar que los messagebox modales bloqueen la prueba GUI
    monkeypatch.setattr("modules.appliances.messagebox.showinfo", lambda *a, **kw: None)
    monkeypatch.setattr("modules.appliances.messagebox.showwarning", lambda *a, **kw: None)

    app = EnergyCalculatorApp(db_path=str(tmp_path / "gui_catalog_test.db"))
    try:
        app.show_view("appliances")
        app.update()
        view = app._views["appliances"]

        # Probar todos los aparatos del catálogo a través de los menús del formulario
        tested_count = 0
        for cat in app.db.get_catalog_categories():
            view.catalog_category_menu.set(cat)
            view._on_catalog_category_changed(cat)
            app.update()

            expected_items = app.db.get_catalog_appliances(categoria=cat)
            assert list(view.catalog_appliance_menu.cget("values")) == [it["nombre"] for it in expected_items]

            for item in expected_items:
                view.catalog_appliance_menu.set(item["nombre"])
                view._on_catalog_appliance_changed(item["nombre"])
                app.update()

                shown = view.catalog_detail_panel.get_current_item()
                assert shown is not None
                assert shown["nombre"] == item["nombre"]
                assert shown["categoria"] == item["categoria"]
                assert shown["potencia_minima"] == item["potencia_minima"]
                assert shown["potencia_maxima"] == item["potencia_maxima"]
                assert shown["potencia_sugerida"] == item["potencia_sugerida"]

                # Simular clic en "Usar este valor"
                view._reset_form()
                view.catalog_detail_panel._handle_use()
                assert view.power_entry.get() == format_watts_number(item["potencia_sugerida"])
                assert view.name_entry.get() == item["nombre"]
                tested_count += 1

        assert tested_count == 30

        # Modo A: Usar valor sugerido del catálogo (Ventilador de mesa -> 45 W)
        view._reset_form()
        view.catalog_category_menu.set("Climatización y ventilación")
        view._on_catalog_category_changed("Climatización y ventilación")
        view.catalog_appliance_menu.set("Ventilador de mesa")
        view._on_catalog_appliance_changed("Ventilador de mesa")
        view.catalog_detail_panel._handle_use()
        assert view.power_entry.get() == "45"
        view.hours_entry.insert(0, "4")
        view.days_entry.insert(0, "30")
        view._update_live_preview()
        assert "5.40 kWh" in view._preview_lbl.cget("text")
        view._save_appliance()

        # Modo B: Captura manual exacta sin catálogo
        view._reset_form()
        view.name_entry.insert(0, "Bomba Exacta")
        view.category_menu.set("Otros")
        view.power_entry.insert(0, "745")
        view.hours_entry.insert(0, "1")
        view.days_entry.insert(0, "20")
        view._save_appliance()

        # Modo C: Seleccionar del catálogo y modificar potencia manualmente
        view._reset_form()
        view._open_catalog_dialog()
        app.update()
        assert view._catalog_dialog is not None and view._catalog_dialog.winfo_exists()
        view._catalog_dialog.cat_filter.set("Iluminación")
        view._catalog_dialog._on_filter_changed("Iluminación")
        view._catalog_dialog.search_entry.insert(0, "Foco incandescente")
        view._catalog_dialog._load_catalog()
        selected_dialog_item = view._catalog_dialog.detail_panel.get_current_item()
        assert selected_dialog_item is not None
        assert selected_dialog_item["nombre"] == "Foco incandescente"
        view._catalog_dialog.detail_panel._handle_use()
        app.update()
        assert not view._catalog_dialog.winfo_exists()
        assert view.power_entry.get() == "70"
        view.power_entry.delete(0, "end")
        view.power_entry.insert(0, "60")
        view._on_power_edited()
        view.hours_entry.insert(0, "5")
        view.days_entry.insert(0, "30")
        view._save_appliance()

        saved = app.db.get_appliances()
        by_name = {a["name"]: a for a in saved}
        assert by_name["Ventilador de mesa"]["power_watts"] == 45.0
        assert by_name["Bomba Exacta"]["power_watts"] == 745.0
        assert by_name["Foco incandescente"]["power_watts"] == 60.0

        # Verificar integración con calculadora (sin alterar su fórmula)
        assert calculate_kwh(45.0, 4.0, 30.0) == pytest.approx(5.4)
        app.show_view("calculator")
        app.update()
    finally:
        app.destroy()

