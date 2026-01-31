# 🔍 Detector de Anomalías con Análisis de Estacionalidad

## 📌 Problema Identificado

El análisis inicial detectó **3,308 anomalías**, pero al observar el gráfico de "Energía Anómala Acumulada por Sector" se identificó un **patrón cíclico muy marcado**. Esto indica que muchas "anomalías" podrían ser en realidad **comportamiento estacional esperado**, no verdaderas anomalías.

### Patrones Cíclicos Observados:
- Picos en ciertos meses del año (patrón anual)
- Variaciones entre semestres académicos
- Ciclos de vacaciones vs periodos lectivos
- Tendencias de largo plazo

## ✅ Solución Implementada

Se creó un **detector mejorado** que realiza:

### 1. Descomposición de Series Temporales (STL)
Separa cada serie en tres componentes:
- **Tendencia**: Comportamiento de largo plazo
- **Estacionalidad**: Patrones cíclicos recurrentes (anuales)
- **Residuos**: Variaciones no explicadas (verdaderas anomalías)

### 2. Baseline con Estacionalidad
Calcula el consumo esperado considerando:
- Mes del año
- Día de la semana (laborable/no laborable)
- Hora del día
- Componentes estacionales identificados

### 3. Filtrado Inteligente
Excluye de las anomalías:
- Patrones estacionales normales
- Transiciones de semestre (meses 1, 2, 7, 8)
- Fines de semana con baja ocupación
- Eventos esperados según calendario académico

## 📊 Resultados de la Mejora

| Métrica | Antes | Después | Mejora |
|---------|-------|---------|--------|
| **Anomalías Detectadas (ML)** | 3,308 | 2,689 | -19% |
| **Falsos Positivos Filtrados** | - | 871 | - |
| **Anomalías REALES** | 3,308 | **1,818** | **-45%** |
| **Tasa de Anomalías** | 2.46% | **1.35%** | Más realista |
| **Ahorro Potencial** | ~140,000 kWh | 19,840 kWh | Más enfocado |

### Distribución de Anomalías Reales:
1. **Consumo no laborable alto** (54.1%): 984 casos
   - Consumo alto en fines de semana/festivos
   
2. **Anomalía general** (34.7%): 630 casos
   - Desviaciones significativas sin patrón claro
   
3. **Consumo nocturno excesivo** (11.2%): 204 casos
   - Equipos encendidos durante la noche

## 🎯 Top Anomalías Reales Identificadas

Las anomalías más críticas (después del filtrado estacional):

| Fecha | Sede | Consumo | Esperado | Desviación |
|-------|------|---------|----------|------------|
| 2023-12-27 01:00 | Tunja | 12.53 kWh | 1.84 kWh | +550% |
| 2023-12-27 01:00 | Sogamoso | 29.03 kWh | 4.02 kWh | +607% |
| 2024-12-18 23:00 | Sogamoso | 28.69 kWh | 3.96 kWh | +610% |
| 2025-01-01 05:00 | Tunja | 12.60 kWh | 1.76 kWh | +583% |

> Nota: Todas ocurren en **periodo de vacaciones** a **altas horas de la noche**, indicando equipos no apagados.

## 📈 Visualizaciones Generadas

El archivo `analisis_estacionalidad.png` incluye:

1. **Serie Temporal vs Tendencia**: Muestra el comportamiento general vs la tendencia de largo plazo
2. **Componente Estacional**: El patrón cíclico anual extraído
3. **Residuos**: Variaciones no explicadas (anomalías verdaderas)
4. **Comparación ML vs Reales**: Cuántas anomalías se filtraron
5. **Distribución de Desviaciones**: Histograma mostrando el umbral de 50%

## 🔧 Metodología Técnica

### Descomposición STL
```python
STL(serie_temporal, seasonal=365, trend=None)
# seasonal=365: Estacionalidad anual (días)
```

### Características del Modelo Mejorado:
- **Features temporales cíclicas**: sin/cos de hora, día, mes, año
- **Estacionalidad anual**: Componente de 365 días
- **Tendencia temporal**: Años desde el inicio del dataset
- **Baseline contextual**: Por sede, mes, día laborable y hora
- **Umbral de desviación**: 50% sobre el baseline esperado
- **Contaminación reducida**: 2% (solo anomalías reales)

