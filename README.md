# Calculadora de Energía — Sistema de Análisis del Consumo Eléctrico Doméstico

Aplicación de escritorio desarrollada en **Python 3** con **CustomTkinter**, **SQLite**, **Matplotlib**, **Pandas** y **ReportLab** para registrar aparatos eléctricos, calcular su consumo en kilowatt-hora (`kWh`), estimar costos de electricidad, comparar periodos históricos y generar reportes PDF y CSV.

## Estructura del proyecto

```text
proyecto final de analisis de consumo electrico/
├── main.py                  # Punto de entrada de la aplicación
├── requirements.txt         # Dependencias del proyecto
├── README.md                # Documentación e instrucciones de uso
├── database/
│   ├── __init__.py
│   └── database.py          # Esquema SQLite y capa CRUD
├── modules/
│   ├── __init__.py
│   ├── calculations.py      # Fórmulas eléctricas, validaciones y Pandas
│   ├── ui_theme.py          # Paleta oscura/clara con acentos azul y verde
│   ├── icons.py             # Generador y cargador de iconos PNG
│   ├── widgets.py           # Tarjetas KPI, tablas Treeview y lienzos Matplotlib
│   ├── dashboard.py         # Panel principal (Dashboard)
│   ├── appliances.py        # Registro, edición, búsqueda y categorías de aparatos
│   ├── calculator.py        # Calculadora de consumo, tarifa y simulador
│   ├── statistics.py        # Estadísticas, gráficas de barras/pastel y comparación
│   ├── history.py           # Historial de periodos y desglose guardado
│   ├── reports.py           # Generación de reportes PDF (ReportLab) y CSV (Pandas)
│   └── settings.py          # Configuración, categorías, datos demo y acerca de
├── assets/
│   └── icons/               # Iconos PNG de la interfaz
├── reports/                 # Carpeta predeterminada para PDF y CSV generados
└── tests/
    └── test_app.py          # Pruebas automatizadas
```

## Fórmulas implementadas

- **Consumo eléctrico (kWh):**
  `kWh = (Potencia en watts × Horas de uso diario × Días de uso) / 1000`
- **Costo estimado:**
  `Costo = Consumo en kWh × Precio por kWh`

## Instalación y ejecución

### Opción rápida (Windows — crea acceso directo en el Escritorio)

Al descargar el proyecto en Windows, haz doble clic en:

- `Instalar_y_Crear_Acceso_Directo.bat`

Este script configura el entorno virtual `.venv`, instala las dependencias de `requirements.txt`, genera los iconos (`.ico` y `.png`) y crea el acceso directo **Calculadora de Energía** directamente en el Escritorio.

Si ya instalaste las dependencias y solo deseas crear o regenerar el acceso directo en el Escritorio, ejecuta:

```powershell
powershell -ExecutionPolicy Bypass -File .\crear_acceso_directo.ps1
```

### Opción manual

1. **Crear o activar un entorno virtual (recomendado):**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

2. **Instalar las dependencias:**
   ```powershell
   pip install -r requirements.txt
   ```

3. **Ejecutar la aplicación:**
   ```powershell
   python main.py
   ```

## Pruebas automatizadas

Para verificar las fórmulas, base de datos SQLite, análisis con Pandas, exportación CSV y generación de reportes PDF:

```powershell
pytest -v
```
