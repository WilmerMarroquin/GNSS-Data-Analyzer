# Análisis Comparativo de Capturas GNSS
## Celular 1 vs Celular 2

**Fecha de análisis:** Febrero 2026  
**Metodología:** Capturas simultáneas con ambos dispositivos lado a lado

---

## 1. Especificaciones de los Dispositivos

| Característica | Celular 1 | Celular 2 |
|---------------|-----------|-----------|
| **Marca** | HONOR | OPPO |
| **Modelo** | ELI-NX9 | CPH3669 |
| **Versión Android** | 15 | 15 |
| **GNSS Hardware** | aidl-impl | aidl-impl |
| **App de captura** | GPSLogger v3.1.1.2 | GPSLogger v3.1.1.2 |

---

## 2. Resumen de Capturas

### 2.1 Prueba de Ruta (Trayecto lineal)

| Métrica | Celular 1 (HONOR) | Celular 2 (OPPO) | Diferencia |
|---------|-------------------|------------------|------------|
| **Puntos capturados** | 875 | 876 | 1 punto |
| **Distancia total** | 961.24 m | 1014.25 m | **53.01 m (5.5%)** |
| **Tiempo de captura** | ~875 seg | ~876 seg | ~1 seg |
| **Frecuencia de muestreo** | 1 Hz | 1 Hz | Igual |

### 2.2 Prueba de Cancha (Cerramiento/Polígono)

| Métrica | Celular 1 (HONOR) | Celular 2 (OPPO) | Diferencia |
|---------|-------------------|------------------|------------|
| **Puntos capturados** | 128 | 128 | 0 puntos |
| **Distancia total** | 99.80 m | 104.00 m | **4.20 m (4.2%)** |
| **Perímetro recorrido** | ~100 m | ~104 m | ~4 m |

---

## 3. Análisis de Precisión

### 3.1 Precisión Horizontal (AccuracyMeters)

| Dispositivo | Valor Reportado | Interpretación |
|-------------|-----------------|----------------|
| Celular 1 (HONOR) | **3.79 m** (constante) | Precisión estable |
| Celular 2 (OPPO) | **3.79 m** (constante) | Precisión estable |

> Ambos dispositivos reportan el mismo valor de precisión horizontal (3.7900925 m), lo que indica que utilizan un algoritmo similar de estimación de error o comparten componentes GNSS con calibración similar.

### 3.2 Precisión Vertical (VerticalAccuracyMeters)

| Dispositivo | Valor | Variación |
|-------------|-------|-----------|
| Celular 1 (HONOR) | **2.5 m** | Constante |
| Celular 2 (OPPO) | **2.5 - 2.97 m** | Variable |

> El OPPO muestra mayor variabilidad en la precisión vertical, sugiriendo menor estabilidad en la solución de altitud.

---

## 4. Análisis de Error de Cierre (Cancha)

La prueba de cancha debería formar un polígono cerrado. El **error de cierre** se calcula como la distancia entre el primer y último punto capturado.

### Coordenadas de Inicio y Fin

| Dispositivo | Punto Inicial | Punto Final |
|-------------|--------------|-------------|
| **Cel 1** | (4.7287565°, -74.2766661°) | (4.7287707°, -74.2766792°) |
| **Cel 2** | (4.7287631°, -74.2766634°) | (4.7287830°, -74.2766740°) |

### Error de Cierre Calculado

| Dispositivo | Distancia Inicio-Fin | Error Relativo |
|-------------|---------------------|----------------|
| **Celular 1 (HONOR)** | **~2.15 m** | 2.15% del perímetro |
| **Celular 2 (OPPO)** | **~2.47 m** | 2.38% del perímetro |

**Ganador:** El **HONOR (Cel 1)** presenta menor error de cierre, indicando mejor precisión en la determinación de posición absoluta.

---

## 5. Análisis de Altitud

### Valores de Altitud (msnm)

| Prueba | Celular 1 (HONOR) | Celular 2 (OPPO) |
|--------|-------------------|------------------|
| **Ruta - Inicial** | 2578.3 m | 2573.4 m |
| **Ruta - Promedio** | ~2577 m | ~2576 m |
| **Cancha - Inicial** | 2579.1 m | 2578.0 m |
| **Cancha - Promedio** | ~2578 m | ~2576 m |

> Diferencia promedio en altitud: **~2 metros**. El HONOR reporta altitudes ligeramente mayores de forma consistente.

---

## 6. Análisis de Drift GPS

### Posición Inicial Simultánea (Mismo timestamp: 1770500038000)

| Dispositivo | Latitud | Longitud |
|-------------|---------|----------|
| **Cel 1** | 4.7292934100° | -74.2769389800° |
| **Cel 2** | 4.7292647200° | -74.2769198400° |

### Análisis Temporal del Drift (875 puntos sincronizados)

Se emparejaron los registros de ambos celulares segundo a segundo por `UnixTimeMillis` y se calculó la distancia Haversine entre cada par de posiciones simultáneas.

| Métrica | Valor |
|---------|-------|
| **Distancia media** | 3.58 m |
| **Distancia mediana** | 3.06 m |
| **Distancia máxima** | 13.39 m |
| **Distancia mínima** | 0.05 m |
| **Desviación estándar** | 2.12 m |
| **% tiempo > 3 m** | 51.2% |
| **% tiempo > 5 m** | 19.5% |
| **Δ Altitud media** | 4.42 m |

