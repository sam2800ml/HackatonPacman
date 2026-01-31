# 🔬 Análisis de Anomalías en Consumo Energético - Laboratorios UPTC

## 📋 Descripción del Proyecto

Este proyecto implementa un sistema de detección de anomalías en el consumo energético de laboratorios de la Universidad Pedagógica y Tecnológica de Colombia (UPTC), con el objetivo de identificar oportunidades de ahorro energético.

### Características Principales

- ✅ **Análisis por sede** (Chiquinquirá, Duitama, Sogamoso, Tunja)
- ✅ **Modelo predictivo basado en LightGBM** con 18 variables temporales
- ✅ **Detección automática de anomalías** con margen de seguridad del 30%
- ✅ **Análisis de componentes temporales y cíclicos**
- ✅ **Recomendaciones priorizadas** para ahorro energético
- ✅ **Visualizaciones interactivas** y reportes ejecutivos

---

## 📁 Estructura de Archivos

### Scripts de Análisis

```
📄 analisis_anomalias_completo.py
   - Script principal que realiza todo el análisis
   - Entrena modelos predictivos por sede
   - Detecta anomalías y genera recomendaciones
   - Exporta resultados en CSV

📄 generar_visualizaciones.py
   - Genera 5 tipos de visualizaciones
   - Crea gráficos PNG de alta resolución
   - Utiliza los resultados del análisis principal
```

### Archivos de Datos Generados

```
📊 anomalias_detalladas_YYYYMMDD_HHMMSS.csv
   - Base de datos completa de todas las anomalías detectadas
   - Incluye: fecha, hora, sede, consumo real, predicción, desviación, ahorro potencial
   - Campos: 20 columnas con información detallada

📊 recomendaciones_ahorro_completo_YYYYMMDD_HHMMSS.csv
   - Recomendaciones priorizadas por sede y contexto
   - Incluye: sede, contexto, recomendación, ahorro potencial, prioridad
   - Ordenado por impacto (de mayor a menor ahorro)

📊 resumen_sedes_YYYYMMDD_HHMMSS.csv
   - Estadísticas agregadas por sede
   - Incluye: cantidad de anomalías, ahorro total, promedio, mediana, máximo

📊 metricas_modelos_YYYYMMDD_HHMMSS.csv
   - Métricas de rendimiento de cada modelo predictivo
   - Incluye: MAE, RMSE, R², MAPE por sede
```

### Visualizaciones

```
🖼️ viz_distribucion_sedes.png
   - Histogramas de distribución de consumo por sede
   - Marca anomalías en color rojo
   - Muestra estadísticas clave

🖼️ viz_patrones_temporales.png
   - 4 gráficos de patrones: hora, día, mes, contexto
   - Ahorro potencial por categoría temporal
   - Comparación entre sedes

🖼️ viz_series_temporales.png
   - Series temporales de últimos 90 días
   - Consumo real vs predicciones
   - Anomalías marcadas con X roja

🖼️ viz_recomendaciones.png
   - Gráficos de barras por sede
   - Recomendaciones coloreadas por prioridad
   - Ahorro potencial por contexto

🖼️ viz_heatmap_anomalias.png
   - Heatmaps de anomalías (hora vs día)
   - Identifica patrones de consumo anómalo
   - Un heatmap por sede
```

### Documentación

```
📄 REPORTE_EJECUTIVO_ANOMALIAS.md
   - Reporte completo para dirección
   - Resumen ejecutivo con métricas clave
   - Análisis detallado por sede
   - Recomendaciones priorizadas
   - Plan de acción sugerido
```

---

## 🚀 Cómo Usar

### Requisitos Previos

```bash
pip install pandas numpy matplotlib seaborn scikit-learn lightgbm statsmodels
```

### Ejecución del Análisis Completo

#### 1. Análisis Principal

```bash
python analisis_anomalias_completo.py
```

**Salida esperada:**
- 4 archivos CSV con resultados
- Análisis impreso en consola
- Tiempo estimado: 2-3 minutos

#### 2. Generación de Visualizaciones

```bash
python generar_visualizaciones.py
```

**Salida esperada:**
- 5 archivos PNG de alta resolución
- Tiempo estimado: 30-60 segundos

