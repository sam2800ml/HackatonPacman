"""
Dashboard Interactivo para Validación de Anomalías en Laboratorios
Visualiza anomalías candidatas detectadas por Prophet para validación manual
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime
import numpy as np
import glob
import os

# Configuración de la página
st.set_page_config(
    page_title="Dashboard Validación Anomalías Laboratorios",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Título principal
st.title("🔬 Dashboard de Validación - Anomalías en Laboratorios")
st.markdown("### Anomalías Candidatas Detectadas por Prophet (Requieren Validación)")
st.markdown("---")

# Cargar datos
@st.cache_data
def cargar_datos():
    """Carga el archivo de validación más reciente"""
    # Buscar archivos de validación
    archivos = glob.glob('anomalias_laboratorios_VALIDAR_*.csv')
    
    if not archivos:
        return None, None
    
    # Ordenar por fecha y tomar el más reciente
    archivo_mas_reciente = max(archivos, key=os.path.getctime)
    
    df = pd.read_csv(archivo_mas_reciente)
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    df['fecha'] = df['timestamp'].dt.date
    df['mes'] = df['timestamp'].dt.month
    df['año'] = df['timestamp'].dt.year
    
    return df, archivo_mas_reciente

df, archivo_actual = cargar_datos()

if df is None:
    st.error("❌ No se encontró archivo de anomalías para validar")
    st.info("💡 Ejecuta primero el notebook 'analisis_laboratorios_prophet.ipynb'")
    st.stop()

# Mostrar información del archivo
st.sidebar.success(f"📄 Archivo cargado: {os.path.basename(archivo_actual)}")
st.sidebar.info(f"📅 {len(df):,} anomalías candidatas")

# Sidebar - Filtros
st.sidebar.header("🔍 Filtros de Análisis")

# Filtro por sede
sedes_disponibles = ['Todas'] + sorted(df['sede'].unique().tolist())
sede_seleccionada = st.sidebar.selectbox("Seleccionar Sede:", sedes_disponibles)

# Filtro por mes
meses_nombres = {
    1: 'Enero', 2: 'Febrero', 3: 'Marzo', 4: 'Abril',
    5: 'Mayo', 6: 'Junio', 7: 'Julio', 8: 'Agosto',
    9: 'Septiembre', 10: 'Octubre', 11: 'Noviembre', 12: 'Diciembre'
}
meses_en_datos = sorted(df['mes'].unique().tolist())
meses_disponibles = ['Todos'] + [meses_nombres[m] for m in meses_en_datos]
mes_seleccionado = st.sidebar.selectbox("Mes:", meses_disponibles)

# Filtro por año
años_disponibles = ['Todos'] + sorted(df['año'].unique().tolist(), reverse=True)
año_seleccionado = st.sidebar.selectbox("Año:", años_disponibles)

# Filtro por contexto
contextos_disponibles = ['Todos'] + sorted(df['contexto'].dropna().unique().tolist())
contexto_seleccionado = st.sidebar.selectbox("Contexto:", contextos_disponibles)

# Filtro por estado de validación
estado_opciones = ['Todas', 'Sin validar', 'Validadas', 'Confirmadas', 'Rechazadas']
estado_seleccionado = st.sidebar.selectbox("Estado Validación:", estado_opciones)

# Aplicar filtros
df_filtrado = df.copy()

if sede_seleccionada != 'Todas':
    df_filtrado = df_filtrado[df_filtrado['sede'] == sede_seleccionada]

if mes_seleccionado != 'Todos':
    mes_num = [k for k, v in meses_nombres.items() if v == mes_seleccionado][0]
    df_filtrado = df_filtrado[df_filtrado['mes'] == mes_num]

if año_seleccionado != 'Todos':
    df_filtrado = df_filtrado[df_filtrado['año'] == año_seleccionado]

if contexto_seleccionado != 'Todos':
    df_filtrado = df_filtrado[df_filtrado['contexto'] == contexto_seleccionado]

# Filtro por estado de validación
if estado_seleccionado == 'Sin validar':
    df_filtrado = df_filtrado[df_filtrado['es_anomalia_real'].isna() | (df_filtrado['es_anomalia_real'] == '')]
elif estado_seleccionado == 'Validadas':
    df_filtrado = df_filtrado[df_filtrado['es_anomalia_real'].notna() & (df_filtrado['es_anomalia_real'] != '')]
elif estado_seleccionado == 'Confirmadas':
    df_filtrado = df_filtrado[df_filtrado['es_anomalia_real'].str.upper() == 'SI']
elif estado_seleccionado == 'Rechazadas':
    df_filtrado = df_filtrado[df_filtrado['es_anomalia_real'].str.upper() == 'NO']

# Métricas principales
st.header("📊 Resumen Ejecutivo")
col1, col2, col3, col4, col5 = st.columns(5)

with col1:
    st.metric(
        "Candidatas",
        f"{len(df_filtrado):,}",
        delta=f"{len(df_filtrado)/len(df)*100:.1f}% del total"
    )

with col2:
    energia_laboratorios = df_filtrado['energia_laboratorios_kwh'].sum()
    st.metric(
        "Energía Total",
        f"{energia_laboratorios:,.0f} kWh"
    )

with col3:
    ahorro_potencial = df_filtrado['ahorro_potencial_kwh'].sum()
    st.metric(
        "Ahorro Potencial",
        f"{ahorro_potencial:,.0f} kWh",
        delta="Si todas son reales"
    )

with col4:
    desviacion_promedio = df_filtrado['desviacion_pct'].mean()
    st.metric(
        "Desviación Promedio",
        f"{desviacion_promedio:.1f}%"
    )

with col5:
    # Contar validadas
    validadas = df_filtrado['es_anomalia_real'].notna() & (df_filtrado['es_anomalia_real'] != '')
    num_validadas = validadas.sum()
    pct_validado = (num_validadas / len(df_filtrado) * 100) if len(df_filtrado) > 0 else 0
    st.metric(
        "Validadas",
        f"{num_validadas}/{len(df_filtrado)}",
        delta=f"{pct_validado:.1f}%"
    )

st.markdown("---")

# Tabs para diferentes visualizaciones
tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "📈 Serie Temporal", 
    "🏢 Análisis por Sede", 
    "🕐 Patrones Horarios",
    "🏷️ Por Contexto",
    "🎯 Top Candidatas",
    "📋 Datos Detallados"
])

# TAB 1: Serie Temporal
with tab1:
    st.subheader("Evolución Temporal de Consumo en Laboratorios")
    
    # Gráfico comparativo: real vs predicción
    fig = make_subplots(
        rows=2, cols=1,
        subplot_titles=('Consumo Real vs Predicción Prophet', 'Desviación Porcentual'),
        vertical_spacing=0.15
    )
    
    # Agrupar por día
    df_diario = df_filtrado.groupby('fecha').agg({
        'energia_laboratorios_kwh': 'sum',
        'prediccion_kwh': 'sum',
        'limite_superior': 'sum',
        'limite_inferior': 'sum',
        'ahorro_potencial_kwh': 'sum',
        'desviacion_pct': 'mean'
    }).reset_index()
    
    # Subplot 1: Consumo
    fig.add_trace(
        go.Scatter(
            x=df_diario['fecha'],
            y=df_diario['energia_laboratorios_kwh'],
            name='Consumo Real',
            line=dict(color='red', width=2),
            mode='lines+markers'
        ),
        row=1, col=1
    )
    
    fig.add_trace(
        go.Scatter(
            x=df_diario['fecha'],
            y=df_diario['prediccion_kwh'],
            name='Predicción Prophet',
            line=dict(color='blue', width=2, dash='dash')
        ),
        row=1, col=1
    )
    
    fig.add_trace(
        go.Scatter(
            x=df_diario['fecha'],
            y=df_diario['limite_superior'],
            name='Límite Superior',
            line=dict(color='orange', width=1, dash='dot'),
            opacity=0.5
        ),
        row=1, col=1
    )
    
    fig.add_trace(
        go.Scatter(
            x=df_diario['fecha'],
            y=df_diario['limite_inferior'],
            name='Límite Inferior',
            line=dict(color='orange', width=1, dash='dot'),
            opacity=0.5,
            fill='tonexty',
            fillcolor='rgba(255,165,0,0.1)'
        ),
        row=1, col=1
    )
    
    # Subplot 2: Desviación
    fig.add_trace(
        go.Bar(
            x=df_diario['fecha'],
            y=df_diario['desviacion_pct'],
            name='Desviación %',
            marker_color='coral'
        ),
        row=2, col=1
    )
    
    fig.update_xaxes(title_text="Fecha", row=2, col=1)
    fig.update_yaxes(title_text="Energía (kWh)", row=1, col=1)
    fig.update_yaxes(title_text="Desviación (%)", row=2, col=1)
    
    fig.update_layout(
        height=700,
        showlegend=True,
        hovermode='x unified'
    )
    
    st.plotly_chart(fig, use_container_width=True)

# TAB 2: Análisis por Sede
with tab2:
    st.subheader("Distribución por Sede")
    
    col1, col2 = st.columns(2)
    
    with col1:
        # Cantidad de anomalías por sede
        sede_counts = df_filtrado['sede'].value_counts().reset_index()
        sede_counts.columns = ['Sede', 'Cantidad']
        
        fig = px.bar(
            sede_counts,
            x='Sede',
            y='Cantidad',
            title='Número de Anomalías Candidatas por Sede',
            color='Cantidad',
            color_continuous_scale='Reds'
        )
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        # Ahorro potencial por sede
        sede_ahorro = df_filtrado.groupby('sede')['ahorro_potencial_kwh'].sum().reset_index()
        sede_ahorro.columns = ['Sede', 'Ahorro Potencial (kWh)']
        
        fig = px.pie(
            sede_ahorro,
            names='Sede',
            values='Ahorro Potencial (kWh)',
            title='Distribución de Ahorro Potencial'
        )
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)
    
    # Tabla resumen por sede
    st.markdown("#### Resumen Detallado por Sede")
    sede_summary = df_filtrado.groupby('sede').agg({
        'energia_laboratorios_kwh': ['count', 'sum', 'mean'],
        'ahorro_potencial_kwh': 'sum',
        'desviacion_pct': 'mean'
    }).round(2)
    sede_summary.columns = ['Cantidad', 'Energía Total', 'Energía Promedio', 'Ahorro Potencial', 'Desviación Promedio %']
    st.dataframe(sede_summary, use_container_width=True)

# TAB 3: Patrones Horarios
with tab3:
    st.subheader("Análisis de Patrones Horarios")
    
    col1, col2 = st.columns(2)
    
    with col1:
        # Distribución por hora
        hora_dist = df_filtrado.groupby('hora')['ahorro_potencial_kwh'].sum().reset_index()
        
        fig = px.bar(
            hora_dist,
            x='hora',
            y='ahorro_potencial_kwh',
            title='Ahorro Potencial por Hora del Día',
            labels={'hora': 'Hora', 'ahorro_potencial_kwh': 'Ahorro Potencial (kWh)'},
            color='ahorro_potencial_kwh',
            color_continuous_scale='Oranges'
        )
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        # Distribución por día de semana
        dia_dist = df_filtrado.groupby('dia_nombre')['ahorro_potencial_kwh'].sum().reset_index()
        dia_orden = ['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado', 'Domingo']
        dia_dist['dia_nombre'] = pd.Categorical(dia_dist['dia_nombre'], categories=dia_orden, ordered=True)
        dia_dist = dia_dist.sort_values('dia_nombre')
        
        fig = px.bar(
            dia_dist,
            x='dia_nombre',
            y='ahorro_potencial_kwh',
            title='Ahorro Potencial por Día de la Semana',
            labels={'dia_nombre': 'Día', 'ahorro_potencial_kwh': 'Ahorro Potencial (kWh)'},
            color='ahorro_potencial_kwh',
            color_continuous_scale='Teal'
        )
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)
    
    # Heatmap hora vs día
    st.markdown("#### Mapa de Calor: Hora vs Día de la Semana")
    
    heatmap_data = df_filtrado.groupby(['dia_nombre', 'hora'])['ahorro_potencial_kwh'].sum().reset_index()
    heatmap_pivot = heatmap_data.pivot(index='hora', columns='dia_nombre', values='ahorro_potencial_kwh').fillna(0)
    heatmap_pivot = heatmap_pivot[dia_orden]
    
    fig = go.Figure(data=go.Heatmap(
        z=heatmap_pivot.values,
        x=heatmap_pivot.columns,
        y=heatmap_pivot.index,
        colorscale='YlOrRd',
        hoverongaps=False
    ))
    
    fig.update_layout(
        title='Intensidad de Anomalías por Hora y Día',
        xaxis_title='Día de la Semana',
        yaxis_title='Hora del Día',
        height=500
    )
    
    st.plotly_chart(fig, use_container_width=True)

# TAB 4: Por Contexto
with tab4:
    st.subheader("Análisis por Contexto de Anomalías")
    
    col1, col2 = st.columns(2)
    
    with col1:
        # Distribución por contexto
        contexto_counts = df_filtrado['contexto'].value_counts().reset_index()
        contexto_counts.columns = ['Contexto', 'Cantidad']
        
        fig = px.bar(
            contexto_counts,
            x='Contexto',
            y='Cantidad',
            title='Cantidad de Anomalías por Contexto',
            color='Cantidad',
            color_continuous_scale='Blues'
        )
        fig.update_layout(height=400, xaxis_tickangle=-45)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        # Ahorro por contexto
        contexto_ahorro = df_filtrado.groupby('contexto')['ahorro_potencial_kwh'].sum().reset_index()
        contexto_ahorro.columns = ['Contexto', 'Ahorro Potencial']
        
        fig = px.pie(
            contexto_ahorro,
            names='Contexto',
            values='Ahorro Potencial',
            title='Distribución de Ahorro Potencial por Contexto'
        )
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)
    
    # Tabla resumen por contexto
    st.markdown("#### Resumen Detallado por Contexto")
    contexto_summary = df_filtrado.groupby('contexto').agg({
        'energia_laboratorios_kwh': ['count', 'mean'],
        'ahorro_potencial_kwh': ['sum', 'mean'],
        'desviacion_pct': 'mean'
    }).round(2)
    contexto_summary.columns = ['Cantidad', 'Energía Promedio', 'Ahorro Total', 'Ahorro Promedio', 'Desviación %']
    st.dataframe(contexto_summary, use_container_width=True)
    
    # Análisis por contexto y sede
    st.markdown("#### Distribución Contexto x Sede")
    contexto_sede = df_filtrado.groupby(['contexto', 'sede']).size().reset_index(name='Cantidad')
    
    fig = px.bar(
        contexto_sede,
        x='contexto',
        y='Cantidad',
        color='sede',
        title='Distribución de Contextos por Sede',
        barmode='group'
    )
    fig.update_layout(height=400, xaxis_tickangle=-45)
    st.plotly_chart(fig, use_container_width=True)

# TAB 5: Top Candidatas
with tab5:
    st.subheader("🔥 Top Anomalías Candidatas (Mayor Ahorro Potencial)")
    
    # Selector de cantidad
    top_n = st.slider("Mostrar top:", 10, 50, 20, 5)
    
    top_anomalias = df_filtrado.nlargest(top_n, 'ahorro_potencial_kwh')
    
    # Gráfico de barras
    fig = px.bar(
        top_anomalias,
        x=top_anomalias.index[::-1],
        y='ahorro_potencial_kwh',
        color='sede',
        hover_data=['timestamp', 'energia_laboratorios_kwh', 'prediccion_kwh', 'contexto'],
        title=f'Top {top_n} Anomalías por Ahorro Potencial',
        labels={'ahorro_potencial_kwh': 'Ahorro Potencial (kWh)'}
    )
    fig.update_layout(height=400, showlegend=True)
    st.plotly_chart(fig, use_container_width=True)
    
    # Tabla detallada
    st.markdown(f"#### Detalle de Top {top_n} Anomalías")
    
    display_cols = [
        'timestamp', 'sede', 'hora', 'dia_nombre',
        'energia_laboratorios_kwh', 'prediccion_kwh', 'desviacion_kwh', 'desviacion_pct',
        'ahorro_potencial_kwh', 'contexto', 'periodo_academico'
    ]
    
    top_display = top_anomalias[display_cols].copy()
    top_display['timestamp'] = top_display['timestamp'].dt.strftime('%Y-%m-%d %H:%M')
    top_display.columns = [
        'Fecha/Hora', 'Sede', 'Hora', 'Día',
        'Consumo Real', 'Predicción', 'Desviación', 'Desv %',
        'Ahorro Potencial', 'Contexto', 'Periodo'
    ]
    
    # Aplicar formato
    st.dataframe(
        top_display.style.format({
            'Consumo Real': '{:.2f}',
            'Predicción': '{:.2f}',
            'Desviación': '{:.2f}',
            'Desv %': '{:.1f}%',
            'Ahorro Potencial': '{:.2f}'
        }).background_gradient(subset=['Ahorro Potencial'], cmap='Reds'),
        use_container_width=True,
        height=400
    )
    
    # Botón para exportar top anomalías
    if st.button("📥 Exportar Top Candidatas"):
        csv = top_display.to_csv(index=False)
        st.download_button(
            label="Descargar CSV",
            data=csv,
            file_name=f"top_{top_n}_anomalias_{datetime.now().strftime('%Y%m%d')}.csv",
            mime="text/csv"
        )

# TAB 6: Datos Detallados
with tab6:
    st.subheader("📋 Tabla de Datos Completa")
    
    # Opciones de visualización
    col1, col2 = st.columns([3, 1])
    
    with col1:
        columnas_opciones = st.multiselect(
            "Seleccionar columnas a mostrar:",
            df_filtrado.columns.tolist(),
            default=['timestamp', 'sede', 'energia_laboratorios_kwh', 'prediccion_kwh', 
                    'desviacion_pct', 'ahorro_potencial_kwh', 'contexto', 'es_anomalia_real']
        )
    
    with col2:
        ordenar_por = st.selectbox(
            "Ordenar por:",
            ['ahorro_potencial_kwh', 'desviacion_pct', 'energia_laboratorios_kwh', 'timestamp']
        )
    
    # Mostrar tabla
    df_display = df_filtrado[columnas_opciones].sort_values(ordenar_por, ascending=False)
    
    st.dataframe(df_display, use_container_width=True, height=500)
    
    # Estadísticas descriptivas
    st.markdown("#### Estadísticas Descriptivas")
    st.dataframe(df_filtrado[['energia_laboratorios_kwh', 'prediccion_kwh', 'desviacion_kwh', 
                               'desviacion_pct', 'ahorro_potencial_kwh']].describe(), 
                 use_container_width=True)
    
    # Botón de descarga
    st.markdown("#### Exportar Datos Filtrados")
    csv = df_display.to_csv(index=False)
    st.download_button(
        label="📥 Descargar datos filtrados (CSV)",
        data=csv,
        file_name=f"anomalias_filtradas_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
        mime="text/csv"
    )

# Footer con información
st.markdown("---")
st.markdown("""
### 📝 Instrucciones para Validación:

1. **Revisar** las anomalías candidatas por sede y contexto
2. **Identificar** patrones sospechosos (horarios nocturnos, fines de semana, etc.)
3. **Validar manualmente** editando el archivo CSV:
   - Columna `es_anomalia_real`: SI o NO
   - Columna `observaciones`: Explicación del consumo
   - Columna `validado_por`: Nombre del responsable
   - Columna `fecha_validacion`: Fecha de revisión
4. **Priorizar** por ahorro potencial (Top candidatas)

---
💡 **Archivo actual:** `{}`
""".format(os.path.basename(archivo_actual)))

except Exception as e:
    st.error(f"❌ Error al cargar datos: {str(e)}")
    st.info("Verifica que existe el archivo de anomalías generado por el análisis Prophet")
