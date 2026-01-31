"""
Dashboard Interactivo para Análisis de Anomalías en Consumo Energético
Laboratorios UPTC

Ejecutar con: streamlit run dashboard_anomalias_interactivo.py
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import numpy as np
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')

# Intentar importar módulo de predicción
PREDICTOR_DISPONIBLE = False
PREDICTOR_ERROR = None
try:
    from predictor_semanal import predecir_semana, PredictorSemanal
    PREDICTOR_DISPONIBLE = True
except Exception as e:
    PREDICTOR_ERROR = str(e)

# ============================================================================
# CONFIGURACIÓN DE PÁGINA
# ============================================================================

st.set_page_config(
    page_title="Dashboard Anomalías UPTC",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ============================================================================
# ESTILOS CSS PERSONALIZADOS
# ============================================================================

st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 1rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #1f77b4;
    }
    .warning-box {
        background-color: #fff3cd;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #ffc107;
    }
    .success-box {
        background-color: #d4edda;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #28a745;
    }
</style>
""", unsafe_allow_html=True)

# ============================================================================
# FUNCIONES AUXILIARES
# ============================================================================

@st.cache_data
def cargar_datos(archivo):
    """Carga y preprocesa los datos de anomalías"""
    df = pd.read_csv(archivo)
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    df['fecha'] = df['timestamp'].dt.date
    df['año'] = df['timestamp'].dt.year
    df['mes_num'] = df['timestamp'].dt.month
    df['mes_nombre'] = df['timestamp'].dt.strftime('%B')
    df['hora_formateada'] = df['hora'].astype(str).str.zfill(2) + ':00'

    # Mapear nombres de meses en español
    meses_esp = {
        'January': 'Enero', 'February': 'Febrero', 'March': 'Marzo',
        'April': 'Abril', 'May': 'Mayo', 'June': 'Junio',
        'July': 'Julio', 'August': 'Agosto', 'September': 'Septiembre',
        'October': 'Octubre', 'November': 'Noviembre', 'December': 'Diciembre'
    }
    df['mes_nombre'] = df['mes_nombre'].map(meses_esp)

    return df

def crear_metricas_resumen(df):
    """Calcula métricas de resumen"""
    return {
        'total_anomalias': len(df),
        'ahorro_total': df['ahorro_potencial_kwh'].sum(),
        'ahorro_promedio': df['ahorro_potencial_kwh'].mean(),
        'desviacion_promedio': df['desviacion_pct'].mean(),
        'consumo_promedio': df['energia_laboratorios_kwh'].mean(),
    }

# ============================================================================
# CARGA DE DATOS
# ============================================================================

st.markdown('<h1 class="main-header">⚡ Dashboard de Anomalías Energéticas - UPTC</h1>',
            unsafe_allow_html=True)
st.markdown("---")

# Buscar archivo más reciente
import glob
archivos = sorted(glob.glob('anomalias_detalladas_*.csv'), reverse=True)

if not archivos:
    st.error("❌ No se encontraron archivos de anomalías. Ejecute primero el análisis.")
    st.stop()

archivo_seleccionado = archivos[0]
st.info(f"📁 Cargando datos de: **{archivo_seleccionado}**")

# Cargar datos
df_original = cargar_datos(archivo_seleccionado)
fecha_analisis = archivo_seleccionado.split('_')[-2]

st.success(f"✅ Datos cargados: **{len(df_original):,}** anomalías detectadas")

# ============================================================================
# SIDEBAR - FILTROS
# ============================================================================

st.sidebar.header("🔍 Filtros de Datos")

# Filtro por Sede
sedes_disponibles = ['Todas'] + sorted(df_original['sede'].unique().tolist())
sede_seleccionada = st.sidebar.selectbox(
    "🏛️ Sede",
    sedes_disponibles,
    help="Seleccione una sede específica o 'Todas' para ver datos globales"
)

# Filtro por Año
años_disponibles = ['Todos'] + sorted(df_original['año'].unique().tolist(), reverse=True)
año_seleccionado = st.sidebar.selectbox(
    "📅 Año",
    años_disponibles,
    help="Filtrar anomalías por año"
)

# Filtro por Mes
meses_orden = ['Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio',
               'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre']
meses_disponibles = ['Todos'] + [m for m in meses_orden if m in df_original['mes_nombre'].unique()]
mes_seleccionado = st.sidebar.selectbox(
    "🗓️ Mes",
    meses_disponibles,
    help="Filtrar anomalías por mes"
)

# Filtro por Contexto
contextos_disponibles = ['Todos'] + sorted(df_original['contexto'].unique().tolist())
contexto_seleccionado = st.sidebar.selectbox(
    "⏰ Contexto",
    contextos_disponibles,
    help="Filtrar por contexto temporal (horario normal, nocturno, etc.)"
)

# Filtro por Rango de Ahorro
st.sidebar.markdown("---")
st.sidebar.subheader("💰 Ahorro Potencial (kWh)")
ahorro_min = float(df_original['ahorro_potencial_kwh'].min())
ahorro_max = float(df_original['ahorro_potencial_kwh'].max())
rango_ahorro = st.sidebar.slider(
    "Rango de ahorro",
    ahorro_min,
    ahorro_max,
    (ahorro_min, ahorro_max),
    help="Filtrar anomalías por ahorro potencial"
)

# ============================================================================
# APLICAR FILTROS
# ============================================================================

df_filtrado = df_original.copy()

if sede_seleccionada != 'Todas':
    df_filtrado = df_filtrado[df_filtrado['sede'] == sede_seleccionada]

if año_seleccionado != 'Todos':
    df_filtrado = df_filtrado[df_filtrado['año'] == año_seleccionado]

if mes_seleccionado != 'Todos':
    df_filtrado = df_filtrado[df_filtrado['mes_nombre'] == mes_seleccionado]

if contexto_seleccionado != 'Todos':
    df_filtrado = df_filtrado[df_filtrado['contexto'] == contexto_seleccionado]

df_filtrado = df_filtrado[
    (df_filtrado['ahorro_potencial_kwh'] >= rango_ahorro[0]) &
    (df_filtrado['ahorro_potencial_kwh'] <= rango_ahorro[1])
]

# ============================================================================
# MÉTRICAS PRINCIPALES
# ============================================================================

st.markdown("## 📊 Métricas Principales")

metricas = crear_metricas_resumen(df_filtrado)

col1, col2, col3, col4, col5 = st.columns(5)

with col1:
    st.metric(
        label="Total Anomalías",
        value=f"{metricas['total_anomalias']:,}",
        delta=f"{(metricas['total_anomalias']/len(df_original)*100):.1f}% del total"
    )

with col2:
    st.metric(
        label="Ahorro Total",
        value=f"{metricas['ahorro_total']:.2f} kWh",
        delta=f"${metricas['ahorro_total']*500:,.0f} COP"
    )

with col3:
    st.metric(
        label="Ahorro Promedio",
        value=f"{metricas['ahorro_promedio']:.2f} kWh",
        delta=f"por anomalía"
    )

with col4:
    st.metric(
        label="Desviación Promedio",
        value=f"{metricas['desviacion_promedio']:.1f}%",
        delta="vs predicción"
    )