> La distancia media de **3.58 m** entre dispositivos que caminaban juntos (~1 m de separación real) evidencia la limitación inherente del GNSS de consumo. El drift es variable: alcanza mínimos de ~5 cm cuando ambos chips convergen, pero picos de hasta **13.39 m** en segmentos de la ruta.

> Los gráficos detallados (estático e interactivo) se generan en la carpeta `drift/`.

### Análisis de Drift — Cancha (cerramiento)

Se aplicó el mismo emparejamiento por timestamp a los datos de cancha (127 puntos comunes). La cancha aporta un contexto diferente: un recorrido corto y cerrado que permite evaluar la discrepancia en la *forma* del polígono dibujado por cada celular.

| Métrica | Valor |
|---------|-------|
| **Puntos sincronizados** | 127 |
| **Distancia media** | 1.88 m |
| **Distancia mediana** | 1.85 m |
| **Distancia máxima** | 5.46 m |
| **Distancia mínima** | 0.20 m |
| **Desviación estándar** | 1.17 m |

> El drift en cancha es **menor** que en ruta (media 1.88 m vs 3.58 m), probablemente por la menor duración de la prueba y la proximidad de los puntos. La gráfica de superposición de polígonos muestra visualmente cómo cada celular "dibuja" la estructura de forma ligeramente distinta. Ver `drift/cancha_superposicion.png` y `drift/cancha_superposicion.html`.

---

## 7. Análisis de Velocidad

### Velocidad durante movimiento (SpeedMps)

| Métrica | Celular 1 (HONOR) | Celular 2 (OPPO) |
|---------|-------------------|------------------|
| **Vel. promedio en movimiento** | ~1.0 m/s | ~1.0 m/s |
| **Vel. máxima registrada** | ~2.6 m/s | ~1.4 m/s |
| **Vel. en reposo** | 0.0 m/s | 0.0 m/s |

> La velocidad promedio de ~1 m/s (3.6 km/h) corresponde a un ritmo de caminata normal, validando la consistencia de los datos.

---

## 8. Resumen Comparativo

| Aspecto | Ganador | Observaciones |
|---------|---------|---------------|
| **Precisión horizontal** | Empate | Ambos: 3.79 m |
| **Precisión vertical** | HONOR | Más estable (constante 2.5m) |
| **Error de cierre** | HONOR | 2.15m vs 2.47m |
| **Distancia más conservadora** | HONOR | 961m vs 1014m |
| **Estabilidad de posición** | HONOR | Menor drift |
| **Cantidad de puntos** | OPPO | 1 punto más |

---

## 9. Conclusiones

### 9.1 Hallazgos Principales

1. **Diferencia sistemática en distancias:** El OPPO (Cel 2) reporta consistentemente distancias ~5% mayores que el HONOR, tanto en ruta como en cancha. Esto puede deberse a:
   - Mayor "ruido" GPS que genera trayectorias más erráticas
   - Diferencias en el filtrado de señal del chipset

2. **Precisión reportada idéntica:** Ambos dispositivos reportan 3.79m de precisión horizontal, lo que sugiere valores derivados del mismo algoritmo de Android más que mediciones independientes.

3. **Error de cierre aceptable:** Ambos dispositivos logran un error de cierre menor al 3%, lo cual es razonable para GPS de consumo.

4. **Drift entre dispositivos:** El drift medio en ruta es de **3.58 m** y en cancha de **1.88 m**, demostrando que el GPS de smartphones no es adecuado para aplicaciones que requieran precisión submétrica.

### 9.2 Recomendaciones

- Para **levantamientos topográficos precisos**, ninguno de estos dispositivos es adecuado sin corrección diferencial (DGPS/RTK).
- Para **tracking y navegación casual**, ambos dispositivos son funcionales.
- El **HONOR ELI-NX9** muestra un comportamiento ligeramente más estable y conservador en sus mediciones.
- Para mejorar la precisión, se recomienda usar aplicaciones que permitan promediado de posición en puntos estáticos.

---

## 10. Datos Técnicos de Referencia

### Colores en visualización
- **Celular 1 (HONOR):** 🔴 Rojo
- **Celular 2 (OPPO):** 🟢 Verde

### Archivos generados
| Archivo | Descripción |
|---------|-------------|
| `rutas_GNSS.kml` | KML con rutas de ambos celulares |
| `cancha_GNSS.kml` | KML con cerramientos de cancha |
| `mapa_interactivo_GNSS.html` | Mapa web con todas las trayectorias |
| `datos_limpios/*.csv` | CSVs procesados para análisis |
| `drift/drift_temporal.png` | Drift temporal de ruta (estático) |
| `drift/drift_interactivo.html` | Drift temporal de ruta (interactivo) |
| `drift/drift_data.csv` | Datos tabulados del drift de ruta |
| `drift/drift_stats.json` | Estadísticas de drift de ruta |
| `drift/cancha_superposicion.png` | Superposición de polígonos de cancha (estático) |
| `drift/cancha_superposicion.html` | Superposición de polígonos de cancha (interactivo) |
| `drift/cancha_drift_temporal.png` | Drift temporal de cancha (complementario) |
| `drift/cancha_drift_stats.json` | Estadísticas de drift de cancha |

---

*Documento generado automáticamente como parte del análisis GNSS comparativo.*
