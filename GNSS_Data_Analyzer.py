import os
import json
import math
from datetime import datetime, timezone

import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")  # Backend sin GUI para generar PNGs
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import plotly.graph_objects as go

# --- CONFIGURACIÓN ---
CARPETA_ENTRADA = "./datos"             # Donde pones los .txt del celular
CARPETA_SALIDA = "./datos_limpios"      # Donde se guardarán los CSV limpios
CARPETA_KML = "./kml_output"            # Donde se guardarán los KML generados
CARPETA_DRIFT = "./drift"               # Donde se guardan los análisis de drift
ARCHIVO_MAPA = "mapa_interactivo_GNSS.html"

def cargar_env(ruta=".env"):
    """Carga variables de entorno desde un archivo .env (sin dependencias externas)"""
    env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ruta)
    if os.path.exists(env_path):
        with open(env_path) as f:
            for linea in f:
                linea = linea.strip()
                if linea and not linea.startswith("#") and "=" in linea:
                    clave, valor = linea.split("=", 1)
                    os.environ[clave.strip()] = valor.strip()
    else:
        print(f"⚠️  Archivo {ruta} no encontrado. Creá uno con GOOGLE_MAPS_API_KEY=tu_clave")

# Cargar variables de entorno al importar el módulo
cargar_env()

# Encabezado que definiste para que sea válido en la entrega
HEADER = "Fix,Provider,LatitudeDegrees,LongitudeDegrees,AltitudeMeters,SpeedMps,AccuracyMeters,BearingDegrees,UnixTimeMillis,SpeedAccuracyMps,BearingAccuracyDegrees,elapsedRealtimeNanos,VerticalAccuracyMeters,MockLocation,NumberOfUsedSignals,VerticalSpeedAccuracyMps,SolutionType\n"

# Colores por celular
COLORES = {
    "cel_1": {"hex": "#FF0000", "kml": "ff0000ff"},  # Rojo (KML es AABBGGRR)
    "cel_2": {"hex": "#00FF00", "kml": "ff00ff00"}   # Verde
}

def haversine(lat1, lon1, lat2, lon2):
    """Calcula la distancia en metros entre dos puntos usando la fórmula de Haversine"""
    R = 6371000  # Radio de la Tierra en metros
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)
    
    a = math.sin(delta_phi/2)**2 + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda/2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
    
    return R * c

def calcular_distancia_total(puntos):
    """Calcula la distancia total de un trayecto en metros"""
    distancia = 0
    for i in range(1, len(puntos)):
        distancia += haversine(puntos[i-1][0], puntos[i-1][1], puntos[i][0], puntos[i][1])
    return distancia

def obtener_color(nombre_archivo):
    """Retorna el color según si es cel_1 o cel_2"""
    if "cel_1" in nombre_archivo.lower():
        return COLORES["cel_1"]
    elif "cel_2" in nombre_archivo.lower():
        return COLORES["cel_2"]
    return {"hex": "#0000FF", "kml": "ffff0000"}  # Azul por defecto

def obtener_etiqueta(nombre_archivo):
    """Retorna el nombre sin extensión"""
    return nombre_archivo.replace(".txt", "").replace(".csv", "")

def procesar_todo():
    # 1. Crear carpetas si no existen
    for carpeta in [CARPETA_SALIDA, CARPETA_KML, CARPETA_DRIFT]:
        if not os.path.exists(carpeta):
            os.makedirs(carpeta)
    
    if not os.path.exists(CARPETA_ENTRADA):
        print(f"❌ Error: Crea la carpeta '{CARPETA_ENTRADA}' y mete tus archivos .txt")
        return

    archivos = [f for f in os.listdir(CARPETA_ENTRADA) if f.endswith('.txt')]
    if not archivos:
        print("⚠️ No hay archivos .txt para procesar.")
        return

    rutas = []
    for nombre_archivo in archivos:
        puntos_ruta = []
        archivo_txt = os.path.join(CARPETA_ENTRADA, nombre_archivo)
        archivo_csv_limpio = os.path.join(CARPETA_SALIDA, nombre_archivo.replace(".txt", "_limpio.csv"))
        print(f"Procesando: {nombre_archivo}...")
        with open(archivo_txt, 'r') as fin, open(archivo_csv_limpio, 'w') as fout:
            fout.write(HEADER)
            for linea in fin:
                if linea.startswith("Fix,"):
                    fout.write(linea)
                    partes = linea.split(",")
                    lat, lon = float(partes[2]), float(partes[3])
                    puntos_ruta.append([lat, lon])
        if puntos_ruta:
            distancia = calcular_distancia_total(puntos_ruta)
            rutas.append({
                "nombre": nombre_archivo,
                "etiqueta": obtener_etiqueta(nombre_archivo),
                "puntos": puntos_ruta,
                "distancia_m": distancia,
                "color": obtener_color(nombre_archivo)
            })
            print(f"   → {len(puntos_ruta)} puntos, {distancia:.2f} metros")

    # Generar HTML con Google Maps
    generar_html_google_maps(rutas)
    # Generar archivos KML separados (rutas y cancha)
    generar_kmls_separados(rutas)
    # Análisis de drift entre celulares (rutas sincronizadas)
    analizar_drift()
    # Análisis de drift de cancha (cerramiento) + superposición de polígonos
    analizar_drift_cancha()
    print(f"\n✅ PROCESO COMPLETADO")
    print(f"📂 CSVs listos en: {CARPETA_SALIDA}")
    print(f"🌐 Mapa visual generado: {ARCHIVO_MAPA}")
    print(f"🗺️  KMLs generados en: {CARPETA_KML}/")
    print(f"📊 Análisis de drift en: {CARPETA_DRIFT}/")

