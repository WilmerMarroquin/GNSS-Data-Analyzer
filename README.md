# GNSS Data Analyzer

Herramienta de análisis y visualización de datos GNSS capturados con smartphones, desarrollada como parte del **Trabajo 1: Geolocalización Móvil con Sistemas GNSS** para la asignatura *Tecnologías Emergentes I* (UNIR).

## Descripción del Proyecto

El proyecto consiste en la captura, procesamiento y comparación de datos de posicionamiento GNSS obtenidos **simultáneamente** con dos dispositivos móviles diferentes (HONOR ELI-NX9 y OPPO CPH3669), para evaluar la precisión y exactitud del GPS de consumo.

### Pruebas realizadas

| Prueba | Descripción |
|--------|-------------|
| **Ruta** | Trayecto lineal caminando por un recorrido planificado, registrando posiciones a 1 Hz con ambos celulares lado a lado |
| **Cancha (cerramiento)** | Recorrido del perímetro de una estructura abierta visible desde satélite, para evaluar el error de cierre del polígono |

### Qué hace el programa

1. **Limpia** los logs crudos (`.txt`) exportados desde GPSLogger, extrayendo solo los registros de posición (`Fix`)
2. **Genera CSVs** limpios con encabezado estandarizado
3. **Calcula distancias** totales de cada trayecto usando la fórmula de Haversine
4. **Genera un mapa interactivo** HTML con Google Maps API (vista satélite, con marcadores de inicio/fin y leyenda)
5. **Exporta archivos KML** separados para rutas y cancha, listos para importar en Google Earth
6. **Analiza el drift GPS** entre celulares: calcula la distancia punto a punto sincronizada por timestamp y genera gráficos estáticos (PNG) e interactivos (HTML)

## Estructura del Proyecto

```
GNSS/
├── GNSS_Data_Analyzer.py      # Script principal
├── pyproject.toml             # Definición del proyecto y dependencias (uv)
├── uv.lock                    # Lock file de dependencias
├── .python-version            # Versión de Python pinneada
├── .env                       # API key de Google Maps (no versionado)
├── .gitignore
├── README.md
├── comparativa_GNSS.md        # Análisis comparativo detallado
│
├── datos/                     # Logs crudos de GPSLogger
│   ├── cancha_cel_1.txt
│   ├── cancha_cel_2.txt
│   ├── ruta_cel_1.txt
│   └── ruta_cel_2.txt
│
├── datos_limpios/             # CSVs procesados (generado)
├── kml_output/                # KMLs generados (generado)
└── drift/                     # Análisis de drift entre celulares (generado)
    ├── drift_temporal.png         # Drift temporal ruta (estático)
    ├── drift_interactivo.html     # Drift temporal ruta (interactivo)
    ├── drift_data.csv             # Datos tabulados del drift de ruta
    ├── drift_stats.json           # Estadísticas de drift de ruta
    ├── cancha_superposicion.png   # Superposición de polígonos (estático)
    ├── cancha_superposicion.html  # Superposición de polígonos (interactivo)
    ├── cancha_drift_temporal.png  # Drift temporal cancha (complementario)
    └── cancha_drift_stats.json    # Estadísticas de drift de cancha
```

## Requisitos

- **Python 3.12+**
- **[uv](https://docs.astral.sh/uv/)** — gestor de entorno y dependencias
- Una **API key de Google Maps** para el mapa interactivo

### Dependencias (gestionadas automáticamente por uv)

| Paquete | Uso |
|---------|-----|
| `pandas` | Carga y merge de CSVs por timestamp |
| `numpy` | Cálculos vectorizados de Haversine |
| `matplotlib` | Gráfico estático de drift (PNG) |
| `plotly` | Gráfico interactivo de drift (HTML) |

## Instalación y Uso

### 1. Clonar el repositorio

```bash
git clone <url-del-repo>
cd GNSS
```

### 2. Instalar dependencias con uv

```bash
uv sync
```

Esto crea el entorno virtual (`.venv/`) e instala todas las dependencias automáticamente.

### 3. Configurar la API key

Crear un archivo `.env` en la raíz del proyecto:

```
GOOGLE_MAPS_API_KEY=tu_clave_de_google_maps_aqui
```

### 4. Ejecutar

```bash
uv run python GNSS_Data_Analyzer.py
```

### 5. Alternativa: activar el entorno y ejecutar

```bash
source .venv/bin/activate
python GNSS_Data_Analyzer.py
```

### 6. Seleccionar el interprete de Python en VS Code

1. Abre la paleta de comandos: `Ctrl+Shift+P`.
2. Ejecuta **Python: Select Interpreter**.
3. Elige el interprete del proyecto en `.venv/bin/python`.

> Tip: si usas `uv run` no necesitas activar el entorno cada vez. VS Code puede usar el interprete de `.venv` para ejecutar y depurar directamente.

### Salidas generadas

| Archivo | Ubicación | Descripción |
|---------|-----------|-------------|
| CSVs limpios | `datos_limpios/` | Datos filtrados y estandarizados |
| `rutas_GNSS.kml` | `kml_output/` | Trayectos de ruta de ambos celulares |
| `cancha_GNSS.kml` | `kml_output/` | Cerramientos de cancha de ambos celulares |
| `mapa_interactivo_GNSS.html` | Raíz | Mapa web interactivo con Google Maps |
| `drift_temporal.png` | `drift/` | Drift temporal de ruta (estático) |
| `drift_interactivo.html` | `drift/` | Drift temporal de ruta (interactivo) |
| `drift_data.csv` | `drift/` | Datos tabulados del drift de ruta |
| `drift_stats.json` | `drift/` | Estadísticas de drift de ruta |
| `cancha_superposicion.png` | `drift/` | Superposición de polígonos de cancha (estático) |
| `cancha_superposicion.html` | `drift/` | Superposición de polígonos de cancha (interactivo) |
| `cancha_drift_temporal.png` | `drift/` | Drift temporal de cancha (complementario) |
| `cancha_drift_stats.json` | `drift/` | Estadísticas de drift de cancha |

## Dispositivos Utilizados

| Celular | Marca | Modelo | Android | App |
|---------|-------|--------|---------|-----|
| Cel 1 🔴 | HONOR | ELI-NX9 | 15 | GPSLogger v3.1.1.2 |
| Cel 2 🟢 | OPPO | CPH3669 | 15 | GPSLogger v3.1.1.2 |

## Resultados Principales

- **Diferencia en distancias:** El OPPO reporta ~5% más distancia de forma consistente
- **Precisión horizontal:** Ambos reportan 3.79 m (idéntica)
- **Error de cierre (cancha):** HONOR 2.15 m (~2.15%) vs OPPO 2.47 m (~2.38%)
- **Drift entre dispositivos (ruta):** Media de 3.58 m (máx 13.39 m) estando lado a lado
- **Drift > 5 m:** El 19.5% del tiempo la separación reportada supera los 5 metros
- **Drift en cancha:** Media de 1.88 m (máx 5.46 m) en el cerramiento

Para el análisis completo, ver [`comparativa_GNSS.md`](comparativa_GNSS.md).

## Licencia

Proyecto académico — UNIR, Tecnologías Emergentes I, 2026.