with col5:
    st.metric(
        label="Consumo Promedio",
        value=f"{metricas['consumo_promedio']:.2f} kWh",
        delta="en anomalías"
    )

st.markdown("---")

# ============================================================================
# TABS PARA DIFERENTES VISTAS
# ============================================================================

tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs([
    "📈 Visión General",
    "🏛️ Por Sede",
    "⏰ Patrones Temporales",
    "🔥 Top Anomalías",
    "🤖 Recomendaciones IA",
    "🔮 Predicción Semanal",
    "📊 Datos Detallados"
])

# ============================================================================
# TAB 1: VISIÓN GENERAL
# ============================================================================

with tab1:
    st.header("📈 Visión General de Anomalías")

    col1, col2 = st.columns(2)

    with col1:
        # Gráfico de distribución por contexto
        st.subheader("Distribución por Contexto")

        contexto_stats = df_filtrado.groupby('contexto').agg({
            'ahorro_potencial_kwh': ['count', 'sum']
        }).reset_index()
        contexto_stats.columns = ['contexto', 'cantidad', 'ahorro_total']

        fig_contexto = px.pie(
            contexto_stats,
            values='ahorro_total',
            names='contexto',
            title='Ahorro Potencial por Contexto',
            hole=0.4,
            color_discrete_sequence=px.colors.qualitative.Set3
        )
        fig_contexto.update_traces(textposition='inside', textinfo='percent+label')
        st.plotly_chart(fig_contexto, use_container_width=True)

    with col2:
        # Gráfico de barras por sede
        st.subheader("Ahorro por Sede")

        sede_stats = df_filtrado.groupby('sede').agg({
            'ahorro_potencial_kwh': 'sum'
        }).reset_index().sort_values('ahorro_potencial_kwh', ascending=True)

        fig_sede = px.bar(
            sede_stats,
            x='ahorro_potencial_kwh',
            y='sede',
            orientation='h',
            title='Ahorro Potencial Total por Sede',
            labels={'ahorro_potencial_kwh': 'Ahorro (kWh)', 'sede': 'Sede'},
            color='ahorro_potencial_kwh',
            color_continuous_scale='RdYlGn_r'
        )
        fig_sede.update_layout(showlegend=False)
        st.plotly_chart(fig_sede, use_container_width=True)

    # Timeline de anomalías
    st.subheader("📅 Timeline de Anomalías")

    timeline = df_filtrado.groupby('fecha').agg({
        'ahorro_potencial_kwh': ['count', 'sum']
    }).reset_index()
    timeline.columns = ['fecha', 'cantidad', 'ahorro_total']

    fig_timeline = go.Figure()

    fig_timeline.add_trace(go.Scatter(
        x=timeline['fecha'],
        y=timeline['ahorro_total'],
        mode='lines+markers',
        name='Ahorro Total',
        line=dict(color='red', width=2),
        fill='tozeroy',
        fillcolor='rgba(255, 0, 0, 0.1)'
    ))

    fig_timeline.update_layout(
        title='Evolución del Ahorro Potencial en el Tiempo',
        xaxis_title='Fecha',
        yaxis_title='Ahorro Potencial (kWh)',
        hovermode='x unified',
        height=400
    )

    st.plotly_chart(fig_timeline, use_container_width=True)

    # Distribución de desviaciones
    st.subheader("📊 Distribución de Desviaciones")

    fig_hist = px.histogram(
        df_filtrado,
        x='desviacion_pct',
        nbins=50,
        title='Distribución de Desviaciones Porcentuales',
        labels={'desviacion_pct': 'Desviación (%)', 'count': 'Frecuencia'},
        color_discrete_sequence=['steelblue']
    )
    fig_hist.add_vline(
        x=df_filtrado['desviacion_pct'].mean(),
        line_dash="dash",
        line_color="red",
        annotation_text=f"Promedio: {df_filtrado['desviacion_pct'].mean():.1f}%"
    )
    st.plotly_chart(fig_hist, use_container_width=True)

# ============================================================================
# TAB 2: POR SEDE
# ============================================================================

with tab2:
    st.header("🏛️ Análisis por Sede")

    # Crear subplots para cada sede
    sedes = df_filtrado['sede'].unique()

    if len(sedes) == 0:
        st.warning("⚠️ No hay datos para mostrar con los filtros actuales")
    else:
        for sede in sorted(sedes):
            st.subheader(f"📍 {sede}")

            df_sede = df_filtrado[df_filtrado['sede'] == sede]

            col1, col2, col3, col4 = st.columns(4)

            with col1:
                st.metric("Anomalías", f"{len(df_sede):,}")
            with col2:
                st.metric("Ahorro Total", f"{df_sede['ahorro_potencial_kwh'].sum():.2f} kWh")
            with col3:
                st.metric("Ahorro Promedio", f"{df_sede['ahorro_potencial_kwh'].mean():.2f} kWh")
            with col4:
                st.metric("Desv. Promedio", f"{df_sede['desviacion_pct'].mean():.1f}%")

            # Gráfico de consumo real vs predicción
            df_sede_sample = df_sede.nlargest(50, 'ahorro_potencial_kwh')

            fig = go.Figure()

            fig.add_trace(go.Scatter(
                x=df_sede_sample['timestamp'],
                y=df_sede_sample['energia_laboratorios_kwh'],
                mode='markers',
                name='Consumo Real',
                marker=dict(size=10, color='red', symbol='x')
            ))

            fig.add_trace(go.Scatter(
                x=df_sede_sample['timestamp'],
                y=df_sede_sample['prediccion_kwh'],
                mode='markers',
                name='Predicción',
                marker=dict(size=8, color='green', symbol='circle')
            ))

            fig.update_layout(
                title=f'Top 50 Anomalías - {sede}',
                xaxis_title='Fecha',
                yaxis_title='Energía (kWh)',
                hovermode='closest',
                height=350
            )

            st.plotly_chart(fig, use_container_width=True)

            st.markdown("---")

# ============================================================================
# TAB 3: PATRONES TEMPORALES
# ============================================================================