### Uso de Archivos Generados

#### Para Análisis Técnico

```python
import pandas as pd

# Cargar anomalías detectadas
df_anomalias = pd.read_csv('anomalias_detalladas_20260131_135114.csv')

# Filtrar por sede
anomalias_duitama = df_anomalias[df_anomalias['sede'] == 'Duitama']

# Top 10 anomalías con mayor ahorro
top_10 = df_anomalias.nlargest(10, 'ahorro_potencial_kwh')
print(top_10[['sede', 'timestamp', 'energia_laboratorios_kwh', 'ahorro_potencial_kwh']])

# Estadísticas por contexto
stats_contexto = df_anomalias.groupby('contexto')['ahorro_potencial_kwh'].agg(['count', 'sum', 'mean'])
print(stats_contexto)
```

#### Para Reportes Ejecutivos

```python
# Cargar recomendaciones
df_rec = pd.read_csv('recomendaciones_ahorro_completo_20260131_135114.csv')

# Filtrar recomendaciones de prioridad ALTA
prioridad_alta = df_rec[df_rec['prioridad'] == 'ALTA']
print(prioridad_alta)

# Calcular impacto total por sede
impacto_sede = df_rec.groupby('sede')['ahorro_potencial_kwh'].sum().sort_values(ascending=False)
print(impacto_sede)
```

---

## 📊 Entendiendo los Resultados

### Interpretación de Anomalías

**Campos Clave en `anomalias_detalladas_*.csv`:**

| Campo | Descripción | Cómo Interpretarlo |
|-------|-------------|-------------------|
| `energia_laboratorios_kwh` | Consumo real medido | Valor observado |
| `prediccion_kwh` | Consumo esperado según modelo | Lo que debería haber sido |
| `desviacion_kwh` | Diferencia (real - predicción) | Exceso de consumo |
| `desviacion_pct` | Desviación porcentual | % de exceso |
| `ahorro_potencial_kwh` | Ahorro si se corrige | Oportunidad de mejora |
| `contexto` | Clasificación temporal | Cuándo ocurrió |

**Ejemplo:**

```
sede: Duitama
timestamp: 2025-04-14 09:00:00
energia_laboratorios_kwh: 39.00
prediccion_kwh: 8.94
desviacion_kwh: 30.06
desviacion_pct: +335%
ahorro_potencial_kwh: 27.37
contexto: Horario_Normal
```

**Interpretación:** En horario normal (9am), el laboratorio de Duitama consumió 39 kWh cuando normalmente consume ~9 kWh. Esto representa un exceso de 30 kWh (+335%). Si se identifica y corrige la causa, se podrían ahorrar 27.37 kWh.

### Interpretación de Recomendaciones

**Campos en `recomendaciones_ahorro_completo_*.csv`:**

| Prioridad | Significado | Acción |
|-----------|-------------|--------|
| ALTA | >30% del ahorro potencial | Implementar de inmediato |
| MEDIA | 15-30% del ahorro potencial | Implementar en corto plazo |
| BAJA | <15% del ahorro potencial | Considerar en mediano plazo |

---

## 🎯 Casos de Uso

### Caso 1: Identificar Anomalías Críticas

**Objetivo:** Encontrar los 20 casos más urgentes de revisar.

```python
import pandas as pd

df = pd.read_csv('anomalias_detalladas_20260131_135114.csv')
df['timestamp'] = pd.to_datetime(df['timestamp'])

# Top 20 por ahorro potencial
top_20 = df.nlargest(20, 'ahorro_potencial_kwh')

# Exportar para revisión
top_20.to_excel('casos_criticos_revisar.xlsx', index=False)
print(f"Se encontraron {len(top_20)} casos críticos")
print(f"Ahorro potencial: {top_20['ahorro_potencial_kwh'].sum():.2f} kWh")
```

### Caso 2: Análisis por Sede Específica

**Objetivo:** Generar reporte solo para Duitama.

