"""Funciones de cálculo eléctrico, validación de entradas y procesamiento con Pandas."""

from __future__ import annotations

from typing import Any

import pandas as pd


def calculate_kwh(power_watts: float, daily_hours: float, usage_days: float) -> float:
    """Calcula el consumo eléctrico en kWh.

    Fórmula: kWh = (Potencia en watts × Horas de uso × Días de uso) / 1000
    """
    return (float(power_watts) * float(daily_hours) * float(usage_days)) / 1000.0


def calculate_cost(kwh: float, price_per_kwh: float) -> float:
    """Calcula el costo estimado a partir del consumo en kWh y la tarifa."""
    return float(kwh) * float(price_per_kwh)


def parse_number(value: str | float | int) -> float:
    """Convierte texto numérico (aceptando coma o punto decimal) a float."""
    if isinstance(value, (int, float)):
        return float(value)
    cleaned = str(value).strip().replace(",", ".")
    return float(cleaned)


def validate_positive_number(
    raw_value: str | float | int,
    field_name: str,
    allow_zero: bool = False,
    min_value: float | None = None,
    max_value: float | None = None,
) -> tuple[bool, str, float | None]:
    """Valida que un campo numérico sea válido y esté dentro de rango."""
    text = str(raw_value).strip()
    if not text:
        return False, f"El campo '{field_name}' es obligatorio.", None

    try:
        num = parse_number(text)
    except ValueError:
        return False, f"El campo '{field_name}' debe ser un número válido.", None

    if num != num or num in (float("inf"), float("-inf")):
        return False, f"El campo '{field_name}' contiene un valor numérico inválido.", None

    if allow_zero:
        if num < 0:
            return False, f"El campo '{field_name}' no puede ser negativo.", None
    else:
        if num <= 0:
            return False, f"El campo '{field_name}' debe ser mayor que cero.", None

    if min_value is not None and num < min_value:
        return False, f"El campo '{field_name}' debe ser mayor o igual a {min_value}.", None

    if max_value is not None and num > max_value:
        return False, f"El campo '{field_name}' no puede exceder {max_value}.", None

    return True, "", num


def validate_appliance_input(
    name: str,
    category_name: str,
    power_raw: str | float | int,
    hours_raw: str | float | int,
    days_raw: str | float | int,
    observations: str = "",
) -> tuple[bool, str, dict[str, Any] | None]:
    """Valida todos los campos de un aparato eléctrico antes de guardar."""
    clean_name = " ".join(str(name).strip().split())
    if not clean_name:
        return False, "El nombre del aparato es obligatorio.", None
    if len(clean_name) > 100:
        return False, "El nombre del aparato no debe superar 100 caracteres.", None

    clean_category = str(category_name).strip()
    if not clean_category:
        return False, "Debes seleccionar una categoría.", None

    ok, err, power_watts = validate_positive_number(
        power_raw, "Potencia (W)", allow_zero=False, max_value=100000.0
    )
    if not ok or power_watts is None:
        return False, err, None

    ok, err, daily_hours = validate_positive_number(
        hours_raw, "Horas de uso diario", allow_zero=False, max_value=24.0
    )
    if not ok or daily_hours is None:
        return False, err, None

    ok, err, usage_days = validate_positive_number(
        days_raw, "Días de uso en el periodo", allow_zero=False, max_value=366.0
    )
    if not ok or usage_days is None:
        return False, err, None

    clean_obs = str(observations).strip()
    if len(clean_obs) > 300:
        return False, "Las observaciones no deben superar 300 caracteres.", None

    return True, "", {
        "name": clean_name,
        "category_name": clean_category,
        "power_watts": round(power_watts, 2),
        "daily_hours": round(daily_hours, 2),
        "usage_days": round(usage_days, 2),
        "observations": clean_obs,
    }