with tab3:
    st.header("⏰ Patrones Temporales")

    col1, col2 = st.columns(2)

    with col1:
        # Por hora del día
        st.subheader("🕐 Distribución por Hora")

        hora_stats = df_filtrado.groupby('hora').agg({
            'ahorro_potencial_kwh': ['count', 'sum']
        }).reset_index()
        hora_stats.columns = ['hora', 'cantidad', 'ahorro_total']

        fig_hora = px.bar(
            hora_stats,
            x='hora',
            y='ahorro_total',
            title='Ahorro Potencial por Hora del Día',
            labels={'hora': 'Hora', 'ahorro_total': 'Ahorro (kWh)'},
            color='ahorro_total',
            color_continuous_scale='Reds'
        )
        fig_hora.update_layout(showlegend=False, xaxis_tickangle=0)
        st.plotly_chart(fig_hora, use_container_width=True)

    with col2:
        # Por día de semana
        st.subheader("📅 Distribución por Día")

        dia_orden = ['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado', 'Domingo']
        dia_stats = df_filtrado.groupby('dia_nombre').agg({
            'ahorro_potencial_kwh': ['count', 'sum']
        }).reset_index()
        dia_stats.columns = ['dia', 'cantidad', 'ahorro_total']
        dia_stats['dia'] = pd.Categorical(dia_stats['dia'], categories=dia_orden, ordered=True)
        dia_stats = dia_stats.sort_values('dia')

        fig_dia = px.bar(
            dia_stats,
            x='dia',
            y='ahorro_total',
            title='Ahorro Potencial por Día de la Semana',
            labels={'dia': 'Día', 'ahorro_total': 'Ahorro (kWh)'},
            color='ahorro_total',
            color_continuous_scale='Blues'
        )
        fig_dia.update_layout(showlegend=False, xaxis_tickangle=45)
        st.plotly_chart(fig_dia, use_container_width=True)

    # Heatmap hora vs día
    st.subheader("🔥 Heatmap: Hora vs Día de Semana")

    pivot_data = df_filtrado.pivot_table(
        values='ahorro_potencial_kwh',
        index='hora',
        columns='dia_nombre',
        aggfunc='sum',
        fill_value=0
    )

    # Ordenar columnas por día de semana (usar reindex para manejar días faltantes)
    pivot_data = pivot_data.reindex(columns=dia_orden, fill_value=0)

    fig_heatmap = px.imshow(
        pivot_data,
        labels=dict(x="Día de la Semana", y="Hora del Día", color="Ahorro (kWh)"),
        x=pivot_data.columns,
        y=pivot_data.index,
        color_continuous_scale='YlOrRd',
        aspect="auto"
    )
    fig_heatmap.update_layout(height=600)
    st.plotly_chart(fig_heatmap, use_container_width=True)

    # Por mes
    st.subheader("📆 Distribución por Mes")

    mes_stats = df_filtrado.groupby('mes_nombre').agg({
        'ahorro_potencial_kwh': ['count', 'sum']
    }).reset_index()
    mes_stats.columns = ['mes', 'cantidad', 'ahorro_total']
    mes_stats['mes'] = pd.Categorical(mes_stats['mes'], categories=meses_orden, ordered=True)
    mes_stats = mes_stats.sort_values('mes')

    fig_mes = px.bar(
        mes_stats,
        x='mes',
        y='ahorro_total',
        title='Ahorro Potencial por Mes',
        labels={'mes': 'Mes', 'ahorro_total': 'Ahorro (kWh)'},
        color='cantidad',
        color_continuous_scale='Viridis'
    )
    fig_mes.update_layout(xaxis_tickangle=45)
    st.plotly_chart(fig_mes, use_container_width=True)

# ============================================================================
# TAB 4: TOP ANOMALÍAS
# ============================================================================

with tab4:
    st.header("🔥 Top Anomalías Críticas")

    # Slider para seleccionar cantidad
    top_n = st.slider("Mostrar top N anomalías", 5, 50, 20, 5)

    top_anomalias = df_filtrado.nlargest(top_n, 'ahorro_potencial_kwh')

    # Gráfico de barras horizontales
    fig_top = px.bar(
        top_anomalias,
        y=top_anomalias['timestamp'].astype(str) + ' - ' + top_anomalias['sede'],
        x='ahorro_potencial_kwh',
        orientation='h',
        title=f'Top {top_n} Anomalías con Mayor Ahorro Potencial',
        labels={'ahorro_potencial_kwh': 'Ahorro Potencial (kWh)', 'y': 'Fecha - Sede'},
        color='sede',
        hover_data=['energia_laboratorios_kwh', 'prediccion_kwh', 'desviacion_pct', 'contexto']
    )
    fig_top.update_layout(height=max(400, top_n * 20), showlegend=True)
    st.plotly_chart(fig_top, use_container_width=True)

    # Tabla detallada
    st.subheader(f"📋 Detalles de Top {top_n} Anomalías")

    tabla_top = top_anomalias[[
        'sede', 'timestamp', 'hora', 'dia_nombre', 'contexto',
        'energia_laboratorios_kwh', 'prediccion_kwh', 'desviacion_pct',
        'ahorro_potencial_kwh'
    ]].copy()

    tabla_top.columns = [
        'Sede', 'Fecha/Hora', 'Hora', 'Día', 'Contexto',
        'Consumo Real', 'Predicción', 'Desviación %', 'Ahorro Potencial'
    ]

    # Formatear columnas
    tabla_top['Consumo Real'] = tabla_top['Consumo Real'].round(2)
    tabla_top['Predicción'] = tabla_top['Predicción'].round(2)
    tabla_top['Desviación %'] = tabla_top['Desviación %'].round(1).astype(str) + '%'
    tabla_top['Ahorro Potencial'] = tabla_top['Ahorro Potencial'].round(2)

    st.dataframe(
        tabla_top,
        use_container_width=True,
        hide_index=True,
        height=400
    )

    # Scatter plot de consumo real vs predicción
    st.subheader("📊 Consumo Real vs Predicción")

    fig_scatter = px.scatter(
        top_anomalias,
        x='prediccion_kwh',
        y='energia_laboratorios_kwh',
        size='ahorro_potencial_kwh',
        color='sede',
        hover_data=['timestamp', 'contexto', 'desviacion_pct'],
        title='Consumo Real vs Predicción (tamaño = ahorro potencial)',
        labels={'prediccion_kwh': 'Predicción (kWh)', 'energia_laboratorios_kwh': 'Consumo Real (kWh)'}
    )

    # Línea de referencia (consumo = predicción)
    max_val = max(top_anomalias['energia_laboratorios_kwh'].max(),
                  top_anomalias['prediccion_kwh'].max())
    fig_scatter.add_trace(go.Scatter(
        x=[0, max_val],
        y=[0, max_val],
        mode='lines',
        name='Referencia (Real = Predicción)',
        line=dict(dash='dash', color='gray')
    ))

    st.plotly_chart(fig_scatter, use_container_width=True)

# ============================================================================
# TAB 5: RECOMENDACIONES INTELIGENTES
# ============================================================================