def generar_kmls_separados(rutas):
    """Genera 2 KMLs: uno para rutas y otro para cancha"""
    
    # Separar rutas por tipo
    rutas_ruta = [r for r in rutas if "ruta" in r["nombre"].lower()]
    rutas_cancha = [r for r in rutas if "cancha" in r["nombre"].lower()]
    
    def escribir_kml(archivo, lista_rutas, titulo):
        with open(archivo, "w", encoding="utf-8") as f:
            f.write('<?xml version="1.0" encoding="UTF-8"?>\n')
            f.write('<kml xmlns="http://www.opengis.net/kml/2.2">\n<Document>\n')
            f.write(f'  <name>{titulo}</name>\n')

            # Definir estilos (rojo y verde)
            f.write('  <Style id="estilo_cel_1">\n')
            f.write('    <LineStyle>\n')
            f.write(f'      <color>{COLORES["cel_1"]["kml"]}</color>\n')
            f.write('      <width>4</width>\n')
            f.write('    </LineStyle>\n')
            f.write('  </Style>\n')
            
            f.write('  <Style id="estilo_cel_2">\n')
            f.write('    <LineStyle>\n')
            f.write(f'      <color>{COLORES["cel_2"]["kml"]}</color>\n')
            f.write('      <width>4</width>\n')
            f.write('    </LineStyle>\n')
            f.write('  </Style>\n')

            for ruta in lista_rutas:
                estilo = "#estilo_cel_1" if "cel_1" in ruta["nombre"].lower() else "#estilo_cel_2"
                distancia = ruta["distancia_m"]
                
                f.write(f'  <Placemark>\n')
                f.write(f'    <name>{ruta["etiqueta"]} ({distancia:.1f}m)</name>\n')
                f.write(f'    <description>Distancia total: {distancia:.2f} metros</description>\n')
                f.write(f'    <styleUrl>{estilo}</styleUrl>\n')
                f.write('    <LineString>\n')
                f.write('      <altitudeMode>clampToGround</altitudeMode>\n')
                f.write('      <coordinates>\n')
                for pt in ruta["puntos"]:
                    f.write(f'        {pt[1]},{pt[0]},0\n')
                f.write('      </coordinates>\n')
                f.write('    </LineString>\n')
                f.write('  </Placemark>\n')

            f.write('</Document>\n</kml>')
        print(f"✅ KML generado: {archivo}")
    
    # Generar los 2 KMLs en la carpeta de salida
    if rutas_ruta:
        escribir_kml(os.path.join(CARPETA_KML, "rutas_GNSS.kml"), rutas_ruta, "Rutas GNSS - Comparativa Cel 1 vs Cel 2")
    if rutas_cancha:
        escribir_kml(os.path.join(CARPETA_KML, "cancha_GNSS.kml"), rutas_cancha, "Cancha GNSS - Comparativa Cel 1 vs Cel 2")

def generar_html_google_maps(rutas):
    api_key = os.environ.get("GOOGLE_MAPS_API_KEY", "")
    if not api_key:
        print("⚠️  GOOGLE_MAPS_API_KEY no configurada en .env. El mapa no funcionará.")
    # Centrar el mapa en el primer punto disponible
    center = [4.730, -74.270]
    for ruta in rutas:
        if ruta["puntos"]:
            center = ruta["puntos"][0]
            break
    
    # Preparar rutas con info para JSON
    rutas_json_data = []
    for r in rutas:
        rutas_json_data.append({
            "nombre": r["nombre"],
            "etiqueta": r["etiqueta"],
            "puntos": r["puntos"],
            "distancia_m": round(r["distancia_m"], 2),
            "color": r["color"]["hex"]
        })
    
    rutas_json = json.dumps(rutas_json_data)
    html = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset='utf-8'>
    <title>Mapa GNSS - Comparativa Celulares</title>
    <style>
        #map {{ height: 100vh; width: 100vw; }}
        .legend {{
            background: white;
            padding: 10px;
            margin: 10px;
            border-radius: 5px;
            box-shadow: 0 2px 6px rgba(0,0,0,0.3);
            font-family: Arial, sans-serif;
            font-size: 12px;
        }}
        .legend h4 {{ margin: 0 0 10px 0; }}
        .legend-item {{ display: flex; align-items: center; margin: 5px 0; }}
        .legend-color {{ width: 20px; height: 4px; margin-right: 8px; }}
    </style>
