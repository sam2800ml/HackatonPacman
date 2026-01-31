# 🚀 Cómo Ejecutar el Dashboard de Anomalías




## Método 1: Ejecución Directa (Recomendado)

```bash
streamlit run dashboard_anomalias_interactivo.py
```

El dashboard se abrirá automáticamente en tu navegador en `http://localhost:8501`

## Método 2: Especificar Puerto

```bash
streamlit run dashboard_anomalias_interactivo.py --server.port 8502
```

## Método 3: Modo Headless (sin abrir navegador)

```bash
streamlit run dashboard_anomalias_interactivo.py --server.headless true
```

---

## 📊 Características del Dashboard

### 5 Pestañas Principales

#### 1. 📈 Visión General
- Métricas principales (total anomalías, ahorro total, promedios)
- Distribución por contexto (gráfico de torta)
- Ahorro por sede (gráfico de barras)
- Timeline de anomalías
- Distribución de desviaciones

#### 2. 🏛️ Por Sede
- Análisis detallado de cada sede
- Métricas específicas por sede
- Gráfico de consumo real vs predicción
- Top 50 anomalías por sede

#### 3. ⏰ Patrones Temporales
- Distribución por hora del día
- Distribución por día de semana
- Heatmap hora vs día
- Distribución por mes

#### 4. 🔥 Top Anomalías
- Top N anomalías configurables (5-50)
- Gráfico de barras horizontales
- Tabla detallada de anomalías críticas
- Scatter plot: consumo real vs predicción

#### 5. 📊 Datos Detallados
- Tabla completa de datos filtrados
- Opciones de ordenamiento
- Descarga de datos en CSV
- Estadísticas descriptivas

---

## 🔍 Filtros Disponibles (Sidebar)

### Filtros Principales
- **🏛️ Sede:** Todas, Chiquinquirá, Duitama, Sogamoso, Tunja
- **📅 Año:** Todos, 2022, 2023, 2024, 2025
- **🗓️ Mes:** Todos, Enero - Diciembre
- **⏰ Contexto:** Todos, Horario_Normal, Horario_Nocturno, Fin_de_Semana, Festivo

### Filtros Avanzados
- **💰 Ahorro Potencial:** Slider de rango (min - max kWh)

---

## 📱 Uso del Dashboard

### Filtrado de Datos

1. **Abrir el dashboard** con `streamlit run dashboard_anomalias_interactivo.py`
2. **Usar filtros en sidebar izquierdo** para seleccionar:
   - Sede específica o todas
   - Año de interés
   - Mes particular
   - Contexto temporal
   - Rango de ahorro potencial

3. **Todas las visualizaciones se actualizan automáticamente** al cambiar filtros

### Navegación

- **Pestañas superiores:** Click en cada pestaña para cambiar de vista
- **Gráficos interactivos:**
  - Hover para ver detalles
  - Zoom con scroll del mouse
  - Pan arrastrando con click
  - Reset con doble click
- **Tablas:** Scrolleable, ordenable

### Descarga de Datos

1. Ir a pestaña **"Datos Detallados"**
2. Aplicar filtros deseados
3. Click en **"📥 Descargar datos filtrados (CSV)"**
4. El archivo se descarga automáticamente

---

## 💡 Casos de Uso Comunes

### Caso 1: Analizar Anomalías de Duitama en 2025

```
Filtros:
- Sede: Duitama
- Año: 2025
- Mes: Todos
- Contexto: Todos

Pestañas a revisar:
1. Visión General → Ver métricas generales
2. Patrones Temporales → Identificar horas/días críticos
3. Top Anomalías → Ver casos más severos
```

### Caso 2: Detectar Consumo Nocturno Anómalo

```
Filtros:
- Sede: Todas
- Año: Todos
- Mes: Todos
- Contexto: Horario_Nocturno

Pestañas a revisar:
1. Por Sede → Comparar qué sede tiene más problemas nocturnos
2. Patrones Temporales → Ver heatmap de horas nocturnas
3. Top Anomalías → Identificar casos críticos
```

### Caso 3: Análisis Mensual (Ej: Abril 2025)

```
Filtros:
- Sede: Todas
- Año: 2025
- Mes: Abril
- Contexto: Todos

Pestañas a revisar:
1. Visión General → Timeline de ese mes
2. Por Sede → Comparar sedes en ese mes
3. Datos Detallados → Exportar para reporte
```

### Caso 4: Identificar Anomalías de Alto Impacto

```
Filtros:
- Sede: Todas
- Año: Todos
- Mes: Todos
- Contexto: Todos
- Ahorro Potencial: Mover slider derecho a valores altos (ej. >10 kWh)

Pestañas a revisar:
1. Top Anomalías → Ver solo las más críticas
2. Datos Detallados → Exportar para validación
```

---

## 🎨 Personalización

