"""Capa de acceso a datos SQLite para Calculadora de Energía."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Iterator

from modules.calculations import calculate_cost, calculate_kwh


class DatabaseError(Exception):
    """Excepción controlada para errores de conexión o consulta en SQLite."""


DEFAULT_CATEGORIES: list[tuple[str, str]] = [
    ("Refrigeración", "Refrigeradores, congeladores y enfriadores"),
    ("Climatización", "Aire acondicionado, ventiladores y calefactores"),
    ("Iluminación", "Focos LED, lámparas y luminarias"),
    ("Cocina", "Microondas, licuadora, cafetera, horno eléctrico"),
    ("Lavado y limpieza", "Lavadora, secadora, plancha, aspiradora"),
    ("Entretenimiento", "Televisor, consola, equipo de sonido"),
    ("Cómputo y oficina", "Computadora, laptop, monitor, router, impresora"),
    ("Otros", "Otros aparatos eléctricos del hogar"),
]

DEFAULT_SETTINGS: dict[str, str] = {
    "price_per_kwh": "1.85",
    "household_name": "Mi Hogar",
    "theme_mode": "Dark",
    "currency_symbol": "$",
}

DEFAULT_APPLIANCE_CATALOG: list[tuple[str, str, float, float, float]] = [
    # Refrigeración y cocina
    ("Refrigerador doméstico", "Refrigeración y cocina", 100.0, 300.0, 200.0),
    ("Congelador", "Refrigeración y cocina", 100.0, 400.0, 250.0),
    ("Microondas", "Refrigeración y cocina", 800.0, 1500.0, 1150.0),
    ("Licuadora", "Refrigeración y cocina", 300.0, 800.0, 550.0),
    ("Cafetera", "Refrigeración y cocina", 600.0, 1200.0, 900.0),
    ("Tostadora", "Refrigeración y cocina", 800.0, 1500.0, 1150.0),
    ("Freidora de aire", "Refrigeración y cocina", 1200.0, 1800.0, 1500.0),
    # Climatización y ventilación
    ("Ventilador de mesa", "Climatización y ventilación", 30.0, 60.0, 45.0),
    ("Ventilador de techo", "Climatización y ventilación", 50.0, 100.0, 75.0),
    ("Aire acondicionado pequeño", "Climatización y ventilación", 700.0, 1200.0, 950.0),
    ("Aire acondicionado mediano", "Climatización y ventilación", 1000.0, 2000.0, 1500.0),
    ("Aire acondicionado grande", "Climatización y ventilación", 1800.0, 3000.0, 2400.0),
    # Entretenimiento y electrónica
    ("Televisión LED", "Entretenimiento y electrónica", 40.0, 150.0, 95.0),
    ("Consola de videojuegos", "Entretenimiento y electrónica", 70.0, 220.0, 145.0),
    ("Computadora de escritorio", "Entretenimiento y electrónica", 150.0, 500.0, 325.0),
    ("Laptop", "Entretenimiento y electrónica", 30.0, 100.0, 65.0),
    ("Monitor", "Entretenimiento y electrónica", 20.0, 60.0, 40.0),
    ("Router Wi-Fi", "Entretenimiento y electrónica", 5.0, 20.0, 12.5),
    ("Bocinas", "Entretenimiento y electrónica", 10.0, 100.0, 55.0),
    # Lavado y limpieza
    ("Lavadora", "Lavado y limpieza", 300.0, 700.0, 500.0),
    ("Secadora de ropa", "Lavado y limpieza", 1800.0, 5000.0, 3400.0),
    ("Aspiradora", "Lavado y limpieza", 600.0, 1800.0, 1200.0),
    ("Plancha", "Lavado y limpieza", 1000.0, 1800.0, 1400.0),
    # Iluminación
    ("Foco LED", "Iluminación", 5.0, 20.0, 12.5),
    ("Foco incandescente", "Iluminación", 40.0, 100.0, 70.0),
    ("Lámpara LED", "Iluminación", 5.0, 30.0, 17.5),
    # Otros
    ("Cargador de celular", "Otros", 5.0, 30.0, 17.5),
    ("Calentador eléctrico de agua", "Otros", 1500.0, 4500.0, 3000.0),
    ("Secadora de cabello", "Otros", 1000.0, 2000.0, 1500.0),
    ("Bomba de agua", "Otros", 370.0, 1500.0, 935.0),
]


class DatabaseManager:
    """Administra el esquema, conexión y operaciones CRUD en SQLite."""

    def __init__(self, db_path: str | Path | None = None) -> None:
        if db_path is None:
            base_dir = Path(__file__).resolve().parent.parent
            self.db_path = base_dir / "database" / "energy_calculator.db"
        else:
            self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn: sqlite3.Connection | None = None
        try:
            conn = sqlite3.connect(self.db_path, timeout=10.0)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON;")
            yield conn
            conn.commit()
        except sqlite3.Error as exc:
            if conn is not None:
                try:
                    conn.rollback()
                except sqlite3.Error:
                    pass
            raise DatabaseError(f"Error en la base de datos SQLite: {exc}") from exc
        finally:
            if conn is not None:
                conn.close()

    @staticmethod
    def _now_str() -> str:
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def initialize(self) -> None:
        """Crea las tablas necesarias e inserta valores iniciales si no existen."""
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS categories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    description TEXT NOT NULL DEFAULT '',
                    is_default INTEGER NOT NULL DEFAULT 0
                );

                CREATE TABLE IF NOT EXISTS appliances (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    category_id INTEGER NOT NULL,
                    power_watts REAL NOT NULL CHECK(power_watts > 0),
                    daily_hours REAL NOT NULL CHECK(daily_hours > 0 AND daily_hours <= 24),
                    usage_days REAL NOT NULL CHECK(usage_days > 0),
                    observations TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE RESTRICT
                );

                CREATE TABLE IF NOT EXISTS calculation_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    period_name TEXT NOT NULL,
                    household_name TEXT NOT NULL,
                    price_per_kwh REAL NOT NULL CHECK(price_per_kwh >= 0),
                    total_kwh REAL NOT NULL,
                    total_cost REAL NOT NULL,
                    appliance_count INTEGER NOT NULL,
                    notes TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS consumption_records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    history_id INTEGER,
                    appliance_id INTEGER,
                    appliance_name TEXT NOT NULL,
                    category_name TEXT NOT NULL,
                    power_watts REAL NOT NULL,
                    daily_hours REAL NOT NULL,
                    usage_days REAL NOT NULL,
                    kwh REAL NOT NULL,
                    cost REAL NOT NULL,
                    price_per_kwh REAL NOT NULL,
                    recorded_at TEXT NOT NULL,
                    FOREIGN KEY (history_id) REFERENCES calculation_history(id) ON DELETE CASCADE,
                    FOREIGN KEY (appliance_id) REFERENCES appliances(id) ON DELETE SET NULL
                );

                CREATE TABLE IF NOT EXISTS user_settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS appliance_catalog (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    nombre TEXT NOT NULL UNIQUE,
                    categoria TEXT NOT NULL,
                    potencia_minima REAL NOT NULL CHECK(potencia_minima > 0),
                    potencia_maxima REAL NOT NULL CHECK(potencia_maxima >= potencia_minima),
                    potencia_sugerida REAL NOT NULL CHECK(potencia_sugerida > 0)
                );
                """
            )

            for cat_name, cat_desc in DEFAULT_CATEGORIES:
                conn.execute(
                    """
                    INSERT OR IGNORE INTO categories (name, description, is_default)
                    VALUES (?, ?, 1)
                    """,
                    (cat_name, cat_desc),
                )

            now = self._now_str()
            for key, value in DEFAULT_SETTINGS.items():
                conn.execute(
                    """
                    INSERT OR IGNORE INTO user_settings (key, value, updated_at)
                    VALUES (?, ?, ?)
                    """,
                    (key, value, now),
                )

            for nombre, categoria, p_min, p_max, p_sug in DEFAULT_APPLIANCE_CATALOG:
                conn.execute(
                    """
                    INSERT OR IGNORE INTO appliance_catalog (
                        nombre, categoria, potencia_minima, potencia_maxima, potencia_sugerida
                    )
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (nombre, categoria, p_min, p_max, p_sug),
                )

    # ------------------------------------------------------------------
    # Categorías
    # ------------------------------------------------------------------
    def get_categories(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT id, name, description, is_default FROM categories ORDER BY is_default DESC, name ASC"
            ).fetchall()
            return [dict(r) for r in rows]

    def get_category_by_name(self, name: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT id, name, description, is_default FROM categories WHERE LOWER(name) = LOWER(?)",
                (name.strip(),),
            ).fetchone()
            return dict(row) if row else None

    def add_category(self, name: str, description: str = "") -> int:
        clean_name = " ".join(name.strip().split())
        if not clean_name:
            raise DatabaseError("El nombre de la categoría no puede estar vacío.")
        if self.get_category_by_name(clean_name) is not None:
            raise DatabaseError(f"La categoría '{clean_name}' ya existe.")
        with self._connect() as conn:
            cursor = conn.execute(
                "INSERT INTO categories (name, description, is_default) VALUES (?, ?, 0)",
                (clean_name, description.strip()),
            )
            return int(cursor.lastrowid)

    def delete_category(self, category_id: int) -> None:
        with self._connect() as conn:
            in_use = conn.execute(
                "SELECT COUNT(*) AS cnt FROM appliances WHERE category_id = ?",
                (category_id,),
            ).fetchone()["cnt"]
            if in_use > 0:
                raise DatabaseError(
                    "No se puede eliminar la categoría porque tiene aparatos asociados."
                )
            cat = conn.execute(
                "SELECT is_default FROM categories WHERE id = ?", (category_id,)
            ).fetchone()
            if cat is None:
                raise DatabaseError("La categoría no existe.")
            if cat["is_default"] == 1:
                raise DatabaseError("No se pueden eliminar las categorías predeterminadas.")
            conn.execute("DELETE FROM categories WHERE id = ?", (category_id,))

    # ------------------------------------------------------------------
    # Aparatos eléctricos
    # ------------------------------------------------------------------
    def get_appliances(
        self, search_query: str = "", category_name: str = "Todas"
    ) -> list[dict[str, Any]]:
        sql = """
            SELECT
                a.id,
                a.name,
                a.category_id,
                c.name AS category_name,
                a.power_watts,
                a.daily_hours,
                a.usage_days,
                a.observations,
                a.created_at,
                a.updated_at
            FROM appliances a
            INNER JOIN categories c ON c.id = a.category_id
            WHERE 1 = 1
        """
        params: list[Any] = []
        if search_query.strip():
            like = f"%{search_query.strip()}%"
            sql += " AND (a.name LIKE ? OR a.observations LIKE ? OR c.name LIKE ?)"
            params.extend([like, like, like])

        if category_name and category_name != "Todas":
            sql += " AND c.name = ?"
            params.append(category_name)

        sql += " ORDER BY a.id DESC"

        with self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()
            return [dict(r) for r in rows]

    def get_appliance_by_id(self, appliance_id: int) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT
                    a.id,
                    a.name,
                    a.category_id,
                    c.name AS category_name,
                    a.power_watts,
                    a.daily_hours,
                    a.usage_days,
                    a.observations,
                    a.created_at,
                    a.updated_at
                FROM appliances a
                INNER JOIN categories c ON c.id = a.category_id
                WHERE a.id = ?
                """,
                (appliance_id,),
            ).fetchone()
            return dict(row) if row else None

    def add_appliance(
        self,
        name: str,
        category_name: str,
        power_watts: float,
        daily_hours: float,
        usage_days: float,
        observations: str = "",
    ) -> int:
        if float(power_watts) <= 0:
            raise DatabaseError("La potencia en watts debe ser mayor que cero.")
        cat = self.get_category_by_name(category_name)
        if cat is None:
            raise DatabaseError(f"La categoría '{category_name}' no existe.")
        now = self._now_str()
        with self._connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO appliances (
                    name, category_id, power_watts, daily_hours,
                    usage_days, observations, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    name.strip(),
                    cat["id"],
                    float(power_watts),
                    float(daily_hours),
                    float(usage_days),
                    observations.strip(),
                    now,
                    now,
                ),
            )
            return int(cursor.lastrowid)

    def update_appliance(
        self,
        appliance_id: int,
        name: str,
        category_name: str,
        power_watts: float,
        daily_hours: float,
        usage_days: float,
        observations: str = "",
    ) -> None:
        if float(power_watts) <= 0:
            raise DatabaseError("La potencia en watts debe ser mayor que cero.")
        cat = self.get_category_by_name(category_name)
        if cat is None:
            raise DatabaseError(f"La categoría '{category_name}' no existe.")
        now = self._now_str()
        with self._connect() as conn:
            cursor = conn.execute(
                """
                UPDATE appliances
                SET name = ?, category_id = ?, power_watts = ?,
                    daily_hours = ?, usage_days = ?, observations = ?, updated_at = ?
                WHERE id = ?
                """,
                (
                    name.strip(),
                    cat["id"],
                    float(power_watts),
                    float(daily_hours),
                    float(usage_days),
                    observations.strip(),
                    now,
                    appliance_id,
                ),
            )
            if cursor.rowcount == 0:
                raise DatabaseError("El aparato seleccionado ya no existe.")

    def delete_appliance(self, appliance_id: int) -> None:
        with self._connect() as conn:
            cursor = conn.execute("DELETE FROM appliances WHERE id = ?", (appliance_id,))
            if cursor.rowcount == 0:
                raise DatabaseError("El aparato seleccionado no fue encontrado.")

    def clear_all_appliances(self) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM appliances")

    # ------------------------------------------------------------------
    # Catálogo de potencias eléctricas típicas
    # ------------------------------------------------------------------
    def get_catalog_categories(self) -> list[str]:
        """Devuelve las categorías distintas disponibles en el catálogo de potencias."""
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT categoria
                FROM appliance_catalog
                GROUP BY categoria
                ORDER BY MIN(id) ASC
                """
            ).fetchall()
            return [str(r["categoria"]) for r in rows]

    def get_catalog_appliances(
        self, categoria: str | None = None, search_query: str = ""
    ) -> list[dict[str, Any]]:
        """Lista los aparatos del catálogo, opcionalmente filtrados por categoría o texto."""
        sql = """
            SELECT id, nombre, categoria, potencia_minima, potencia_maxima, potencia_sugerida
            FROM appliance_catalog
            WHERE 1 = 1
        """
        params: list[Any] = []
        if categoria and categoria != "Todas":
            sql += " AND categoria = ?"
            params.append(categoria)
        if search_query.strip():
            like = f"%{search_query.strip()}%"
            sql += " AND (nombre LIKE ? OR categoria LIKE ?)"
            params.extend([like, like])
        sql += " ORDER BY id ASC"
        with self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()
            return [dict(r) for r in rows]

    def get_catalog_appliance_by_id(self, catalog_id: int) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT id, nombre, categoria, potencia_minima, potencia_maxima, potencia_sugerida
                FROM appliance_catalog
                WHERE id = ?
                """,
                (catalog_id,),
            ).fetchone()
            return dict(row) if row else None

    def get_catalog_appliance_by_name(self, nombre: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT id, nombre, categoria, potencia_minima, potencia_maxima, potencia_sugerida
                FROM appliance_catalog
                WHERE LOWER(nombre) = LOWER(?)
                """,
                (nombre.strip(),),
            ).fetchone()
            return dict(row) if row else None

    def add_catalog_appliance(
        self,
        nombre: str,
        categoria: str,
        potencia_minima: float,
        potencia_maxima: float,
        potencia_sugerida: float | None = None,
    ) -> int:
        """Agrega un nuevo aparato de referencia al catálogo de potencias típicas."""
        clean_name = " ".join(nombre.strip().split())
        clean_cat = " ".join(categoria.strip().split())
        if not clean_name:
            raise DatabaseError("El nombre del aparato de catálogo no puede estar vacío.")
        if not clean_cat:
            raise DatabaseError("La categoría del catálogo no puede estar vacía.")

        p_min = float(potencia_minima)
        p_max = float(potencia_maxima)
        if p_min <= 0 or p_max <= 0:
            raise DatabaseError("Las potencias del catálogo deben ser mayores que cero.")
        if p_max < p_min:
            raise DatabaseError("La potencia máxima no puede ser menor que la mínima.")

        p_sug = round((p_min + p_max) / 2.0, 2) if potencia_sugerida is None else float(potencia_sugerida)
        if p_sug <= 0:
            raise DatabaseError("La potencia sugerida debe ser mayor que cero.")

        if self.get_catalog_appliance_by_name(clean_name) is not None:
            raise DatabaseError(f"El aparato '{clean_name}' ya existe en el catálogo.")

        with self._connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO appliance_catalog (
                    nombre, categoria, potencia_minima, potencia_maxima, potencia_sugerida
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (clean_name, clean_cat, p_min, p_max, p_sug),
            )
            return int(cursor.lastrowid)

    # ------------------------------------------------------------------
    # Historial y registros de consumo
    # ------------------------------------------------------------------
    def save_calculation_snapshot(
        self,
        period_name: str,
        notes: str = "",
        price_override: float | None = None,
    ) -> int:
        clean_period = " ".join(period_name.strip().split())
        if not clean_period:
            raise DatabaseError("El nombre del periodo es obligatorio para guardar el historial.")

        appliances = self.get_appliances()
        if not appliances:
            raise DatabaseError(
                "No hay aparatos registrados para guardar en el historial."
            )

        settings = self.get_all_settings()
        price = (
            float(price_override)
            if price_override is not None
            else float(settings.get("price_per_kwh", "1.85"))
        )
        household = settings.get("household_name", "Mi Hogar")
        now = self._now_str()

        records: list[tuple[Any, ...]] = []
        total_kwh = 0.0
        total_cost = 0.0

        for item in appliances:
            kwh = calculate_kwh(item["power_watts"], item["daily_hours"], item["usage_days"])
            cost = calculate_cost(kwh, price)
            total_kwh += kwh
            total_cost += cost
            records.append(
                (
                    item["id"],
                    item["name"],
                    item["category_name"],
                    float(item["power_watts"]),
                    float(item["daily_hours"]),
                    float(item["usage_days"]),
                    round(kwh, 4),
                    round(cost, 4),
                    round(price, 4),
                    now,
                )
            )

        with self._connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO calculation_history (
                    period_name, household_name, price_per_kwh,
                    total_kwh, total_cost, appliance_count, notes, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    clean_period,
                    household,
                    round(price, 4),
                    round(total_kwh, 4),
                    round(total_cost, 4),
                    len(appliances),
                    notes.strip(),
                    now,
                ),
            )
            history_id = int(cursor.lastrowid)

            conn.executemany(
                """
                INSERT INTO consumption_records (
                    history_id, appliance_id, appliance_name, category_name,
                    power_watts, daily_hours, usage_days, kwh, cost,
                    price_per_kwh, recorded_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [(history_id, *rec) for rec in records],
            )
            return history_id

    def get_history(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, period_name, household_name, price_per_kwh,
                       total_kwh, total_cost, appliance_count, notes, created_at
                FROM calculation_history
                ORDER BY id DESC
                """
            ).fetchall()
            return [dict(r) for r in rows]

    def get_history_detail(
        self, history_id: int
    ) -> tuple[dict[str, Any] | None, list[dict[str, Any]]]:
        with self._connect() as conn:
            header = conn.execute(
                """
                SELECT id, period_name, household_name, price_per_kwh,
                       total_kwh, total_cost, appliance_count, notes, created_at
                FROM calculation_history
                WHERE id = ?
                """,
                (history_id,),
            ).fetchone()
            if header is None:
                return None, []
            items = conn.execute(
                """
                SELECT id, history_id, appliance_id, appliance_name, category_name,
                       power_watts, daily_hours, usage_days, kwh, cost,
                       price_per_kwh, recorded_at
                FROM consumption_records
                WHERE history_id = ?
                ORDER BY kwh DESC
                """,
                (history_id,),
            ).fetchall()
            return dict(header), [dict(r) for r in items]

    def delete_history(self, history_id: int) -> None:
        with self._connect() as conn:
            cursor = conn.execute(
                "DELETE FROM calculation_history WHERE id = ?", (history_id,)
            )
            if cursor.rowcount == 0:
                raise DatabaseError("El registro de historial seleccionado no existe.")

    # ------------------------------------------------------------------
    # Configuración de usuario
    # ------------------------------------------------------------------
    def get_all_settings(self) -> dict[str, str]:
        with self._connect() as conn:
            rows = conn.execute("SELECT key, value FROM user_settings").fetchall()
            result = dict(DEFAULT_SETTINGS)
            for row in rows:
                result[row["key"]] = row["value"]
            return result

    def get_setting(self, key: str, default: str = "") -> str:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT value FROM user_settings WHERE key = ?", (key,)
            ).fetchone()
            if row is not None:
                return str(row["value"])
            return DEFAULT_SETTINGS.get(key, default)

    def set_setting(self, key: str, value: str) -> None:
        now = self._now_str()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO user_settings (key, value, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at
                """,
                (key, str(value), now),
            )

    def update_settings(self, settings: dict[str, str]) -> None:
        now = self._now_str()
        with self._connect() as conn:
            for key, value in settings.items():
                conn.execute(
                    """
                    INSERT INTO user_settings (key, value, updated_at)
                    VALUES (?, ?, ?)
                    ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at
                    """,
                    (key, str(value), now),
                )

    # ------------------------------------------------------------------
    # Datos de demostración opcionales (claramente identificados)
    # ------------------------------------------------------------------
    def load_demo_data(self) -> int:
        """Inserta aparatos de demostración claramente etiquetados para pruebas."""
        demo_items = [
            ("Refrigerador Inverter [Demo]", "Refrigeración", 180.0, 24.0, 30.0, "Ciclo promedio con compresor inverter"),
            ("Aire Acondicionado Sala [Demo]", "Climatización", 1450.0, 5.0, 30.0, "Uso nocturno y tardes calurosas"),
            ("Televisor Smart 55\" [Demo]", "Entretenimiento", 120.0, 4.5, 30.0, "Uso familiar diario"),
            ("Computadora de Escritorio [Demo]", "Cómputo y oficina", 320.0, 6.0, 26.0, "Trabajo y estudio"),
            ("Lavadora Automática [Demo]", "Lavado y limpieza", 500.0, 1.5, 12.0, "3 cargas por semana"),
            ("Microondas [Demo]", "Cocina", 1100.0, 0.4, 30.0, "Calentado diario"),
            ("Iluminación LED Hogar [Demo]", "Iluminación", 95.0, 6.0, 30.0, "Conjunto de 10 focos LED"),
        ]
        existing_names = {item["name"] for item in self.get_appliances()}
        inserted = 0
        for name, cat, watts, hours, days, obs in demo_items:
            if name not in existing_names:
                self.add_appliance(name, cat, watts, hours, days, obs)
                inserted += 1
        return inserted