</head>
<body>
    <div id='map'></div>
    <script>
        var rutas = {rutas_json};
        function initMap() {{
            var map = new google.maps.Map(document.getElementById('map'), {{
                zoom: 16,
                center: {{lat: {center[0]}, lng: {center[1]}}},
                mapTypeId: 'satellite',
                scaleControl: true
            }});
            
            // Crear leyenda
            var legend = document.createElement('div');
            legend.className = 'legend';
            legend.innerHTML = '<h4>Leyenda</h4>';
            
            rutas.forEach(function(ruta, idx) {{
                var puntos = ruta.puntos.map(function(pt) {{
                    return {{lat: pt[0], lng: pt[1]}};
                }});
                if (puntos.length > 0) {{
                    var polyline = new google.maps.Polyline({{
                        path: puntos,
                        geodesic: true,
                        strokeColor: ruta.color,
                        strokeOpacity: 0.9,
                        strokeWeight: 4
                    }});
                    polyline.setMap(map);
                    
                    // Info window para la línea
                    var infoContent = '<b>' + ruta.etiqueta + '</b><br>Distancia: ' + ruta.distancia_m + ' m';
                    
                    // Marcador inicio
                    new google.maps.Marker({{
                        position: puntos[0],
                        map: map,
                        label: 'I',
                        title: 'Inicio: ' + ruta.etiqueta + ' (' + ruta.distancia_m + 'm)',
                        icon: {{
                            path: google.maps.SymbolPath.CIRCLE,
                            scale: 8,
                            fillColor: ruta.color,
                            fillOpacity: 1,
                            strokeColor: '#ffffff',
                            strokeWeight: 2
                        }}
                    }});
                    // Marcador fin
                    new google.maps.Marker({{
                        position: puntos[puntos.length-1],
                        map: map,
                        label: 'F',
                        title: 'Fin: ' + ruta.etiqueta + ' (' + ruta.distancia_m + 'm)',
                        icon: {{
                            path: google.maps.SymbolPath.BACKWARD_CLOSED_ARROW,
                            scale: 6,
                            fillColor: ruta.color,
                            fillOpacity: 1,
                            strokeColor: '#ffffff',
                            strokeWeight: 2
                        }}
                    }});
                    
                    // Agregar a leyenda
                    legend.innerHTML += '<div class="legend-item"><div class="legend-color" style="background:' + ruta.color + '"></div>' + ruta.etiqueta + ' (' + ruta.distancia_m + 'm)</div>';
                }}
            }});
            
            map.controls[google.maps.ControlPosition.LEFT_BOTTOM].push(legend);
        }}
    </script>
    <script src="https://maps.googleapis.com/maps/api/js?key={api_key}&callback=initMap" async defer></script>