```python
# Filtrar solo Duitama
df_duitama = df[df['sede'] == 'Duitama'].copy()

# Estadísticas
print(f"Total anomalías: {len(df_duitama)}")
print(f"Ahorro total: {df_duitama['ahorro_potencial_kwh'].sum():.2f} kWh")

# Distribución por contexto
print("\nDistribución por contexto:")
print(df_duitama.groupby('contexto')['ahorro_potencial_kwh'].agg(['count', 'sum']))

# Patrones horarios
print("\nTop 5 horas con más anomalías:")
print(df_duitama.groupby('hora')['ahorro_potencial_kwh'].sum().nlargest(5))
```

### Caso 3: Monitoreo Mensual

**Objetivo:** Comparar anomalías mes a mes.

```python
# Agregar columna de mes
df['mes_año'] = df['timestamp'].dt.to_period('M')

# Tendencia mensual
tendencia = df.groupby('mes_año').agg({
    'ahorro_potencial_kwh': ['count', 'sum', 'mean']
})

# Graficar
import matplotlib.pyplot as plt

tendencia['ahorro_potencial_kwh']['sum'].plot(kind='line', figsize=(12, 6))
plt.title('Tendencia de Ahorro Potencial por Mes')
plt.ylabel('Ahorro Potencial (kWh)')
plt.xlabel('Mes')
plt.grid(True)
plt.savefig('tendencia_mensual.png', dpi=150)
```

### Caso 4: Calcular ROI de Intervenciones

**Objetivo:** Estimar retorno de inversión de medidas correctivas.

```python
# Parámetros
COSTO_KWH = 500  # COP/kWh
COSTO_SENSOR = 200000  # COP por sensor
COSTO_CAPACITACION = 500000  # COP por sede

# Cargar recomendaciones
df_rec = pd.read_csv('recomendaciones_ahorro_completo_20260131_135114.csv')

# Calcular ahorro económico anual por sede
ahorro_por_sede = df_rec.groupby('sede')['ahorro_potencial_kwh'].sum()
ahorro_economico = ahorro_por_sede * COSTO_KWH

print("Ahorro Económico Anual por Sede:")
print(ahorro_economico)

# Calcular ROI simple
costo_total_implementacion = (4 * COSTO_SENSOR) + (4 * COSTO_CAPACITACION)
ahorro_total_anual = ahorro_economico.sum()
roi_meses = costo_total_implementacion / (ahorro_total_anual / 12)

print(f"\nCosto implementación: ${costo_total_implementacion:,.0f} COP")
print(f"Ahorro anual: ${ahorro_total_anual:,.0f} COP")
print(f"Retorno de inversión: {roi_meses:.1f} meses")
```

---

## 📈 Métricas del Modelo

### Rendimiento por Sede

| Sede | R² Score | MAPE | MAE (kWh) | RMSE (kWh) |
|------|----------|------|-----------|------------|
| Chiquinquirá | 0.881 | 7.10% | 0.077 | 0.182 |
| Duitama | 0.808 | 7.17% | 0.383 | 0.966 |
| Sogamoso | 0.807 | 6.96% | 0.408 | 1.055 |
| Tunja | 0.752 | 6.96% | 0.173 | 0.508 |

**Interpretación:**
- **R² = 0.812** → El modelo explica el 81.2% de la variabilidad en el consumo
- **MAPE = 7.05%** → Error promedio del 7%, excelente para este tipo de análisis
- **MAE = 0.26 kWh** → Error absoluto medio bajo
- Los modelos son confiables para detección de anomalías

### Variables Más Importantes

**Top 5 globales:**
1. **hora** (24-28% de importancia)
2. **mes** (15-18% de importancia)
3. **dia_semana** (13-17% de importancia)
4. **hora_cos/sin** (12-15% de importancia)
5. **año** (10-13% de importancia)

---

## 🔧 Personalización

### Ajustar Margen de Seguridad

Editar en `analisis_anomalias_completo.py`:

```python
# Línea ~150
MARGEN_SEGURIDAD_PCT = 30  # Cambiar este valor

# Valores sugeridos:
# 20% - Más sensible, detecta más anomalías (puede incluir falsos positivos)
# 30% - Balance recomendado
# 40% - Menos sensible, solo anomalías muy extremas
```

### Modificar Periodo de Análisis