### Criterios de Filtrado:
```python
# Anomalía REAL solo si:
1. Isolation Forest la detecta (ML)
2. Desviación > 50% del baseline
3. NO es patrón estacional conocido
4. NO es transición de semestre normal
5. NO es fin de semana con baja ocupación esperada
```

## 📁 Archivos Generados

### 1. `deteccion_anomalias_con_estacionalidad.py`
Script mejorado con análisis STL y filtrado estacional

### 2. `reporte_anomalias_reales.csv`
CSV con solo las **1,818 anomalías reales** (no estacionales):
- timestamp
- sede
- energia_total_kwh
- consumo_esperado_base
- desviacion_baseline
- anomalia_score
- tipo_anomalia
- ahorro_potencial_kwh

### 3. `analisis_estacionalidad.png`
Visualizaciones completas del análisis

## 🚀 Uso del Detector Mejorado

```bash
# Ejecutar análisis
python deteccion_anomalias_con_estacionalidad.py

# Archivos de salida:
# - analisis_estacionalidad.png
# - reporte_anomalias_reales.csv
```

## 💡 Ventajas del Enfoque Mejorado

### ✅ Precisión Mejorada
- Reduce falsos positivos en **45%**
- Solo marca anomalías verdaderamente inusuales
- Respeta patrones estacionales naturales

### ✅ Interpretabilidad
- Separa tendencia de estacionalidad
- Identifica qué es "normal" en cada época del año
- Facilita la comunicación con stakeholders

### ✅ Accionabilidad
- Ahorro potencial más realista (~20,000 kWh vs 140,000 kWh)
- Priorización clara: Consumo nocturno y no laborable
- Recomendaciones específicas por tipo de anomalía

## 🎯 Recomendaciones Basadas en Resultados

### 1. Consumo No Laborable Alto (54.1% de anomalías)
**Acción**: Implementar apagado automático de sistemas HVAC y equipos no esenciales los fines de semana

**Impacto estimado**: ~10,700 kWh/año

### 2. Consumo Nocturno Excesivo (11.2% de anomalías)
**Acción**: Protocolo de apagado nocturno (22:00-06:00) en todas las sedes

**Impacto estimado**: ~2,200 kWh/año

### 3. Periodo de Vacaciones
**Observación**: Muchas anomalías top ocurren en vacaciones (diciembre-enero)

**Acción**: Auditoría especial de equipos durante periodos vacacionales

## 📊 Componentes Estacionales por Sede

| Sede | Varianza Estacional | Varianza Residuos | Ratio |
|------|---------------------|-------------------|-------|
| Duitama | 2,737 kWh² | 1,365 kWh² | 2.0 |
| Sogamoso | 2,696 kWh² | 1,384 kWh² | 1.9 |
| Tunja | 593 kWh² | 294 kWh² | 2.0 |
| Chiquinquirá | 458 kWh² | 227 kWh² | 2.0 |

> **Interpretación**: La varianza estacional es ~2x la varianza de residuos en todas las sedes, confirmando que la estacionalidad es un componente significativo que debía considerarse.

## 🔬 Validación del Método

### Antes (Sin Estacionalidad):
- 3,308 anomalías → Muchos picos estacionales marcados como anomalías
- Patrón cíclico visible en gráficas → Indica falsos positivos
- Ahorro potencial inflado

### Después (Con Estacionalidad):
- 1,818 anomalías → Solo eventos verdaderamente inusuales
- Residuos centrados en cero → Componente estacional removido
- Ahorro potencial realista y accionable

## 📝 Conclusiones

1. **El análisis de estacionalidad es crucial** para detección de anomalías en series temporales con patrones cíclicos

2. **45% de reducción en falsos positivos** al considerar componentes estacionales

3. **Las anomalías reales se concentran en**:
   - Periodo de vacaciones (diciembre-enero)
   - Horario nocturno (22:00-06:00)
   - Fines de semana sin ocupación

4. **El ahorro potencial realista** es de ~20,000 kWh, enfocado en acciones específicas y medibles

---

**Desarrollado para análisis preciso de anomalías energéticas - UPTC Boyacá**