</body>
</html>
"""
    with open(ARCHIVO_MAPA, "w", encoding="utf-8") as f:
        f.write(html)

# ---------------------------------------------------------------------------
# ANÁLISIS DE DRIFT ENTRE CELULARES
# ---------------------------------------------------------------------------

def _haversine_vectorizado(lat1, lon1, lat2, lon2):
    """Haversine vectorizado con numpy (arrays → array de distancias en metros)"""
    R = 6_371_000  # Radio terrestre en metros
    phi1, phi2 = np.radians(lat1), np.radians(lat2)
    dphi = np.radians(lat2 - lat1)
    dlam = np.radians(lon2 - lon1)
    a = np.sin(dphi / 2) ** 2 + np.cos(phi1) * np.cos(phi2) * np.sin(dlam / 2) ** 2
    return R * 2 * np.arctan2(np.sqrt(a), np.sqrt(1 - a))


def analizar_drift():
    """Compara las rutas de ambos celulares segundo a segundo y genera gráficos de drift."""
    archivo_cel1 = os.path.join(CARPETA_SALIDA, "ruta_cel_1_limpio.csv")
    archivo_cel2 = os.path.join(CARPETA_SALIDA, "ruta_cel_2_limpio.csv")

    if not os.path.exists(archivo_cel1) or not os.path.exists(archivo_cel2):
        print("⚠️  No se encontraron ambos CSVs de ruta. Saltando análisis de drift.")
        return

    os.makedirs(CARPETA_DRIFT, exist_ok=True)

    # --- Cargar datos ---
    df1 = pd.read_csv(archivo_cel1)
    df2 = pd.read_csv(archivo_cel2)

    # --- Emparejar por UnixTimeMillis ---
    merged = pd.merge(
        df1[["UnixTimeMillis", "LatitudeDegrees", "LongitudeDegrees", "AltitudeMeters"]],
        df2[["UnixTimeMillis", "LatitudeDegrees", "LongitudeDegrees", "AltitudeMeters"]],
        on="UnixTimeMillis",
        suffixes=("_cel1", "_cel2"),
    )

    if merged.empty:
        print("⚠️  No hay timestamps coincidentes entre rutas. Saltando drift.")
        return

    # --- Calcular distancia horizontal y vertical ---
    merged["distancia_m"] = _haversine_vectorizado(
        merged["LatitudeDegrees_cel1"].values,
        merged["LongitudeDegrees_cel1"].values,
        merged["LatitudeDegrees_cel2"].values,
        merged["LongitudeDegrees_cel2"].values,
    )
    merged["diff_altitud_m"] = (
        merged["AltitudeMeters_cel1"] - merged["AltitudeMeters_cel2"]
    ).abs()

    # Tiempo transcurrido en segundos desde el inicio
    t0 = merged["UnixTimeMillis"].iloc[0]
    merged["tiempo_s"] = (merged["UnixTimeMillis"] - t0) / 1000.0

    # Timestamps legibles (UTC)
    merged["timestamp"] = pd.to_datetime(merged["UnixTimeMillis"], unit="ms", utc=True)

    # --- Estadísticas ---
    stats = {
        "puntos_sincronizados": len(merged),
        "distancia_media_m": round(float(merged["distancia_m"].mean()), 3),
        "distancia_mediana_m": round(float(merged["distancia_m"].median()), 3),
        "distancia_max_m": round(float(merged["distancia_m"].max()), 3),
        "distancia_min_m": round(float(merged["distancia_m"].min()), 3),
        "desviacion_std_m": round(float(merged["distancia_m"].std()), 3),
        "pct_mayor_5m": round(float((merged["distancia_m"] > 5).mean() * 100), 2),
        "pct_mayor_3m": round(float((merged["distancia_m"] > 3).mean() * 100), 2),
        "diff_altitud_media_m": round(float(merged["diff_altitud_m"].mean()), 3),
    }

    # Guardar estadísticas en JSON
    with open(os.path.join(CARPETA_DRIFT, "drift_stats.json"), "w", encoding="utf-8") as f:
        json.dump(stats, f, indent=2, ensure_ascii=False)

    print(f"\n📊 ANÁLISIS DE DRIFT (Ruta cel_1 vs cel_2)")
    print(f"   Puntos sincronizados: {stats['puntos_sincronizados']}")
    print(f"   Distancia media:      {stats['distancia_media_m']:.2f} m")
    print(f"   Distancia máxima:     {stats['distancia_max_m']:.2f} m")
    print(f"   Distancia mínima:     {stats['distancia_min_m']:.2f} m")
    print(f"   Desviación estándar:  {stats['desviacion_std_m']:.2f} m")
    print(f"   % tiempo > 5 m:      {stats['pct_mayor_5m']:.1f}%")
    print(f"   % tiempo > 3 m:      {stats['pct_mayor_3m']:.1f}%")

    # --- Gráfico estático (matplotlib) ---
    _generar_grafico_estatico(merged, stats)

    # --- Gráfico interactivo (plotly) ---
    _generar_grafico_interactivo(merged, stats)

    # --- Guardar CSV de drift ---
    merged.to_csv(os.path.join(CARPETA_DRIFT, "drift_data.csv"), index=False)
    print(f"   💾 CSV de drift guardado en {CARPETA_DRIFT}/drift_data.csv")


def _generar_grafico_estatico(merged, stats):
    """Genera un gráfico PNG con matplotlib del drift a lo largo del tiempo."""
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 8), sharex=True,
                                    gridspec_kw={"height_ratios": [3, 1]})
    fig.suptitle(
        "Drift GPS entre celulares — HONOR ELI-NX9 vs OPPO CPH3669",
        fontsize=14, fontweight="bold",
    )

    tiempo = merged["tiempo_s"].values
    distancia = merged["distancia_m"].values

    # --- Panel superior: distancia ---
    ax1.fill_between(tiempo, distancia, alpha=0.25, color="#2196F3")
    ax1.plot(tiempo, distancia, linewidth=0.8, color="#1565C0", label="Distancia entre celulares")

    # Líneas de referencia
    ax1.axhline(stats["distancia_media_m"], color="#FF9800", linestyle="--", linewidth=1.2,
                label=f"Media: {stats['distancia_media_m']:.2f} m")
    ax1.axhline(stats["distancia_mediana_m"], color="#4CAF50", linestyle=":", linewidth=1.2,
                label=f"Mediana: {stats['distancia_mediana_m']:.2f} m")
    ax1.axhline(5, color="#F44336", linestyle="-.", linewidth=0.9, alpha=0.6, label="Umbral 5 m")

    ax1.set_ylabel("Distancia (m)", fontsize=11)
    ax1.legend(loc="upper right", fontsize=9)
    ax1.grid(True, alpha=0.3)
    ax1.set_ylim(bottom=0)

    # Anotación del máximo
    idx_max = merged["distancia_m"].idxmax()
    ax1.annotate(
        f"Máx: {stats['distancia_max_m']:.2f} m",
        xy=(merged.loc[idx_max, "tiempo_s"], stats["distancia_max_m"]),
        xytext=(merged.loc[idx_max, "tiempo_s"] + 30, stats["distancia_max_m"] + 0.5),
        arrowprops=dict(arrowstyle="->", color="#F44336"),
        fontsize=9, color="#F44336",
    )

    # Caja de estadísticas
    textstr = (
        f"Puntos: {stats['puntos_sincronizados']}\n"
        f"Media: {stats['distancia_media_m']:.2f} m\n"
        f"Std: {stats['desviacion_std_m']:.2f} m\n"
        f">5 m: {stats['pct_mayor_5m']:.1f}%"
    )
    props = dict(boxstyle="round", facecolor="wheat", alpha=0.8)
    ax1.text(0.02, 0.95, textstr, transform=ax1.transAxes, fontsize=9,
             verticalalignment="top", bbox=props)

    # --- Panel inferior: diferencia de altitud ---
    ax2.fill_between(tiempo, merged["diff_altitud_m"].values, alpha=0.3, color="#9C27B0")
    ax2.plot(tiempo, merged["diff_altitud_m"].values, linewidth=0.7, color="#7B1FA2",
             label=f"Δ Altitud (media: {stats['diff_altitud_media_m']:.2f} m)")
    ax2.set_ylabel("Δ Altitud (m)", fontsize=11)
    ax2.set_xlabel("Tiempo transcurrido (s)", fontsize=11)
    ax2.legend(loc="upper right", fontsize=9)
    ax2.grid(True, alpha=0.3)
    ax2.set_ylim(bottom=0)

    # Etiquetas de minutos en eje X
    def formato_minutos(x, _):
        m, s = divmod(int(x), 60)
        return f"{m}:{s:02d}"
    ax2.xaxis.set_major_formatter(ticker.FuncFormatter(formato_minutos))
    ax2.xaxis.set_major_locator(ticker.MultipleLocator(60))

    plt.tight_layout()
    ruta_png = os.path.join(CARPETA_DRIFT, "drift_temporal.png")
    fig.savefig(ruta_png, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"   📈 Gráfico estático guardado en {ruta_png}")


def _generar_grafico_interactivo(merged, stats):
    """Genera un gráfico HTML interactivo con Plotly del drift a lo largo del tiempo."""
    from plotly.subplots import make_subplots

    fig = make_subplots(
        rows=2, cols=1, shared_xaxes=True,
        row_heights=[0.7, 0.3],
        subplot_titles=("Distancia horizontal entre celulares", "Diferencia de altitud"),
        vertical_spacing=0.08,
    )

    tiempo = merged["tiempo_s"].values
    timestamps = merged["timestamp"].dt.strftime("%H:%M:%S").values

    # Panel superior — distancia
    hover_dist = [
        f"<b>t={t:.0f}s</b> ({ts})<br>"
        f"Distancia: {d:.2f} m<br>"
        f"Lat₁: {la1:.7f}° | Lon₁: {lo1:.7f}°<br>"
        f"Lat₂: {la2:.7f}° | Lon₂: {lo2:.7f}°"
        for t, ts, d, la1, lo1, la2, lo2 in zip(
            tiempo, timestamps,
            merged["distancia_m"],
            merged["LatitudeDegrees_cel1"], merged["LongitudeDegrees_cel1"],
            merged["LatitudeDegrees_cel2"], merged["LongitudeDegrees_cel2"],
        )
    ]

    fig.add_trace(
        go.Scatter(
            x=tiempo, y=merged["distancia_m"],
            mode="lines", fill="tozeroy",
            line=dict(color="#1565C0", width=1.2),
            fillcolor="rgba(33,150,243,0.2)",
            name="Distancia",
            hovertext=hover_dist, hoverinfo="text",
        ),
        row=1, col=1,
    )

    # Líneas de referencia
    for val, color, nombre, dash in [
        (stats["distancia_media_m"], "#FF9800", f"Media ({stats['distancia_media_m']:.2f} m)", "dash"),
        (stats["distancia_mediana_m"], "#4CAF50", f"Mediana ({stats['distancia_mediana_m']:.2f} m)", "dot"),
        (5, "#F44336", "Umbral 5 m", "dashdot"),
    ]:
        fig.add_hline(y=val, line_dash=dash, line_color=color,
                      annotation_text=nombre, row=1, col=1)

    # Panel inferior — altitud
    fig.add_trace(
        go.Scatter(
            x=tiempo, y=merged["diff_altitud_m"],
            mode="lines", fill="tozeroy",
            line=dict(color="#7B1FA2", width=1),
            fillcolor="rgba(156,39,176,0.2)",
            name="Δ Altitud",
        ),
        row=2, col=1,
    )

    fig.update_xaxes(title_text="Tiempo transcurrido (s)", row=2, col=1)
    fig.update_yaxes(title_text="Distancia (m)", row=1, col=1, rangemode="tozero")
    fig.update_yaxes(title_text="Δ Altitud (m)", row=2, col=1, rangemode="tozero")

    fig.update_layout(
        title=dict(
            text=(
                "<b>Drift GPS — HONOR ELI-NX9 vs OPPO CPH3669</b><br>"
                f"<sup>Media: {stats['distancia_media_m']:.2f} m | "
                f"Máx: {stats['distancia_max_m']:.2f} m | "
                f"Std: {stats['desviacion_std_m']:.2f} m | "
                f">5 m: {stats['pct_mayor_5m']:.1f}%</sup>"
            ),
        ),
        height=650,
        template="plotly_white",
        hovermode="x unified",
        showlegend=True,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )

    ruta_html = os.path.join(CARPETA_DRIFT, "drift_interactivo.html")
    fig.write_html(ruta_html, include_plotlyjs="cdn")
    print(f"   🌐 Gráfico interactivo guardado en {ruta_html}")


# ---------------------------------------------------------------------------
# ANÁLISIS DE DRIFT — CANCHA (CERRAMIENTO)
# ---------------------------------------------------------------------------

def analizar_drift_cancha():
    """Analiza el drift entre celulares en la prueba de cancha (cerramiento).
    Genera: superposición de polígonos + drift temporal complementario."""
    archivo_cel1 = os.path.join(CARPETA_SALIDA, "cancha_cel_1_limpio.csv")
    archivo_cel2 = os.path.join(CARPETA_SALIDA, "cancha_cel_2_limpio.csv")

    if not os.path.exists(archivo_cel1) or not os.path.exists(archivo_cel2):
        print("⚠️  No se encontraron ambos CSVs de cancha. Saltando análisis de cancha.")
        return

    os.makedirs(CARPETA_DRIFT, exist_ok=True)

    df1 = pd.read_csv(archivo_cel1)
    df2 = pd.read_csv(archivo_cel2)

    # --- Emparejar por timestamp ---
    merged = pd.merge(
        df1[["UnixTimeMillis", "LatitudeDegrees", "LongitudeDegrees", "AltitudeMeters"]],
        df2[["UnixTimeMillis", "LatitudeDegrees", "LongitudeDegrees", "AltitudeMeters"]],
        on="UnixTimeMillis",
        suffixes=("_cel1", "_cel2"),
    )

    if merged.empty:
        print("⚠️  No hay timestamps coincidentes en cancha. Saltando.")
        return

    merged["distancia_m"] = _haversine_vectorizado(
        merged["LatitudeDegrees_cel1"].values,
        merged["LongitudeDegrees_cel1"].values,
        merged["LatitudeDegrees_cel2"].values,
        merged["LongitudeDegrees_cel2"].values,
    )
    t0 = merged["UnixTimeMillis"].iloc[0]
    merged["tiempo_s"] = (merged["UnixTimeMillis"] - t0) / 1000.0

    stats = {
        "puntos_sincronizados": len(merged),
        "distancia_media_m": round(float(merged["distancia_m"].mean()), 3),
        "distancia_mediana_m": round(float(merged["distancia_m"].median()), 3),
        "distancia_max_m": round(float(merged["distancia_m"].max()), 3),
        "distancia_min_m": round(float(merged["distancia_m"].min()), 3),
        "desviacion_std_m": round(float(merged["distancia_m"].std()), 3),
    }

    with open(os.path.join(CARPETA_DRIFT, "cancha_drift_stats.json"), "w", encoding="utf-8") as f:
        json.dump(stats, f, indent=2, ensure_ascii=False)

    print(f"\n📊 ANÁLISIS DE DRIFT — CANCHA (cel_1 vs cel_2)")
    print(f"   Puntos sincronizados: {stats['puntos_sincronizados']}")
    print(f"   Distancia media:      {stats['distancia_media_m']:.2f} m")
    print(f"   Distancia máxima:     {stats['distancia_max_m']:.2f} m")
    print(f"   Distancia mínima:     {stats['distancia_min_m']:.2f} m")

    # --- 1. Superposición de polígonos (matplotlib) ---
    _cancha_superposicion_estatica(df1, df2, stats)

    # --- 2. Superposición interactiva (plotly) ---
    _cancha_superposicion_interactiva(df1, df2, stats)

    # --- 3. Drift temporal complementario (matplotlib) ---
    _cancha_drift_temporal(merged, stats)


def _cancha_superposicion_estatica(df1, df2, stats):
    """Scatter plot 2D con los polígonos de cancha de ambos celulares superpuestos."""
    fig, ax = plt.subplots(figsize=(10, 8))

    lat1, lon1 = df1["LatitudeDegrees"].values, df1["LongitudeDegrees"].values
    lat2, lon2 = df2["LatitudeDegrees"].values, df2["LongitudeDegrees"].values

    # Dibujar polígonos (cerrar la figura conectando último con primero)
    ax.plot(np.append(lon1, lon1[0]), np.append(lat1, lat1[0]),
            color=COLORES["cel_1"]["hex"], linewidth=1.5, alpha=0.8,
            label="Cel 1 — HONOR ELI-NX9", zorder=2)
    ax.scatter(lon1, lat1, color=COLORES["cel_1"]["hex"], s=12, alpha=0.5, zorder=3)

    ax.plot(np.append(lon2, lon2[0]), np.append(lat2, lat2[0]),
            color=COLORES["cel_2"]["hex"], linewidth=1.5, alpha=0.8,
            label="Cel 2 — OPPO CPH3669", zorder=2)
    ax.scatter(lon2, lat2, color=COLORES["cel_2"]["hex"], s=12, alpha=0.5, zorder=3)

    # Marcadores de inicio y fin
    for lon, lat, color, nombre in [
        (lon1[0], lat1[0], COLORES["cel_1"]["hex"], "Inicio Cel 1"),
        (lon1[-1], lat1[-1], COLORES["cel_1"]["hex"], "Fin Cel 1"),
        (lon2[0], lat2[0], COLORES["cel_2"]["hex"], "Inicio Cel 2"),
        (lon2[-1], lat2[-1], COLORES["cel_2"]["hex"], "Fin Cel 2"),
    ]:
        marker = "o" if "Inicio" in nombre else "s"
        ax.scatter(lon, lat, color=color, s=80, marker=marker, edgecolors="black",
                   linewidths=1.2, zorder=4)

    # Líneas de conexión entre puntos simultáneos (muestrear para no saturar)
    paso = max(1, len(df1) // 15)
    for i in range(0, min(len(df1), len(df2)), paso):
        ax.plot([lon1[i], lon2[i]], [lat1[i], lat2[i]],
                color="gray", linewidth=0.5, alpha=0.4, zorder=1)

    ax.set_xlabel("Longitud (°)", fontsize=11)
    ax.set_ylabel("Latitud (°)", fontsize=11)
    ax.set_title("Superposición de cerramientos — Cancha\nHONOR ELI-NX9 vs OPPO CPH3669",
                 fontsize=13, fontweight="bold")
    ax.legend(loc="upper left", fontsize=9)
    ax.grid(True, alpha=0.3)
    ax.set_aspect("equal")

    # Caja de estadísticas
    textstr = (
        f"Drift medio: {stats['distancia_media_m']:.2f} m\n"
        f"Drift máx: {stats['distancia_max_m']:.2f} m\n"
        f"Drift mín: {stats['distancia_min_m']:.2f} m"
    )
    props = dict(boxstyle="round", facecolor="wheat", alpha=0.8)
    ax.text(0.98, 0.02, textstr, transform=ax.transAxes, fontsize=9,
            verticalalignment="bottom", horizontalalignment="right", bbox=props)

    # Formatear ejes para mostrar más decimales
    ax.xaxis.set_major_formatter(ticker.FormatStrFormatter("%.5f"))
    ax.yaxis.set_major_formatter(ticker.FormatStrFormatter("%.6f"))
    plt.xticks(rotation=30)

    plt.tight_layout()
    ruta_png = os.path.join(CARPETA_DRIFT, "cancha_superposicion.png")
    fig.savefig(ruta_png, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"   📈 Superposición de cancha guardada en {ruta_png}")


def _cancha_superposicion_interactiva(df1, df2, stats):
    """Gráfico interactivo Plotly con los polígonos de cancha superpuestos."""
    fig = go.Figure()

    lat1, lon1 = df1["LatitudeDegrees"].values, df1["LongitudeDegrees"].values
    lat2, lon2 = df2["LatitudeDegrees"].values, df2["LongitudeDegrees"].values

    # Cerrar polígonos
    lat1_c, lon1_c = np.append(lat1, lat1[0]), np.append(lon1, lon1[0])
    lat2_c, lon2_c = np.append(lat2, lat2[0]), np.append(lon2, lon2[0])

    # Polígono Cel 1
    fig.add_trace(go.Scatter(
        x=lon1_c, y=lat1_c, mode="lines+markers",
        line=dict(color=COLORES["cel_1"]["hex"], width=2),
        marker=dict(size=4, opacity=0.5),
        name="Cel 1 — HONOR ELI-NX9",
        hovertext=[f"Cel 1 — Punto {i}<br>Lat: {la:.7f}°<br>Lon: {lo:.7f}°"
                   for i, (la, lo) in enumerate(zip(lat1_c, lon1_c))],
        hoverinfo="text",
    ))

    # Polígono Cel 2
    fig.add_trace(go.Scatter(
        x=lon2_c, y=lat2_c, mode="lines+markers",
        line=dict(color=COLORES["cel_2"]["hex"], width=2),
        marker=dict(size=4, opacity=0.5),
        name="Cel 2 — OPPO CPH3669",
        hovertext=[f"Cel 2 — Punto {i}<br>Lat: {la:.7f}°<br>Lon: {lo:.7f}°"
                   for i, (la, lo) in enumerate(zip(lat2_c, lon2_c))],
        hoverinfo="text",
    ))

    # Marcadores de inicio/fin
    for lon, lat, color, nombre in [
        (lon1[0], lat1[0], COLORES["cel_1"]["hex"], "Inicio Cel 1"),
        (lon1[-1], lat1[-1], COLORES["cel_1"]["hex"], "Fin Cel 1"),
        (lon2[0], lat2[0], COLORES["cel_2"]["hex"], "Inicio Cel 2"),
        (lon2[-1], lat2[-1], COLORES["cel_2"]["hex"], "Fin Cel 2"),
    ]:
        symbol = "circle" if "Inicio" in nombre else "square"
        fig.add_trace(go.Scatter(
            x=[lon], y=[lat], mode="markers",
            marker=dict(size=12, color=color, symbol=symbol,
                        line=dict(width=2, color="black")),
            name=nombre, hovertext=f"{nombre}<br>Lat: {lat:.7f}°<br>Lon: {lon:.7f}°",
            hoverinfo="text",
        ))

    fig.update_layout(
        title=dict(text=(
            "<b>Superposición de cerramientos — Cancha</b><br>"
            f"<sup>HONOR vs OPPO | Drift medio: {stats['distancia_media_m']:.2f} m | "
            f"Máx: {stats['distancia_max_m']:.2f} m</sup>"
        )),
        xaxis_title="Longitud (°)",
        yaxis_title="Latitud (°)",
        height=650,
        template="plotly_white",
        yaxis=dict(scaleanchor="x", scaleratio=1),
        showlegend=True,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )

    ruta_html = os.path.join(CARPETA_DRIFT, "cancha_superposicion.html")
    fig.write_html(ruta_html, include_plotlyjs="cdn")
    print(f"   🌐 Superposición interactiva guardada en {ruta_html}")


def _cancha_drift_temporal(merged, stats):
    """Gráfico complementario: drift temporal de la cancha."""
    fig, ax = plt.subplots(figsize=(10, 4))

    tiempo = merged["tiempo_s"].values
    distancia = merged["distancia_m"].values

    ax.fill_between(tiempo, distancia, alpha=0.25, color="#2196F3")
    ax.plot(tiempo, distancia, linewidth=0.9, color="#1565C0",
            label="Distancia entre celulares")
    ax.axhline(stats["distancia_media_m"], color="#FF9800", linestyle="--",
               linewidth=1.2, label=f"Media: {stats['distancia_media_m']:.2f} m")

    ax.set_ylabel("Distancia (m)", fontsize=11)
    ax.set_xlabel("Tiempo transcurrido (s)", fontsize=11)
    ax.set_title("Drift temporal — Cancha (cerramiento)\nHONOR ELI-NX9 vs OPPO CPH3669",
                 fontsize=12, fontweight="bold")
    ax.legend(loc="upper right", fontsize=9)
    ax.grid(True, alpha=0.3)
    ax.set_ylim(bottom=0)

    plt.tight_layout()
    ruta_png = os.path.join(CARPETA_DRIFT, "cancha_drift_temporal.png")
    fig.savefig(ruta_png, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"   📈 Drift temporal cancha guardado en {ruta_png}")


if __name__ == "__main__":
    procesar_todo()