def build_consumption_dataframe(
    appliances: list[dict[str, Any]],
    price_per_kwh: float,
) -> pd.DataFrame:
    """Construye un DataFrame de Pandas con el cálculo eléctrico de cada aparato."""
    columns = [
        "id",
        "name",
        "category_name",
        "power_watts",
        "daily_hours",
        "usage_days",
        "kwh",
        "cost",
        "percentage",
        "observations",
    ]
    if not appliances:
        return pd.DataFrame(columns=columns)

    rows = []
    for item in appliances:
        kwh = calculate_kwh(item["power_watts"], item["daily_hours"], item["usage_days"])
        cost = calculate_cost(kwh, price_per_kwh)
        rows.append(
            {
                "id": item.get("id"),
                "name": item["name"],
                "category_name": item.get("category_name", "Otros"),
                "power_watts": float(item["power_watts"]),
                "daily_hours": float(item["daily_hours"]),
                "usage_days": float(item["usage_days"]),
                "kwh": kwh,
                "cost": cost,
                "observations": item.get("observations", ""),
            }
        )

    df = pd.DataFrame(rows)
    total_kwh = float(df["kwh"].sum())
    if total_kwh > 0:
        df["percentage"] = (df["kwh"] / total_kwh) * 100.0
    else:
        df["percentage"] = 0.0

    df = df.sort_values(by="kwh", ascending=False).reset_index(drop=True)
    return df


def summarize_consumption(df: pd.DataFrame) -> dict[str, Any]:
    """Calcula métricas resumen a partir del DataFrame de consumo."""
    if df.empty:
        return {
            "total_kwh": 0.0,
            "total_cost": 0.0,
            "appliance_count": 0,
            "top_appliance_name": "Sin registros",
            "top_appliance_kwh": 0.0,
            "top_appliance_cost": 0.0,
            "avg_kwh": 0.0,
        }

    top_row = df.iloc[0]
    return {
        "total_kwh": float(df["kwh"].sum()),
        "total_cost": float(df["cost"].sum()),
        "appliance_count": int(len(df)),
        "top_appliance_name": str(top_row["name"]),
        "top_appliance_kwh": float(top_row["kwh"]),
        "top_appliance_cost": float(top_row["cost"]),
        "avg_kwh": float(df["kwh"].mean()),
    }


def group_consumption_by_category(df: pd.DataFrame) -> pd.DataFrame:
    """Agrupa consumo y costo por categoría usando Pandas."""
    if df.empty:
        return pd.DataFrame(columns=["category_name", "kwh", "cost", "count", "percentage"])

    grouped = (
        df.groupby("category_name", as_index=False)
        .agg(
            kwh=("kwh", "sum"),
            cost=("cost", "sum"),
            count=("name", "count"),
        )
        .sort_values(by="kwh", ascending=False)
        .reset_index(drop=True)
    )
    total_kwh = float(grouped["kwh"].sum())
    grouped["percentage"] = (grouped["kwh"] / total_kwh * 100.0) if total_kwh > 0 else 0.0
    return grouped


def compare_periods(period_a: dict[str, Any], period_b: dict[str, Any]) -> dict[str, Any]:
    """Compara dos periodos históricos (B respecto a A)."""
    kwh_a = float(period_a.get("total_kwh", 0.0))
    kwh_b = float(period_b.get("total_kwh", 0.0))
    cost_a = float(period_a.get("total_cost", 0.0))
    cost_b = float(period_b.get("total_cost", 0.0))

    kwh_diff = kwh_b - kwh_a
    cost_diff = cost_b - cost_a
    kwh_pct = ((kwh_diff / kwh_a) * 100.0) if kwh_a > 0 else (100.0 if kwh_b > 0 else 0.0)
    cost_pct = ((cost_diff / cost_a) * 100.0) if cost_a > 0 else (100.0 if cost_b > 0 else 0.0)

    return {
        "kwh_diff": kwh_diff,
        "cost_diff": cost_diff,
        "kwh_pct": kwh_pct,
        "cost_pct": cost_pct,
    }