```python
# Filtrar solo últimos 12 meses
df = df[df['timestamp'] >= '2024-11-01']

# O filtrar un semestre específico
df = df[(df['timestamp'] >= '2025-02-01') & (df['timestamp'] <= '2025-06-30')]
```

### Agregar Nuevas Variables

```python
# En la sección de preparación de variables
features.append('nueva_variable')

# Ejemplo: agregar temperatura
if 'temperatura_exterior_c' in df.columns:
    df['temperatura_exterior_c'] = df['temperatura_exterior_c'].fillna(df['temperatura_exterior_c'].mean())
    features.append('temperatura_exterior_c')
```

---

## ❓ Preguntas Frecuentes

### ¿Cada cuánto debo ejecutar el análisis?

**Recomendado:** Mensualmente para monitoreo continuo.

- **Análisis Completo:** Una vez al mes
- **Monitoreo Rápido:** Semanalmente (solo nuevas anomalías)
- **Re-entrenamiento del Modelo:** Cada 6 meses

### ¿Cómo sé si una anomalía es real o un falso positivo?

**Validar con:**
1. Revisar si hay eventos especiales ese día (talleres, proyectos)
2. Consultar con el responsable del laboratorio
3. Verificar si el consumo se mantuvo alto por varias horas consecutivas
4. Comparar con días similares

**Indicadores de anomalía real:**
- Consumo alto en horario nocturno sin justificación
- Consumo alto en festivos/fines de semana
- Patrón repetitivo en misma hora/día

### ¿Puedo usar este análisis para otros espacios?

**Sí**, el código es adaptable para:
- Comedores
- Salones de clase
- Auditorios
- Oficinas

**Cambios necesarios:**
```python
# Cambiar la columna objetivo
y = df_sede['energia_comedores_kwh']  # En vez de laboratorios
```

### ¿Qué hago si el modelo tiene bajo rendimiento?

**Posibles soluciones:**
1. Aumentar datos de entrenamiento (más meses de historia)
2. Agregar más variables (temperatura, ocupación)
3. Ajustar parámetros del modelo (learning_rate, num_leaves)
4. Revisar calidad de datos (valores faltantes, outliers extremos)

---

## 🔄 Mantenimiento

### Actualización de Datos

```bash
# 1. Colocar nuevo archivo CSV en la carpeta
# 2. Actualizar ruta en el script
# 3. Ejecutar análisis

python analisis_anomalias_completo.py
python generar_visualizaciones.py
```

### Versionado de Resultados

Los archivos se generan con timestamp automático:
```
anomalias_detalladas_20260131_135114.csv
                      YYYYMMDD_HHMMSS
```

Esto permite mantener histórico de análisis para comparación.

---

## 📞 Soporte

### Contacto Técnico

Para dudas técnicas sobre el código:
- Revisar comentarios en el código fuente
- Consultar documentación de librerías: [LightGBM](https://lightgbm.readthedocs.io/), [Pandas](https://pandas.pydata.org/)

### Reporte de Issues

Si encuentra errores o tiene sugerencias:
1. Documentar el error (mensaje, contexto)
2. Incluir versión de Python y librerías
3. Compartir muestra de datos (si es posible)

---

## 📚 Referencias

### Metodología
- Detección de Anomalías con Machine Learning
- Análisis de Series Temporales
- Gradient Boosting para Predicción

### Librerías Utilizadas
- **LightGBM:** Modelo predictivo
- **Pandas:** Manipulación de datos
- **Matplotlib/Seaborn:** Visualización
- **Statsmodels:** Descomposición estacional

---

## ✅ Checklist de Entregables

- [x] Script de análisis completo
- [x] Script de visualizaciones
- [x] Archivo de anomalías detalladas (CSV)
- [x] Archivo de recomendaciones (CSV)
- [x] Resumen por sede (CSV)
- [x] Métricas de modelos (CSV)
- [x] 5 visualizaciones (PNG)
- [x] Reporte ejecutivo (MD)
- [x] Documentación de uso (este archivo)

---

**Última actualización:** 31 de Enero de 2026
**Versión:** 1.0
**Autor:** Sistema de Análisis UPTC

---

*Para más información, consultar el REPORTE_EJECUTIVO_ANOMALIAS.md*