with tab5:
    st.header("🤖 Recomendaciones Inteligentes - Motor de IA")

    st.info("💡 Este sistema analiza automáticamente los patrones de anomalías y genera acciones concretas personalizadas por sede.")

    # ========================================================================
    # FUNCIÓN: MOTOR DE RECOMENDACIONES
    # ========================================================================

    def generar_recomendaciones_inteligentes(df, sede=None):
        """
        Motor de recomendaciones basado en análisis de patrones

        Analiza:
        - Distribución temporal (hora, día, mes)
        - Contextos problemáticos
        - Magnitudes de anomalías
        - Patrones recurrentes

        Genera:
        - Acciones concretas y específicas
        - Priorización por impacto
        - Responsables sugeridos
        """

        if sede:
            df = df[df['sede'] == sede]

        if len(df) == 0:
            return []

        recomendaciones = []
        ahorro_total = df['ahorro_potencial_kwh'].sum()

        # ====================================================================
        # 1. ANÁLISIS DE CONTEXTO TEMPORAL
        # ====================================================================

        # Contexto más problemático
        contexto_stats = df.groupby('contexto').agg({
            'ahorro_potencial_kwh': ['count', 'sum', 'mean']
        })
        contexto_stats.columns = ['casos', 'ahorro_total', 'ahorro_promedio']
        contexto_principal = contexto_stats['ahorro_total'].idxmax()
        contexto_pct = (contexto_stats.loc[contexto_principal, 'ahorro_total'] / ahorro_total) * 100

        # Generar recomendación según contexto
        if contexto_principal == 'Horario_Nocturno' and contexto_pct > 15:
            recomendaciones.append({
                'tipo': 'CRÍTICA',
                'prioridad': 'ALTA',
                'categoria': 'Automatización',
                'titulo': 'Implementar Sistema de Apagado Automático Nocturno',
                'descripcion': f"{contexto_stats.loc[contexto_principal, 'casos']:.0f} anomalías detectadas en horario nocturno (22:00-05:00), representando {contexto_pct:.1f}% del ahorro potencial.",
                'acciones': [
                    'Instalar temporizadores en equipos no críticos',
                    'Configurar apagado automático a las 22:00',
                    'Crear checklist de equipos que requieren operación 24/7',
                    'Implementar sensores de presencia en laboratorios'
                ],
                'responsable': 'Jefe de Mantenimiento + Coordinador de Laboratorios',
                'plazo': '2 semanas',
                'ahorro_estimado': contexto_stats.loc[contexto_principal, 'ahorro_total'],
                'impacto_economico': contexto_stats.loc[contexto_principal, 'ahorro_total'] * 500,
                'roi_meses': 3
            })

        if contexto_principal == 'Fin_de_Semana' and contexto_pct > 15:
            recomendaciones.append({
                'tipo': 'CRÍTICA',
                'prioridad': 'ALTA',
                'categoria': 'Protocolo Operativo',
                'titulo': 'Establecer Protocolo de Cierre de Fin de Semana',
                'descripcion': f"{contexto_stats.loc[contexto_principal, 'casos']:.0f} anomalías en fines de semana, {contexto_pct:.1f}% del ahorro potencial.",
                'acciones': [
                    'Crear checklist de cierre para viernes en la tarde',
                    'Designar responsable de verificación semanal',
                    'Apagar equipos no esenciales (excepto refrigeradores, servidores)',
                    'Implementar sistema de registro de acceso en fin de semana',
                    'Capacitar personal sobre procedimiento de cierre'
                ],
                'responsable': 'Coordinador Administrativo por sede',
                'plazo': '1 semana',
                'ahorro_estimado': contexto_stats.loc[contexto_principal, 'ahorro_total'],
                'impacto_economico': contexto_stats.loc[contexto_principal, 'ahorro_total'] * 500,
                'roi_meses': 0.5
            })

        if contexto_principal == 'Horario_Normal' and contexto_pct > 40:
            recomendaciones.append({
                'tipo': 'CRÍTICA',
                'prioridad': 'ALTA',
                'categoria': 'Auditoría Técnica',
                'titulo': 'Auditoría de Equipos en Horario Laboral',
                'descripcion': f"{contexto_stats.loc[contexto_principal, 'casos']:.0f} anomalías en horario normal ({contexto_pct:.1f}%), sugiere equipos defectuosos o mal uso.",
                'acciones': [
                    'Realizar auditoría técnica de equipos en laboratorios',
                    'Identificar equipos con consumo anómalo (aires acondicionados, hornos, computadores)',
                    'Revisar configuración de equipos (temperatura AC, modo ahorro)',
                    'Evaluar reemplazo de equipos ineficientes',
                    'Capacitar usuarios sobre uso eficiente'
                ],
                'responsable': 'Técnico de Mantenimiento + Coordinador de Laboratorios',
                'plazo': '3 semanas',
                'ahorro_estimado': contexto_stats.loc[contexto_principal, 'ahorro_total'],
                'impacto_economico': contexto_stats.loc[contexto_principal, 'ahorro_total'] * 500,
                'roi_meses': 4
            })

        # ====================================================================
        # 2. ANÁLISIS DE PATRONES HORARIOS
        # ====================================================================

        hora_stats = df.groupby('hora')['ahorro_potencial_kwh'].sum().sort_values(ascending=False)
        horas_criticas = hora_stats.head(3)

        if len(horas_criticas) > 0:
            horas_str = ', '.join([f"{int(h)}:00" for h in horas_criticas.index])
            ahorro_horas = horas_criticas.sum()
            pct_horas = (ahorro_horas / ahorro_total) * 100

            if pct_horas > 25:
                recomendaciones.append({
                    'tipo': 'IMPORTANTE',
                    'prioridad': 'MEDIA',
                    'categoria': 'Monitoreo Específico',
                    'titulo': f'Monitoreo Focalizado en Horas Críticas',
                    'descripcion': f"Las horas {horas_str} concentran {pct_horas:.1f}% de las anomalías.",
                    'acciones': [
                        f'Implementar monitoreo en tiempo real en franjas {horas_str}',
                        'Asignar supervisor de uso energético en esas horas',
                        'Verificar actividades programadas en esos horarios',
                        'Revisar si hay equipos que se encienden automáticamente',
                        'Considerar redistribución de carga horaria'
                    ],
                    'responsable': 'Coordinador de Operaciones',
                    'plazo': '2 semanas',
                    'ahorro_estimado': ahorro_horas,
                    'impacto_economico': ahorro_horas * 500,
                    'roi_meses': 2
                })

        # ====================================================================
        # 3. ANÁLISIS DE DÍAS PROBLEMÁTICOS
        # ====================================================================

        dia_stats = df.groupby('dia_nombre')['ahorro_potencial_kwh'].sum().sort_values(ascending=False)
        dia_critico = dia_stats.idxmax()
        ahorro_dia = dia_stats.max()
        pct_dia = (ahorro_dia / ahorro_total) * 100

        if pct_dia > 20:
            recomendaciones.append({
                'tipo': 'IMPORTANTE',
                'prioridad': 'MEDIA',
                'categoria': 'Análisis de Operaciones',
                'titulo': f'Investigar Operaciones del Día {dia_critico}',
                'descripcion': f"Los {dia_critico}s concentran {pct_dia:.1f}% de las anomalías.",
                'acciones': [
                    f'Revisar agenda de actividades de los {dia_critico}s',
                    'Identificar si hay eventos/prácticas recurrentes',
                    'Verificar horarios de limpieza o mantenimiento',
                    'Consultar con docentes sobre actividades especiales',
                    'Evaluar redistribución de carga a otros días'
                ],
                'responsable': 'Coordinador Académico',
                'plazo': '1 semana',
                'ahorro_estimado': ahorro_dia,
                'impacto_economico': ahorro_dia * 500,
                'roi_meses': 1
            })

        # ====================================================================
        # 4. ANÁLISIS DE ANOMALÍAS EXTREMAS
        # ====================================================================

        top_anomalias = df.nlargest(10, 'ahorro_potencial_kwh')
        ahorro_top10 = top_anomalias['ahorro_potencial_kwh'].sum()
        pct_top10 = (ahorro_top10 / ahorro_total) * 100

        if pct_top10 > 30:
            recomendaciones.append({
                'tipo': 'CRÍTICA',
                'prioridad': 'ALTA',
                'categoria': 'Investigación Inmediata',
                'titulo': 'Investigar Top 10 Anomalías Extremas',
                'descripcion': f"Solo 10 eventos representan {pct_top10:.1f}% del ahorro potencial total.",
                'acciones': [
                    'Revisar bitácoras de laboratorio en esas fechas/horas específicas',
                    'Entrevistar a personal presente en esos momentos',
                    'Verificar si hubo fallas de equipos',
                    'Revisar si fueron eventos autorizados (investigación, eventos)',
                    'Documentar cada caso para prevenir recurrencia'
                ],
                'responsable': 'Jefe de Laboratorios + Seguridad',
                'plazo': '3 días',
                'ahorro_estimado': ahorro_top10,
                'impacto_economico': ahorro_top10 * 500,
                'roi_meses': 0.25
            })

        # ====================================================================
        # 5. ANÁLISIS DE TENDENCIAS (si hay suficientes datos)
        # ====================================================================

        if 'mes' in df.columns:
            mes_stats = df.groupby('mes')['ahorro_potencial_kwh'].sum().sort_values(ascending=False)
            mes_critico = mes_stats.idxmax()
            ahorro_mes = mes_stats.max()
            pct_mes = (ahorro_mes / ahorro_total) * 100

            meses_nombres = {1:'Enero', 2:'Febrero', 3:'Marzo', 4:'Abril', 5:'Mayo', 6:'Junio',
                           7:'Julio', 8:'Agosto', 9:'Septiembre', 10:'Octubre', 11:'Noviembre', 12:'Diciembre'}

            if pct_mes > 15:
                recomendaciones.append({
                    'tipo': 'INFORMATIVA',
                    'prioridad': 'BAJA',
                    'categoria': 'Planificación Estratégica',
                    'titulo': f'Planificar Intervenciones para {meses_nombres.get(mes_critico, mes_critico)}',
                    'descripcion': f"{meses_nombres.get(mes_critico, mes_critico)} concentra {pct_mes:.1f}% de anomalías anuales.",
                    'acciones': [
                        f'Programar mantenimiento preventivo antes de {meses_nombres.get(mes_critico, mes_critico)}',
                        'Incrementar monitoreo durante ese mes',
                        'Capacitar personal al inicio del mes',
                        'Revisar calendario académico para ese periodo',
                        'Preparar plan de contingencia'
                    ],
                    'responsable': 'Dirección de Planta Física',
                    'plazo': '1 mes antes del periodo',
                    'ahorro_estimado': ahorro_mes,
                    'impacto_economico': ahorro_mes * 500,
                    'roi_meses': 6
                })

        # ====================================================================
        # 6. RECOMENDACIÓN DE MONITOREO CONTINUO
        # ====================================================================

        recomendaciones.append({
            'tipo': 'ESTRATÉGICA',
            'prioridad': 'MEDIA',
            'categoria': 'Infraestructura',
            'titulo': 'Implementar Sistema de Monitoreo Energético en Tiempo Real',
            'descripcion': 'Sistema permanente para detectar y alertar anomalías de forma proactiva.',
            'acciones': [
                'Evaluar plataformas de monitoreo energético (IoT)',
                'Instalar medidores inteligentes por laboratorio',
                'Configurar alertas automáticas por SMS/email',
                'Crear dashboard de monitoreo para personal',
                'Establecer protocolo de respuesta a alertas'
            ],
            'responsable': 'Dirección de TI + Planta Física',
            'plazo': '3 meses',
            'ahorro_estimado': ahorro_total * 0.8,  # Potencial de prevenir 80% de futuras anomalías
            'impacto_economico': ahorro_total * 0.8 * 500,
            'roi_meses': 12
        })

        return recomendaciones

    # ========================================================================
    # GENERAR RECOMENDACIONES POR SEDE
    # ========================================================================

    st.subheader("🎯 Seleccionar Alcance del Análisis")

    col1, col2 = st.columns([1, 3])

    with col1:
        analisis_global = st.checkbox("Análisis Global (todas las sedes)", value=False)

    with col2:
        if not analisis_global:
            sede_analisis = st.selectbox(
                "Sede para recomendaciones:",
                sorted(df_filtrado['sede'].unique()),
                help="Selecciona una sede específica para recomendaciones personalizadas"
            )
        else:
            sede_analisis = None

    st.markdown("---")

    # Generar recomendaciones
    if analisis_global:
        st.subheader("🌐 Recomendaciones Globales - Todas las Sedes")
        recomendaciones = generar_recomendaciones_inteligentes(df_filtrado, sede=None)
    else:
        st.subheader(f"🏛️ Recomendaciones Personalizadas - {sede_analisis}")
        recomendaciones = generar_recomendaciones_inteligentes(df_filtrado, sede=sede_analisis)

    if len(recomendaciones) == 0:
        st.warning("⚠️ No hay suficientes datos para generar recomendaciones con los filtros actuales.")
    else:
        # Resumen ejecutivo
        st.markdown("### 📊 Resumen Ejecutivo")

        col1, col2, col3, col4 = st.columns(4)

        with col1:
            criticas = len([r for r in recomendaciones if r['prioridad'] == 'ALTA'])
            st.metric("Acciones Críticas", criticas, delta="Prioridad Alta")

        with col2:
            importantes = len([r for r in recomendaciones if r['prioridad'] == 'MEDIA'])
            st.metric("Acciones Importantes", importantes, delta="Prioridad Media")

        with col3:
            ahorro_total_rec = sum([r['ahorro_estimado'] for r in recomendaciones])
            st.metric("Ahorro Potencial", f"{ahorro_total_rec:.2f} kWh",
                     delta=f"${ahorro_total_rec*500:,.0f} COP")

        with col4:
            roi_promedio = np.mean([r['roi_meses'] for r in recomendaciones])
            st.metric("ROI Promedio", f"{roi_promedio:.1f} meses",
                     delta="Retorno de inversión")

        st.markdown("---")

        # Mostrar recomendaciones por prioridad
        for prioridad, emoji, color in [
            ('ALTA', '🔴', 'red'),
            ('MEDIA', '🟡', 'orange'),
            ('BAJA', '🟢', 'green')
        ]:
            recs_prioridad = [r for r in recomendaciones if r['prioridad'] == prioridad]

            if len(recs_prioridad) > 0:
                st.markdown(f"### {emoji} Prioridad {prioridad}")

                for i, rec in enumerate(recs_prioridad, 1):
                    with st.expander(f"**{i}. {rec['titulo']}**", expanded=(prioridad=='ALTA')):

                        # Header con métricas
                        col1, col2, col3, col4 = st.columns(4)
                        col1.metric("Categoría", rec['categoria'])
                        col2.metric("Ahorro", f"{rec['ahorro_estimado']:.2f} kWh")
                        col3.metric("Impacto", f"${rec['impacto_economico']:,.0f}")
                        col4.metric("ROI", f"{rec['roi_meses']:.1f} meses")

                        st.markdown("---")

                        # Descripción
                        st.markdown("**📋 Diagnóstico:**")
                        st.info(rec['descripcion'])

                        # Acciones
                        st.markdown("**✅ Acciones Concretas:**")
                        for idx, accion in enumerate(rec['acciones'], 1):
                            st.markdown(f"{idx}. {accion}")

                        # Responsable y plazo
                        st.markdown("**👤 Responsable Sugerido:**")
                        st.write(f"**{rec['responsable']}**")

                        st.markdown("**⏱️ Plazo de Implementación:**")
                        st.write(f"**{rec['plazo']}**")

                        # Botón de acción
                        if st.button(f"✓ Marcar como Implementada", key=f"btn_{i}_{prioridad}"):
                            st.success("✅ Acción marcada como implementada. (Funcionalidad de seguimiento en desarrollo)")

        # Descargar plan de acción
        st.markdown("---")
        st.subheader("📥 Exportar Plan de Acción")

        # Crear CSV de recomendaciones
        df_recomendaciones = pd.DataFrame([{
            'Prioridad': r['prioridad'],
            'Tipo': r['tipo'],
            'Categoría': r['categoria'],
            'Título': r['titulo'],
            'Descripción': r['descripcion'],
            'Responsable': r['responsable'],
            'Plazo': r['plazo'],
            'Ahorro_kWh': r['ahorro_estimado'],
            'Impacto_COP': r['impacto_economico'],
            'ROI_meses': r['roi_meses'],
            'Acciones': ' | '.join(r['acciones'])
        } for r in recomendaciones])

        csv_recomendaciones = df_recomendaciones.to_csv(index=False).encode('utf-8')

        st.download_button(
            label="📄 Descargar Plan de Acción Completo (CSV)",
            data=csv_recomendaciones,
            file_name=f"plan_accion_{'global' if analisis_global else sede_analisis}_{datetime.now().strftime('%Y%m%d')}.csv",
            mime='text/csv',
            help="Descarga el plan de acción completo para compartir con el equipo"
        )

