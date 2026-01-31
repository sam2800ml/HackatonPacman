# 🏢 Dashboard de Anomalías por Sector Energético - UPTC

Dashboard especializado para identificar qué sector (comedores, salones, laboratorios, auditorios, oficinas) genera consumos anómalos en las diferentes sedes de la UPTC.

## 🎯 Objetivo

Integrar el análisis de anomalías con el consumo histórico detallado por sectores para:
- Identificar qué sector es responsable de cada anomalía
- Cuantificar el impacto energético por sector
- Priorizar acciones de eficiencia energética por área
- Detectar patrones de consumo anómalo específicos de cada sector

## 📋 Archivos Requeridos

```
reporte_anomalias_contextual.csv          # Anomalías detectadas
consumos_uptc_hackday/
  └── consumos_uptc_imputados.csv         # Histórico de consumos con desglose por sector
```

## 🚀 Características Principales

### 🏢 Análisis por Sector

- **Distribución de Anomalías**: Cantidad y proporción de anomalías por cada sector
- **Energía Anómala por Sector**: Consumo total anómalo en cada área
- **Sector Principal**: Identifica automáticamente qué sector contribuyó más en cada anomalía
- **Resumen Estadístico**: Métricas clave por sector

### 📊 Comparativa entre Sectores

- **Heatmap Sede-Sector**: Visualiza dónde se concentran las anomalías
- **Distribución de Consumo**: Boxplots para comparar patrones entre sectores
- **Composición por Sede**: Stack bar mostrando la contribución de cada sector
- **Análisis Cruzado**: Relación entre sedes y sectores problemáticos

### 🕐 Patrones Temporales

- **Anomalías por Hora**: Identifica horarios críticos para cada sector
- **Evolución Mensual**: Tendencias de anomalías por sector
- **Consumo Promedio**: Patrones de consumo por hora del día

### 🎯 Anomalías Críticas

- **Top 20 por Sector**: Las anomalías más severas de cada área
- **Análisis Detallado**: Selecciona un sector para análisis profundo
- **Consumo Real vs Esperado**: Gráfico de dispersión con línea de referencia
- **Porcentaje de Contribución**: Cuánto del consumo total proviene del sector principal

### 📈 Tendencias

- **Evolución Temporal**: Tendencias mensuales de anomalías por sector
- **Energía Acumulada**: Consumo anómalo total por periodo
- **Comparación de Periodos**: Variación entre primer y último mes

### 📋 Datos Detallados

- **Tabla Completa**: Todas las anomalías con información sectorial
- **Descarga de Datos**: Exporta anomalías filtradas y resúmenes
- **Estadísticas Descriptivas**: Análisis estadístico completo

## 🔧 Instalación

```bash
# Las dependencias son las mismas que el dashboard anterior
pip install streamlit pandas plotly numpy

# O usando conda (para MacBook M1)
conda install -c conda-forge streamlit pandas plotly numpy -y
```

## ▶️ Ejecutar el Dashboard

```bash
cd /ruta/al/proyecto
streamlit run dashboard_anomalias_sectores.py
```

El dashboard se abrirá en `http://localhost:8501`

## 🎛️ Filtros Disponibles

### Panel Lateral

1. **Sede**: Filtra por ubicación específica o ve todas
2. **Sector Principal**: Analiza un sector específico
3. **Mes**: Selecciona un mes particular
4. **Año**: Filtra por año
5. **Contexto Académico**:
   - Incluir/excluir vacaciones
   - Incluir/excluir fines de semana
   - Incluir/excluir festivos

## 📊 Sectores Analizados

| Sector | Descripción | Variable en Dataset |
|--------|-------------|---------------------|
| **Comedor** | Comedores y cafeterías | `energia_comedor_kwh` |
| **Salones** | Salones de clase | `energia_salones_kwh` |
| **Laboratorios** | Laboratorios académicos | `energia_laboratorios_kwh` |
| **Auditorios** | Auditorios y salas de eventos | `energia_auditorios_kwh` |
| **Oficinas** | Oficinas administrativas | `energia_oficinas_kwh` |

## 💡 Casos de Uso

