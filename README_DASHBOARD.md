# 📊 Dashboard de Anomalías Energéticas UPTC

Dashboard interactivo para visualizar y analizar las anomalías de consumo energético detectadas en las diferentes sedes de la UPTC.

## 🚀 Características Principales

- **Serie Temporal**: Visualización de la evolución de anomalías a lo largo del tiempo
- **Análisis por Sede**: Comparación del consumo y anomalías entre las diferentes sedes
- **Patrones Horarios**: Heatmaps y análisis de patrones de consumo por hora y día
- **Contexto Académico**: Análisis según periodos académicos, vacaciones, parciales, etc.
- **Top Anomalías**: Identificación de los casos más críticos
- **Datos Detallados**: Tabla interactiva con filtros y descarga de datos

## 📋 Requisitos

```bash
streamlit>=1.28.0
pandas>=2.0.0
plotly>=5.17.0
numpy>=1.24.0
```

## 🔧 Instalación

1. Instalar las dependencias necesarias:

```bash
pip install streamlit pandas plotly numpy
```

O usando el archivo de requerimientos:

```bash
pip install -r requirements_dashboard.txt
```

## ▶️ Ejecutar el Dashboard

1. Asegúrate de estar en el directorio del proyecto donde se encuentra el archivo `reporte_anomalias_contextual.csv`

2. Ejecuta el siguiente comando:

```bash
streamlit run dashboard_anomalias.py
```

3. El dashboard se abrirá automáticamente en tu navegador en `http://localhost:8501`

## 🎯 Uso del Dashboard

### Filtros Disponibles

El panel lateral permite filtrar los datos por:
- **Sede**: Selecciona una sede específica o visualiza todas
- **Periodo Académico**: Filtra por semestre o vacaciones
- **Tipo de Anomalía**: Selecciona tipos específicos de anomalías
- **Rango de Fechas**: Define el periodo de análisis

### Pestañas del Dashboard

1. **📈 Serie Temporal**
   - Evolución del consumo anómalo vs esperado
   - Score de anomalía en el tiempo
   - Distribución mensual y horaria

2. **🏢 Análisis por Sede**
   - Cantidad de anomalías por sede
   - Ahorro potencial por sede
   - Relación entre energía anómala y score

3. **🕐 Patrones Horarios**
   - Heatmap de anomalías por día y hora
   - Top contextos de anomalías
   - Distribución por nivel de ocupación

4. **📅 Contexto Académico**
   - Anomalías por periodo académico
   - Comparación días laborables vs no laborables
   - Eventos especiales (parciales, finales, vacaciones)

5. **🎯 Top Anomalías**
   - Top 10 por energía consumida
   - Top 10 por score de anomalía
   - Visualización comparativa consumo real vs esperado

6. **📋 Datos Detallados**
   - Tabla interactiva con todos los datos
   - Opciones de ordenamiento y filtrado
   - Descarga de datos filtrados en CSV
   - Estadísticas descriptivas

## 📊 Métricas Principales

El dashboard muestra las siguientes métricas clave:

- **Total Anomalías**: Cantidad de eventos anómalos detectados
- **Energía Anómala**: Total de energía consumida de forma anómala (kWh)
- **Ahorro Potencial**: Energía que se podría ahorrar corrigiendo las anomalías (kWh)
- **Score Promedio**: Nivel promedio de severidad de las anomalías
- **Sedes Afectadas**: Número de sedes con anomalías detectadas

## 💡 Consejos de Uso

1. **Para análisis rápido**: Usa los filtros del sidebar para enfocarte en una sede o periodo específico
2. **Para identificar patrones**: Revisa el heatmap en la pestaña de Patrones Horarios
3. **Para priorizar acciones**: Consulta el Top Anomalías para identificar los casos más críticos
4. **Para exportar datos**: Usa el botón de descarga en la pestaña de Datos Detallados

## 🔍 Interpretación de Resultados

- **Score de Anomalía**: Valores cercanos a 1 indican anomalías más severas
- **Ahorro Potencial**: Representa la diferencia entre el consumo anómalo y el esperado
- **Contexto**: Proporciona información sobre las condiciones durante la anomalía (ocupación, periodo académico, etc.)

## 📝 Notas

- El dashboard carga automáticamente el archivo `reporte_anomalias_contextual.csv`
- Los datos se cachean para mejorar el rendimiento
- Las visualizaciones son interactivas (zoom, hover, selección)
- Los filtros se aplican en tiempo real

## 🐛 Solución de Problemas

### El dashboard no inicia
- Verifica que streamlit esté instalado: `pip install streamlit`
- Verifica la versión de Python (recomendado 3.8+)

### Error al cargar datos
- Asegúrate de que `reporte_anomalias_contextual.csv` esté en el mismo directorio
- Verifica que el archivo CSV no esté corrupto o vacío

### Gráficos no se visualizan
- Actualiza plotly: `pip install --upgrade plotly`
- Limpia el caché del navegador

## 📧 Soporte

Para reportar problemas o sugerencias, contacta al equipo de desarrollo del proyecto.

---

**Desarrollado para el análisis de consumo energético de las sedes UPTC**