# ============================================================================
# TAB 6: PREDICCIÓN SEMANAL
# ============================================================================

with tab6:
    st.header("🔮 Predicción de Consumo - Próxima Semana")

    st.info("💡 Este módulo permite predecir el consumo energético de los próximos 6 días a partir de una fecha seleccionada.")

    # Verificar si el módulo de predicción está disponible
    if not PREDICTOR_DISPONIBLE:
        st.error("❌ No se pudo cargar el módulo de predicción.")
        st.error(f"**Error:** {PREDICTOR_ERROR}")
        st.warning("⚠️ Verifica que el archivo `predictor_semanal.py` esté en el mismo directorio y que todas las dependencias estén instaladas.")
        st.code("""
# Dependencias necesarias:
pip install xgboost scikit-learn pandas numpy
        """, language="bash")
        st.stop()

    # ========================================================================
    # SELECTOR DE FECHA
    # ========================================================================

    st.subheader("📅 Seleccionar Fecha de Inicio")

    # Obtener rango de fechas disponibles
    predictor = PredictorSemanal('consumos_uptc_hackday/consumos_uptc_imputados.csv')
    fecha_min, fecha_max = predictor.obtener_rango_fechas_disponibles()

    # Permitir seleccionar hasta el día siguiente al último dato histórico
    # (para entrenar con todos los datos disponibles hasta fecha_max)
    from datetime import timedelta as td
    fecha_max_seleccionable = fecha_max + td(days=1)

    col1, col2, col3 = st.columns([2, 1, 1])

    with col1:
        fecha_inicio = st.date_input(
            "Fecha de inicio de predicción",
            value=pd.to_datetime('2025-10-01').date(),
            min_value=fecha_min,
            max_value=fecha_max_seleccionable,
            help=f"Selecciona la fecha desde la cual predecir. Datos disponibles hasta {fecha_max}"
        )

    with col2:
        dias_predecir = st.number_input(
            "Días a predecir",
            min_value=1,
            max_value=30,
            value=6,
            help="Cantidad de días a predecir (recomendado: 6)"
        )

    with col3:
        st.write("")  # Spacer
        st.write("")  # Spacer
        boton_predecir = st.button("🚀 Generar Predicción", type="primary")

    st.markdown("---")

    # ========================================================================
    # GENERAR PREDICCIÓN
    # ========================================================================

    if boton_predecir or 'resultados_prediccion' in st.session_state:

        if boton_predecir:
            with st.spinner('🔄 Entrenando modelo y generando predicciones...'):
                try:
                    resultados, metricas, tiene_datos_reales, info_train = predecir_semana(
                        fecha_inicio=fecha_inicio,
                        df_path='consumos_uptc_hackday/consumos_uptc_imputados.csv',
                        dias=dias_predecir
                    )

                    # Guardar en session_state
                    st.session_state['resultados_prediccion'] = resultados
                    st.session_state['metricas_prediccion'] = metricas
                    st.session_state['tiene_datos_reales'] = tiene_datos_reales
                    st.session_state['info_train_prediccion'] = info_train
                    st.session_state['fecha_inicio_pred'] = fecha_inicio
                    st.session_state['dias_prediccion'] = dias_predecir

                except Exception as e:
                    st.error(f"❌ Error al generar predicción: {str(e)}")
                    st.stop()

        # Recuperar de session_state
        resultados = st.session_state['resultados_prediccion']
        metricas = st.session_state['metricas_prediccion']
        tiene_datos_reales = st.session_state['tiene_datos_reales']
        info_train = st.session_state['info_train_prediccion']
        fecha_inicio = st.session_state['fecha_inicio_pred']
        dias_predecir = st.session_state['dias_prediccion']

        fecha_fin = pd.to_datetime(fecha_inicio) + timedelta(days=dias_predecir-1)

        # ====================================================================
        # RESUMEN DE ENTRENAMIENTO
        # ====================================================================

        st.success(f"✅ Predicción generada exitosamente para {fecha_inicio} - {fecha_fin.date()}")

        # Resumen de cobertura de predicciones
        total_horas = len(resultados)
        horas_reales = resultados['energia_total_kwh'].notna().sum()
        horas_prediccion_pura = total_horas - horas_reales

        col_info1, col_info2, col_info3 = st.columns(3)
        with col_info1:
            st.metric("Total Horas Predichas", f"{total_horas}")
        with col_info2:
            st.metric("Con Datos Reales", f"{horas_reales}",
                     delta="Para validación" if horas_reales > 0 else "Sin validación")
        with col_info3:
            st.metric("Predicción Pura", f"{horas_prediccion_pura}",
                     delta="Sin datos reales")

        with st.expander("📊 Información del Modelo", expanded=False):
            col1, col2, col3 = st.columns(3)

            col1.metric("Datos de Entrenamiento", f"{info_train['registros_train']:,}")
            col2.metric("R² Train", f"{info_train['r2_train']:.4f}")
            col3.metric("MAE Train", f"{info_train['mae_train']:.4f} kWh")

            st.info(f"Entrenado con datos hasta: **{info_train['fecha_fin_train'].date()}**")

        st.markdown("---")

        # ====================================================================
        # MÉTRICAS (Si hay datos reales)
        # ====================================================================

        if tiene_datos_reales and metricas:
            st.subheader("📊 Métricas de Precisión")

            # Información sobre cobertura de datos
            total_horas_pred = len(resultados)
            horas_con_datos = resultados['energia_total_kwh'].notna().sum()
            pct_cobertura = (horas_con_datos / total_horas_pred) * 100

            st.info(f"ℹ️ **Cobertura de datos:** {horas_con_datos}/{total_horas_pred} horas ({pct_cobertura:.1f}%) tienen datos reales para validación. Las {total_horas_pred - horas_con_datos} horas restantes son predicciones puras sin datos reales para comparar.")

            # Métricas globales
            metricas_glob = metricas['globales']

            col1, col2, col3, col4 = st.columns(4)

            col1.metric(
                "MAE",
                f"{metricas_glob['mae']:.4f} kWh",
                help="Error Absoluto Medio"
            )

            col2.metric(
                "RMSE",
                f"{metricas_glob['rmse']:.4f} kWh",
                help="Raíz del Error Cuadrático Medio"
            )

            col3.metric(
                "R²",
                f"{metricas_glob['r2']:.4f}",
                help="Coeficiente de Determinación (1.0 = perfecto)"
            )

            if np.isfinite(metricas_glob['mape']):
                col4.metric(
                    "MAPE",
                    f"{metricas_glob['mape']:.2f}%",
                    help="Error Porcentual Absoluto Medio"
                )

            st.markdown("---")

            # Métricas por día y por sede en tabs
            tab_metricas_dia, tab_metricas_sede = st.tabs(["📅 Por Día", "🏛️ Por Sede"])

            with tab_metricas_dia:
                st.markdown("### Métricas por Día")

                df_metricas_dia = metricas['por_dia']

                # Tabla
                st.dataframe(
                    df_metricas_dia.style.format({
                        'rmse': '{:.4f}',
                        'mae': '{:.4f}',
                        'r2': '{:.4f}',
                        'mape': '{:.2f}',
                        'consumo_real': '{:.2f}',
                        'consumo_pred': '{:.2f}'
                    }),
                    use_container_width=True,
                    hide_index=True
                )

                # Gráfico de evolución de métricas
                st.markdown("### Evolución de Métricas")

                fig_metricas = make_subplots(
                    rows=2, cols=2,
                    subplot_titles=('MAE por Día', 'RMSE por Día', 'R² por Día', 'MAPE por Día')
                )

                dias_str = df_metricas_dia['fecha'].astype(str).tolist()

                # MAE
                fig_metricas.add_trace(
                    go.Scatter(x=dias_str, y=df_metricas_dia['mae'], mode='lines+markers', name='MAE'),
                    row=1, col=1
                )

                # RMSE
                fig_metricas.add_trace(
                    go.Scatter(x=dias_str, y=df_metricas_dia['rmse'], mode='lines+markers', name='RMSE'),
                    row=1, col=2
                )

                # R²
                fig_metricas.add_trace(
                    go.Scatter(x=dias_str, y=df_metricas_dia['r2'], mode='lines+markers', name='R²'),
                    row=2, col=1
                )

                # MAPE
                if df_metricas_dia['mape'].notna().any():
                    fig_metricas.add_trace(
                        go.Scatter(x=dias_str, y=df_metricas_dia['mape'], mode='lines+markers', name='MAPE'),
                        row=2, col=2
                    )

                fig_metricas.update_xaxes(title_text="Fecha", row=2, col=1)
                fig_metricas.update_xaxes(title_text="Fecha", row=2, col=2)
                fig_metricas.update_yaxes(title_text="kWh", row=1, col=1)
                fig_metricas.update_yaxes(title_text="kWh", row=1, col=2)
                fig_metricas.update_yaxes(title_text="R²", row=2, col=1)
                fig_metricas.update_yaxes(title_text="%", row=2, col=2)

                fig_metricas.update_layout(height=600, showlegend=False)
                st.plotly_chart(fig_metricas, use_container_width=True)

            with tab_metricas_sede:
                st.markdown("### Métricas por Sede")

                df_metricas_sede = metricas['por_sede']

                # Tabla
                st.dataframe(
                    df_metricas_sede.style.format({
                        'rmse': '{:.4f}',
                        'mae': '{:.4f}',
                        'r2': '{:.4f}',
                        'mape': '{:.2f}'
                    }),
                    use_container_width=True,
                    hide_index=True
                )

                # Gráfico de barras
                fig_sede = make_subplots(
                    rows=1, cols=2,
                    subplot_titles=('Error por Sede', 'R² por Sede')
                )

                sedes = df_metricas_sede['sede'].tolist()

                # MAE y RMSE
                fig_sede.add_trace(
                    go.Bar(x=sedes, y=df_metricas_sede['mae'], name='MAE', marker_color='steelblue'),
                    row=1, col=1
                )
                fig_sede.add_trace(
                    go.Bar(x=sedes, y=df_metricas_sede['rmse'], name='RMSE', marker_color='coral'),
                    row=1, col=1
                )

                # R²
                fig_sede.add_trace(
                    go.Bar(x=sedes, y=df_metricas_sede['r2'], name='R²', marker_color='green'),
                    row=1, col=2
                )

                fig_sede.update_yaxes(title_text="Error (kWh)", row=1, col=1)
                fig_sede.update_yaxes(title_text="R²", row=1, col=2)
                fig_sede.update_layout(height=400, showlegend=True)

                st.plotly_chart(fig_sede, use_container_width=True)

            st.markdown("---")

        elif not tiene_datos_reales:
            st.success("✅ Predicciones generadas exitosamente para periodo futuro")
            st.info(f"ℹ️ **Predicción pura:** El periodo seleccionado ({fecha_inicio} - {fecha_fin.date()}) no tiene datos históricos disponibles. Se muestran solo las predicciones del modelo sin métricas de validación.")
            st.markdown("---")

        # ====================================================================
        # VISUALIZACIÓN: SERIE TEMPORAL
        # ====================================================================

        st.subheader("📈 Predicciones vs Datos Reales (si disponibles)")

        # Gráfico de series temporales por sede
        fig_series = go.Figure()

        for sede in sorted(resultados['sede'].unique()):
            datos_sede = resultados[resultados['sede'] == sede].sort_values('timestamp')

            # Datos reales
            if tiene_datos_reales:
                fig_series.add_trace(go.Scatter(
                    x=datos_sede['timestamp'],
                    y=datos_sede['energia_total_kwh'],
                    mode='lines+markers',
                    name=f'{sede} - Real',
                    line=dict(width=2),
                    marker=dict(size=4)
                ))

            # Predicciones
            fig_series.add_trace(go.Scatter(
                x=datos_sede['timestamp'],
                y=datos_sede['prediccion_kwh'],
                mode='lines+markers',
                name=f'{sede} - Predicción',
                line=dict(width=2, dash='dash'),
                marker=dict(size=4, symbol='x')
            ))

        fig_series.update_layout(
            title=f'Consumo Energético: {fecha_inicio} - {fecha_fin.date()}',
            xaxis_title='Fecha/Hora',
            yaxis_title='Energía (kWh)',
            hovermode='x unified',
            height=600,
            legend=dict(orientation="v", yanchor="top", y=1, xanchor="left", x=1.01)
        )

        st.plotly_chart(fig_series, use_container_width=True)

        # ====================================================================
        # VISUALIZACIÓN: CONSUMO TOTAL POR DÍA
        # ====================================================================

        if tiene_datos_reales and metricas:
            st.subheader("📊 Consumo Total por Día")

            df_metricas_dia = metricas['por_dia']

            fig_consumo = go.Figure()

            fig_consumo.add_trace(go.Bar(
                x=df_metricas_dia['fecha'].astype(str),
                y=df_metricas_dia['consumo_real'],
                name='Real',
                marker_color='steelblue'
            ))

            fig_consumo.add_trace(go.Bar(
                x=df_metricas_dia['fecha'].astype(str),
                y=df_metricas_dia['consumo_pred'],
                name='Predicho',
                marker_color='coral'
            ))

            fig_consumo.update_layout(
                title='Consumo Total Diario',
                xaxis_title='Fecha',
                yaxis_title='Consumo Total (kWh)',
                barmode='group',
                height=400
            )

            st.plotly_chart(fig_consumo, use_container_width=True)

        # ====================================================================
        # DESCARGAR RESULTADOS
        # ====================================================================

        st.markdown("---")
        st.subheader("📥 Exportar Resultados")

        col1, col2 = st.columns(2)

        with col1:
            # CSV de predicciones
            csv_predicciones = resultados.to_csv(index=False).encode('utf-8')
            st.download_button(
                label="📄 Descargar Predicciones (CSV)",
                data=csv_predicciones,
                file_name=f"predicciones_{fecha_inicio}_{fecha_fin.date()}.csv",
                mime='text/csv',
                help="Descarga todas las predicciones horarias"
            )

        with col2:
            if tiene_datos_reales and metricas:
                # CSV de métricas
                csv_metricas = metricas['por_dia'].to_csv(index=False).encode('utf-8')
                st.download_button(
                    label="📊 Descargar Métricas (CSV)",
                    data=csv_metricas,
                    file_name=f"metricas_{fecha_inicio}_{fecha_fin.date()}.csv",
                    mime='text/csv',
                    help="Descarga métricas de precisión por día"
                )