### 1. Identificar Sector Problemático
- Filtra por sede
- Observa el gráfico de "Distribución de Anomalías por Sector"
- Identifica el sector con más anomalías
- Analiza el heatmap para ver patrones por sede

### 2. Analizar Horarios Críticos
- Ve a la pestaña "Patrones Temporales"
- Observa "Anomalías por Hora del Día y Sector"
- Identifica horarios con picos anómalos
- Cruza con el contexto académico

### 3. Priorizar Acciones de Eficiencia
- Ve a "Anomalías Críticas"
- Selecciona cada sector
- Revisa el top 20 de anomalías
- Calcula el ahorro potencial total

### 4. Seguimiento de Mejoras
- Ve a "Tendencias"
- Observa la evolución mensual
- Compara primer vs último periodo
- Evalúa si las intervenciones están funcionando

## 🔍 Interpretación de Resultados

### Métricas Clave

- **Total Anomalías**: Cantidad de eventos anómalos en la selección
- **Energía Anómala**: Total de kWh consumidos de forma anómala
- **Sector Más Crítico**: Sector con mayor cantidad de anomalías
- **Ahorro Potencial**: Energía que se podría ahorrar
- **% Sector Principal**: Porcentaje promedio del consumo total que representa el sector principal en las anomalías

### Identificación del Sector Responsable

Para cada anomalía, el sistema:
1. Cruza el timestamp y sede con el histórico de consumos
2. Compara el consumo de los 5 sectores
3. Identifica cuál tuvo el mayor consumo
4. Calcula el porcentaje que representa del total
5. Asigna ese sector como "principal"

### Colores de Visualizaciones

- 🔴 **Rojo**: Anomalías, problemas, valores altos
- 🟢 **Verde**: Valores normales, ahorros
- 🟠 **Naranja**: Alertas, valores medios
- 🔵 **Azul**: Datos históricos, normalidad

## 📈 Ejemplos de Análisis

### Ejemplo 1: Laboratorios con Alto Consumo Nocturno
```
Filtros:
- Sector: Laboratorios
- Mes: Todos
- Incluir solo días laborables

Análisis:
- Observar patrón en "Anomalías por Hora"
- Si hay picos entre 22:00-06:00 → Equipos no apagados
- Revisar sede específica en heatmap
- Acción: Protocolo de apagado nocturno
```

### Ejemplo 2: Salones con Consumo en Vacaciones
```
Filtros:
- Sector: Salones
- Contexto: Solo vacaciones
- Mes: Diciembre/Enero

Análisis:
- Ver "Energía Total Anómala"
- Identificar sedes con mayor consumo
- Revisar top 20 anomalías
- Acción: Desactivar climatización en vacaciones
```

## 🐛 Solución de Problemas

### No se muestran sectores
- Verifica que el archivo `consumos_uptc_imputados.csv` tenga las columnas de sectores
- Confirma que la unión por timestamp y sede funcione correctamente

### Valores NaN en sectores
- El sistema rellena con 0 automáticamente
- Si persiste, revisa la calidad del archivo de consumos

### Dashboard lento
- Reduce el rango de datos con los filtros
- El caché de Streamlit ayuda en cargas posteriores

## 📝 Notas Técnicas

### Cálculo del Sector Principal
```python
# Para cada anomalía:
sector_mayor = max(comedor, salones, laboratorios, auditorios, oficinas)
pct_sector = (sector_mayor / energia_total) * 100
```

### Estructura de Datos
```
df_anomalias + df_consumos → df_merged
                           ↓
                 Identificación de sector
                           ↓
                 Análisis y visualizaciones
```

## 🎓 Recomendaciones de Uso

1. **Inicia con visión general**: Pestaña "Análisis por Sector"
2. **Profundiza**: Pestaña "Anomalías Críticas" por sector
3. **Identifica patrones**: Pestaña "Patrones Temporales"
4. **Monitorea evolución**: Pestaña "Tendencias"
5. **Exporta datos**: Pestaña "Datos Detallados"

## 📧 Soporte

Para reportar problemas o sugerencias sobre el dashboard de sectores, contacta al equipo de desarrollo.

---

**Dashboard desarrollado para optimización energética por sectores - UPTC Boyacá**