### Cambiar Puerto

Si el puerto 8501 está ocupado:

```bash
streamlit run dashboard_anomalias_interactivo.py --server.port 8502
```

### Configurar Tema

Crear archivo `.streamlit/config.toml`:

```toml
[theme]
primaryColor = "#1f77b4"
backgroundColor = "#FFFFFF"
secondaryBackgroundColor = "#F0F2F6"
textColor = "#262730"
font = "sans serif"
```

### Modo Ancho por Defecto

Ya configurado en el código con:
```python
st.set_page_config(layout="wide")
```

---

## 🐛 Solución de Problemas

### Dashboard no se abre automáticamente

**Solución:** Abrir manualmente en navegador: `http://localhost:8501`

### Error "Address already in use"

**Problema:** Puerto 8501 ocupado

**Solución:**
```bash
streamlit run dashboard_anomalias_interactivo.py --server.port 8502
```

### Error "No module named 'streamlit'"

**Solución:**
```bash
pip install streamlit plotly
```

### Error al cargar datos

**Problema:** No encuentra archivo de anomalías

**Solución:** Verificar que existe `anomalias_detalladas_*.csv` en el directorio
```bash
ls anomalias_detalladas_*.csv
```

### Gráficos no se muestran

**Problema:** Falta librería plotly

**Solución:**
```bash
pip install plotly
```

### Dashboard muy lento

**Posibles causas:**
1. Muchos datos filtrados (>10,000 registros)
2. Navegador con poco rendimiento

**Soluciones:**
1. Usar filtros más restrictivos
2. Reducir número de registros en "Datos Detallados"
3. Usar navegador Chrome/Edge para mejor rendimiento

---

## 📊 Interpretación de Visualizaciones

### Gráfico de Torta (Contexto)
- **Mayor porcentaje:** Contexto donde se concentran más anomalías
- **Colores:** Cada contexto tiene color único
- **Hover:** Ver valores exactos

### Gráfico de Barras (Por Sede)
- **Más largo:** Mayor ahorro potencial
- **Color:** Intensidad del ahorro (rojo = más alto)

### Timeline
- **Picos:** Días con muchas anomalías
- **Tendencias:** Identificar si aumentan o disminuyen

### Heatmap
- **Rojo intenso:** Muchas anomalías en esa hora/día
- **Amarillo/claro:** Pocas anomalías
- **Patrones:** Identificar horarios problemáticos

### Scatter Plot
- **Puntos alejados de línea:** Mayor desviación
- **Tamaño:** Mayor ahorro potencial
- **Color:** Diferencia entre sedes

---

## 🔄 Actualización de Datos

### Cuando hay nuevo análisis:

1. Ejecutar análisis principal:
```bash
python analisis_anomalias_completo.py
```

2. Dashboard automáticamente carga el archivo más reciente
3. Refrescar dashboard (F5 en navegador)

### Forzar recarga de datos:

- Presionar **R** en el dashboard
- O click en menú ≡ → "Rerun"

---

## ⌨️ Atajos de Teclado

- **R:** Recargar aplicación
- **C:** Limpiar cache
- **≡ (menú hamburguesa):** Opciones adicionales

---

## 📱 Acceso Remoto

### Para acceder desde otra computadora en la red:

1. Obtener IP local:
```bash
# En Mac/Linux
ifconfig | grep "inet "

# En Windows
ipconfig
```

2. Ejecutar dashboard con configuración de red:
```bash
streamlit run dashboard_anomalias_interactivo.py --server.address 0.0.0.0
```

3. Desde otra computadora, abrir:
```
http://[TU_IP]:8501
```

Ejemplo: `http://192.168.1.100:8501`

---

## 🔒 Seguridad

### Modo Producción

Para exponer el dashboard en internet de forma segura, considerar:

1. **Usar autenticación**
2. **Configurar HTTPS**
3. **Usar proxy reverso (nginx)**
4. **Limitar acceso por IP**

**Recomendación:** Para uso interno, mantener solo en red local.

---

## 📞 Soporte

### Logs del Dashboard

Ver logs en la terminal donde se ejecutó `streamlit run`

### Reportar Problemas

1. Capturar mensaje de error
2. Verificar versiones:
```bash
streamlit --version
python --version
```

---

## ✅ Checklist Pre-Ejecución

- [ ] Python 3.7+ instalado
- [ ] Streamlit instalado (`pip install streamlit`)
- [ ] Plotly instalado (`pip install plotly`)
- [ ] Archivo `anomalias_detalladas_*.csv` existe en directorio
- [ ] Puerto 8501 disponible

---

**Última actualización:** 31 de Enero de 2026
**Versión Dashboard:** 1.0
**Compatibilidad:** Python 3.7+, Streamlit 1.0+

---

*Para más información sobre Streamlit: https://docs.streamlit.io*