# ============================================================================
# TAB 7: DATOS DETALLADOS
# ============================================================================

with tab7:
    st.header("📊 Datos Detallados")

    # Opciones de visualización
    col1, col2, col3 = st.columns(3)

    with col1:
        ordenar_por = st.selectbox(
            "Ordenar por:",
            ['ahorro_potencial_kwh', 'desviacion_pct', 'energia_laboratorios_kwh', 'timestamp'],
            format_func=lambda x: {
                'ahorro_potencial_kwh': 'Ahorro Potencial',
                'desviacion_pct': 'Desviación %',
                'energia_laboratorios_kwh': 'Consumo Real',
                'timestamp': 'Fecha'
            }[x]
        )

    with col2:
        orden = st.radio("Orden:", ['Descendente', 'Ascendente'])

    with col3:
        registros_mostrar = st.selectbox(
            "Mostrar registros:",
            [10, 25, 50, 100, 'Todos']
        )

    # Preparar datos
    df_mostrar = df_filtrado.sort_values(
        ordenar_por,
        ascending=(orden == 'Ascendente')
    )

    if registros_mostrar != 'Todos':
        df_mostrar = df_mostrar.head(registros_mostrar)

    # Seleccionar columnas
    columnas_mostrar = [
        'sede', 'timestamp', 'hora', 'dia_nombre', 'mes_nombre',
        'periodo_academico', 'contexto',
        'energia_laboratorios_kwh', 'prediccion_kwh',
        'limite_superior', 'desviacion_kwh', 'desviacion_pct',
        'ahorro_potencial_kwh',
        'es_fin_semana', 'es_festivo'
    ]

    # Renombrar columnas
    nombres_columnas = {
        'sede': 'Sede',
        'timestamp': 'Fecha/Hora',
        'hora': 'Hora',
        'dia_nombre': 'Día',
        'mes_nombre': 'Mes',
        'periodo_academico': 'Periodo',
        'contexto': 'Contexto',
        'energia_laboratorios_kwh': 'Consumo Real',
        'prediccion_kwh': 'Predicción',
        'limite_superior': 'Límite Superior',
        'desviacion_kwh': 'Desv. kWh',
        'desviacion_pct': 'Desv. %',
        'ahorro_potencial_kwh': 'Ahorro Pot.',
        'es_fin_semana': 'Fin Semana',
        'es_festivo': 'Festivo'
    }

    df_tabla = df_mostrar[columnas_mostrar].copy()
    df_tabla = df_tabla.rename(columns=nombres_columnas)

    # Formatear valores numéricos
    for col in ['Consumo Real', 'Predicción', 'Límite Superior', 'Desv. kWh', 'Ahorro Pot.']:
        if col in df_tabla.columns:
            df_tabla[col] = df_tabla[col].round(2)

    if 'Desv. %' in df_tabla.columns:
        df_tabla['Desv. %'] = df_tabla['Desv. %'].round(1)

    # Mostrar tabla
    st.dataframe(
        df_tabla,
        use_container_width=True,
        hide_index=True,
        height=500
    )

    # Botón de descarga
    st.download_button(
        label="📥 Descargar datos filtrados (CSV)",
        data=df_tabla.to_csv(index=False).encode('utf-8'),
        file_name=f'anomalias_filtradas_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv',
        mime='text/csv'
    )

    # Estadísticas de los datos filtrados
    st.subheader("📈 Estadísticas de Datos Filtrados")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown("**Consumo Real (kWh)**")
        st.write(df_filtrado['energia_laboratorios_kwh'].describe().round(2))

    with col2:
        st.markdown("**Predicción (kWh)**")
        st.write(df_filtrado['prediccion_kwh'].describe().round(2))

    with col3:
        st.markdown("**Ahorro Potencial (kWh)**")
        st.write(df_filtrado['ahorro_potencial_kwh'].describe().round(2))

# ============================================================================
# FOOTER
# ============================================================================

st.markdown("---")
st.markdown(f"""
<div style='text-align: center; color: gray;'>
    <small>
    Dashboard de Anomalías Energéticas - UPTC |
    Datos del análisis: {fecha_analisis} |
    Total anomalías en sistema: {len(df_original):,} |
    Generado: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
    </small>
</div>
""", unsafe_allow_html=True)

# Sidebar info
st.sidebar.markdown("---")
st.sidebar.info(f"""
**ℹ️ Información del Sistema**

📊 **Total de Anomalías:** {len(df_original):,}
💰 **Ahorro Total:** {df_original['ahorro_potencial_kwh'].sum():.2f} kWh
🏛️ **Sedes:** {len(df_original['sede'].unique())}
📅 **Periodo:** {df_original['timestamp'].min().date()} - {df_original['timestamp'].max().date()}

**🔍 Filtros Activos:** {len(df_filtrado):,} anomalías
""")

st.sidebar.markdown("---")
st.sidebar.markdown("""
**💡 Ayuda**

- Usa los filtros para explorar datos específicos
- Las visualizaciones se actualizan automáticamente
- Descarga los datos filtrados desde la pestaña 'Datos Detallados'
""")
