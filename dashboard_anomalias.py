"""
Dashboard Interactivo para Análisis de Anomalías de Consumo Energético
Visualiza y analiza las anomalías detectadas en el consumo de energía de las sedes UPTC
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime
import numpy as np

# Configuración de la página
st.set_page_config(
    page_title="Dashboard de Anomalías Energéticas UPTC",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Título principal
st.title("⚡ Dashboard de Anomalías de Consumo Energético - UPTC")
st.markdown("### Análisis de Anomalías Reales (Post-Filtrado Estacional)")
st.markdown("---")

# Cargar datos
@st.cache_data
def cargar_datos():
    """Carga y prepara los datos de anomalías reales (filtradas por estacionalidad)"""
    df = pd.read_csv('reporte_anomalias_reales.csv')
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    df['fecha'] = df['timestamp'].dt.date
    df['hora'] = df['timestamp'].dt.hour
    df['mes'] = df['timestamp'].dt.month
    df['año'] = df['timestamp'].dt.year
    df['dia_semana'] = df['timestamp'].dt.day_name()
    return df

try:
    df = cargar_datos()
    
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
    
    # Filtro por tipo de anomalía
    tipos_disponibles = ['Todos'] + sorted(df['tipo_anomalia'].dropna().unique().tolist())
    tipo_seleccionado = st.sidebar.selectbox("Tipo de Anomalía:", tipos_disponibles)
    
    # Aplicar filtros
    df_filtrado = df.copy()
    
    if sede_seleccionada != 'Todas':
        df_filtrado = df_filtrado[df_filtrado['sede'] == sede_seleccionada]
    
    if mes_seleccionado != 'Todos':
        # Convertir nombre de mes a número
        mes_num = [k for k, v in meses_nombres.items() if v == mes_seleccionado][0]
        df_filtrado = df_filtrado[df_filtrado['mes'] == mes_num]
    
    if año_seleccionado != 'Todos':
        df_filtrado = df_filtrado[df_filtrado['año'] == año_seleccionado]
    
    if tipo_seleccionado != 'Todos':
        df_filtrado = df_filtrado[df_filtrado['tipo_anomalia'] == tipo_seleccionado]
    
    # Métricas principales
    st.header("📊 Resumen Ejecutivo")
    col1, col2, col3, col4, col5 = st.columns(5)
    
    with col1:
        st.metric(
            "Total Anomalías",
            f"{len(df_filtrado):,}",
            delta=None
        )
    
    with col2:
        energia_anomala = df_filtrado['energia_total_kwh'].sum()
        st.metric(
            "Energía Anómala",
            f"{energia_anomala:,.0f} kWh"
        )
    
    with col3:
        ahorro_potencial = df_filtrado['ahorro_potencial_kwh'].sum()
        st.metric(
            "Ahorro Potencial",
            f"{ahorro_potencial:,.0f} kWh",
            delta=f"{(ahorro_potencial/energia_anomala*100):.1f}%" if energia_anomala > 0 else "0%"
        )
    
    with col4:
        score_promedio = df_filtrado['anomalia_score'].mean()
        st.metric(
            "Score Promedio",
            f"{score_promedio:.2f}"
        )
    
    with col5:
        sedes_afectadas = df_filtrado['sede'].nunique()
        st.metric(
            "Sedes Afectadas",
            sedes_afectadas
        )
    
    st.markdown("---")
    
    # Tabs para diferentes visualizaciones
    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
        "📈 Serie Temporal", 
        "🏢 Análisis por Sede", 
        "🕐 Patrones Horarios",
        "📅 Contexto Académico",
        "🎯 Top Anomalías",
        "📋 Datos Detallados"
    ])
    
    # TAB 1: Serie Temporal
    with tab1:
        st.subheader("Evolución Temporal de Anomalías")
        
        # Gráfico de serie temporal con energía y score
        fig = make_subplots(
            rows=2, cols=1,
            subplot_titles=('Consumo Energético Anómalo', 'Score de Anomalía'),
            vertical_spacing=0.15,
            specs=[[{"secondary_y": True}], [{"secondary_y": False}]]
        )
        
        # Agrupar por día
        df_diario = df_filtrado.groupby('fecha').agg({
            'energia_total_kwh': 'sum',
            'consumo_esperado_base': 'sum',
            'ahorro_potencial_kwh': 'sum',
            'anomalia_score': 'mean'
        }).reset_index()
        
        # Subplot 1: Energía
        fig.add_trace(
            go.Scatter(
                x=df_diario['fecha'],
                y=df_diario['energia_total_kwh'],
                name='Consumo Anómalo',
                line=dict(color='red', width=2),
                fill='tozeroy',
                fillcolor='rgba(255,0,0,0.1)'
            ),
            row=1, col=1
        )
        
        fig.add_trace(
            go.Scatter(
                x=df_diario['fecha'],
                y=df_diario['consumo_esperado_base'],
                name='Consumo Esperado',
                line=dict(color='green', width=2, dash='dash')
            ),
            row=1, col=1
        )
        
        # Subplot 2: Score
        fig.add_trace(
            go.Scatter(
                x=df_diario['fecha'],
                y=df_diario['anomalia_score'],
                name='Score Anomalía',
                line=dict(color='orange', width=2),
                fill='tozeroy',
                fillcolor='rgba(255,165,0,0.1)'
            ),
            row=2, col=1
        )
        
        fig.update_xaxes(title_text="Fecha", row=2, col=1)
        fig.update_yaxes(title_text="Energía (kWh)", row=1, col=1)
        fig.update_yaxes(title_text="Score", row=2, col=1)
        
        fig.update_layout(
            height=600,
            showlegend=True,
            hovermode='x unified'
        )
        
        st.plotly_chart(fig, use_container_width=True)
        
        # Distribución de anomalías por mes
        col1, col2 = st.columns(2)
        
        with col1:
            df_mensual = df_filtrado.groupby(['año', 'mes']).size().reset_index(name='count')
            df_mensual['periodo'] = df_mensual['año'].astype(str) + '-' + df_mensual['mes'].astype(str).str.zfill(2)
            
            fig_mensual = px.bar(
                df_mensual,
                x='periodo',
                y='count',
                title='Anomalías por Mes',
                labels={'periodo': 'Periodo', 'count': 'Cantidad'},
                color='count',
                color_continuous_scale='Reds'
            )
            st.plotly_chart(fig_mensual, use_container_width=True)
        
        with col2:
            df_hora = df_filtrado.groupby('hora').size().reset_index(name='count')
            
            fig_hora = px.line(
                df_hora,
                x='hora',
                y='count',
                title='Anomalías por Hora del Día',
                labels={'hora': 'Hora', 'count': 'Cantidad'},
                markers=True
            )
            fig_hora.add_scatter(
                x=df_hora['hora'],
                y=df_hora['count'],
                mode='markers',
                marker=dict(size=10, color='red'),
                showlegend=False
            )
            st.plotly_chart(fig_hora, use_container_width=True)
    
    # TAB 2: Análisis por Sede
    with tab2:
        st.subheader("Análisis Comparativo por Sede")
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Anomalías por sede
            df_sede = df_filtrado.groupby('sede').agg({
                'energia_total_kwh': 'sum',
                'ahorro_potencial_kwh': 'sum',
                'anomalia_score': 'mean'
            }).reset_index()
            df_sede['count'] = df_filtrado.groupby('sede').size().values
            
            fig_sede = px.bar(
                df_sede.sort_values('count', ascending=True),
                y='sede',
                x='count',
                title='Cantidad de Anomalías por Sede',
                labels={'count': 'Cantidad', 'sede': 'Sede'},
                orientation='h',
                color='count',
                color_continuous_scale='Reds'
            )
            st.plotly_chart(fig_sede, use_container_width=True)
        
        with col2:
            # Ahorro potencial por sede
            fig_ahorro = px.bar(
                df_sede.sort_values('ahorro_potencial_kwh', ascending=True),
                y='sede',
                x='ahorro_potencial_kwh',
                title='Ahorro Potencial por Sede (kWh)',
                labels={'ahorro_potencial_kwh': 'Ahorro Potencial (kWh)', 'sede': 'Sede'},
                orientation='h',
                color='ahorro_potencial_kwh',
                color_continuous_scale='Greens'
            )
            st.plotly_chart(fig_ahorro, use_container_width=True)
        
        # Score promedio por sede
        fig_score = px.scatter(
            df_sede,
            x='energia_total_kwh',
            y='anomalia_score',
            size='count',
            color='sede',
            title='Energía Anómala vs Score de Anomalía por Sede',
            labels={
                'energia_total_kwh': 'Energía Total Anómala (kWh)',
                'anomalia_score': 'Score Promedio',
                'count': 'Cantidad'
            },
            hover_data=['ahorro_potencial_kwh']
        )
        st.plotly_chart(fig_score, use_container_width=True)
    
    # TAB 3: Patrones Horarios
    with tab3:
        st.subheader("Análisis de Patrones Horarios")
        
        # Heatmap de anomalías por hora y día de la semana
        df_heatmap = df_filtrado.groupby(['dia_semana', 'hora']).size().reset_index(name='count')
        
        # Ordenar días de la semana
        dias_orden = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        df_heatmap['dia_semana'] = pd.Categorical(df_heatmap['dia_semana'], categories=dias_orden, ordered=True)
        df_heatmap = df_heatmap.sort_values('dia_semana')
        
        # Crear pivot table
        pivot_data = df_heatmap.pivot(index='dia_semana', columns='hora', values='count').fillna(0)
        
        fig_heatmap = px.imshow(
            pivot_data,
            labels=dict(x="Hora del Día", y="Día de la Semana", color="Anomalías"),
            title="Heatmap: Anomalías por Día y Hora",
            color_continuous_scale='Reds',
            aspect='auto'
        )
        st.plotly_chart(fig_heatmap, use_container_width=True)
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Distribución por contexto
            df_contexto = df_filtrado['contexto'].value_counts().head(10).reset_index()
            df_contexto.columns = ['contexto', 'count']
            
            fig_contexto = px.pie(
                df_contexto,
                values='count',
                names='contexto',
                title='Top 10 Contextos de Anomalías'
            )
            st.plotly_chart(fig_contexto, use_container_width=True)
        
        with col2:
            # Distribución por ocupación
            fig_ocupacion = px.histogram(
                df_filtrado,
                x='ocupacion_pct',
                nbins=20,
                title='Distribución de Anomalías por Nivel de Ocupación',
                labels={'ocupacion_pct': 'Ocupación (%)', 'count': 'Cantidad'},
                color_discrete_sequence=['red']
            )
            st.plotly_chart(fig_ocupacion, use_container_width=True)
    
    # TAB 4: Contexto Académico
    with tab4:
        st.subheader("Análisis por Contexto Académico")
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Anomalías por periodo académico
            df_periodo = df_filtrado.groupby('periodo_academico').agg({
                'energia_total_kwh': 'sum',
                'ahorro_potencial_kwh': 'sum'
            }).reset_index()
            df_periodo['count'] = df_filtrado.groupby('periodo_academico').size().values
            
            fig_periodo = px.bar(
                df_periodo,
                x='periodo_academico',
                y='count',
                title='Anomalías por Periodo Académico',
                labels={'periodo_academico': 'Periodo', 'count': 'Cantidad'},
                color='ahorro_potencial_kwh',
                color_continuous_scale='RdYlGn_r'
            )
            st.plotly_chart(fig_periodo, use_container_width=True)
        
        with col2:
            # Comparación laborable vs no laborable
            df_laborable = df_filtrado.groupby('es_laborable').agg({
                'energia_total_kwh': 'sum',
                'ahorro_potencial_kwh': 'sum'
            }).reset_index()
            df_laborable['count'] = df_filtrado.groupby('es_laborable').size().values
            df_laborable['tipo'] = df_laborable['es_laborable'].map({True: 'Día Laborable', False: 'Día No Laborable'})
            
            fig_laborable = px.pie(
                df_laborable,
                values='count',
                names='tipo',
                title='Distribución: Días Laborables vs No Laborables',
                color_discrete_sequence=['#FF6B6B', '#4ECDC4']
            )
            st.plotly_chart(fig_laborable, use_container_width=True)
        
        # Eventos especiales
        col1, col2, col3 = st.columns(3)
        
        with col1:
            parciales = df_filtrado[df_filtrado['es_parciales'] == True]
            st.metric("Anomalías en Parciales", len(parciales))
        
        with col2:
            finales = df_filtrado[df_filtrado['es_finales'] == True]
            st.metric("Anomalías en Finales", len(finales))
        
        with col3:
            vacaciones = df_filtrado[df_filtrado['es_vacaciones'] == True]
            st.metric("Anomalías en Vacaciones", len(vacaciones))
    
    # TAB 5: Top Anomalías
    with tab5:
        st.subheader("🎯 Top Anomalías Críticas")
        
        # Top por energía consumida
        st.markdown("### Top 10 por Energía Consumida")
        top_energia = df_filtrado.nlargest(10, 'energia_total_kwh')[
            ['timestamp', 'sede', 'energia_total_kwh', 'consumo_esperado_base', 
             'ahorro_potencial_kwh', 'anomalia_score', 'tipo_anomalia']
        ].reset_index(drop=True)
        
        # Formatear para visualización
        top_energia_display = top_energia.copy()
        top_energia_display['timestamp'] = top_energia_display['timestamp'].dt.strftime('%Y-%m-%d %H:%M')
        top_energia_display['energia_total_kwh'] = top_energia_display['energia_total_kwh'].round(2)
        top_energia_display['consumo_esperado'] = top_energia_display['consumo_esperado'].round(2)
        top_energia_display['ahorro_potencial_kwh'] = top_energia_display['ahorro_potencial_kwh'].round(2)
        top_energia_display['anomalia_score'] = top_energia_display['anomalia_score'].round(3)
        
        st.dataframe(top_energia_display, use_container_width=True)
        
        # Top por score de anomalía
        st.markdown("### Top 10 por Score de Anomalía")
        top_score = df_filtrado.nlargest(10, 'anomalia_score')[
            ['timestamp', 'sede', 'energia_total_kwh', 'consumo_esperado_base', 
             'ahorro_potencial_kwh', 'anomalia_score', 'tipo_anomalia']
        ].reset_index(drop=True)
        
        top_score_display = top_score.copy()
        top_score_display['timestamp'] = top_score_display['timestamp'].dt.strftime('%Y-%m-%d %H:%M')
        top_score_display['energia_total_kwh'] = top_score_display['energia_total_kwh'].round(2)
        top_score_display['consumo_esperado'] = top_score_display['consumo_esperado'].round(2)
        top_score_display['ahorro_potencial_kwh'] = top_score_display['ahorro_potencial_kwh'].round(2)
        top_score_display['anomalia_score'] = top_score_display['anomalia_score'].round(3)
        
        st.dataframe(top_score_display, use_container_width=True)
        
        # Gráfico de top anomalías
        fig_top = px.scatter(
            df_filtrado.nlargest(50, 'energia_total_kwh'),
            x='consumo_esperado_base',
            y='energia_total_kwh',
            size='anomalia_score',
            color='sede',
            hover_data=['timestamp', 'tipo_anomalia', 'ahorro_potencial_kwh'],
            title='Top 50 Anomalías: Consumo Real vs Esperado',
            labels={
                'consumo_esperado_base': 'Consumo Esperado (kWh)',
                'energia_total_kwh': 'Consumo Real (kWh)'
            }
        )
        
        # Añadir línea de referencia
        max_val = max(df_filtrado['energia_total_kwh'].max(), df_filtrado['consumo_esperado_base'].max())
        fig_top.add_trace(
            go.Scatter(
                x=[0, max_val],
                y=[0, max_val],
                mode='lines',
                line=dict(dash='dash', color='gray'),
                name='Consumo Normal',
                showlegend=True
            )
        )
        
        st.plotly_chart(fig_top, use_container_width=True)
    
    # TAB 6: Datos Detallados
    with tab6:
        st.subheader("📋 Datos Detallados")
        
        # Opciones de visualización
        col1, col2, col3 = st.columns(3)
        
        with col1:
            mostrar_filas = st.selectbox(
                "Mostrar filas:",
                [10, 25, 50, 100, 500, "Todas"],
                index=2
            )
        
        with col2:
            ordenar_por = st.selectbox(
                "Ordenar por:",
                ['timestamp', 'energia_total_kwh', 'anomalia_score', 'ahorro_potencial_kwh'],
                index=2
            )
        
        with col3:
            orden = st.radio("Orden:", ['Descendente', 'Ascendente'])
        
        # Preparar datos para mostrar
        df_mostrar = df_filtrado.copy()
        df_mostrar = df_mostrar.sort_values(
            by=ordenar_por,
            ascending=(orden == 'Ascendente')
        )
        
        if mostrar_filas != "Todas":
            df_mostrar = df_mostrar.head(mostrar_filas)
        
        # Formatear timestamp
        df_mostrar['timestamp'] = df_mostrar['timestamp'].dt.strftime('%Y-%m-%d %H:%M')
        
        # Redondear valores numéricos
        cols_redondear = ['energia_total_kwh', 'consumo_esperado_base', 'desviacion_baseline', 
                          'anomalia_score', 'ocupacion_pct', 'ahorro_potencial_kwh']
        for col in cols_redondear:
            if col in df_mostrar.columns:
                df_mostrar[col] = df_mostrar[col].round(3)
        
        st.dataframe(df_mostrar, use_container_width=True, height=500)
        
        # Botón de descarga
        csv = df_filtrado.to_csv(index=False)
        st.download_button(
            label="📥 Descargar datos filtrados (CSV)",
            data=csv,
            file_name=f"anomalias_filtradas_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            mime="text/csv"
        )
        
        # Estadísticas descriptivas
        st.markdown("### Estadísticas Descriptivas")
        stats = df_filtrado[['energia_total_kwh', 'consumo_esperado_base', 'anomalia_score', 
                             'ocupacion_pct', 'ahorro_potencial_kwh']].describe()
        st.dataframe(stats, use_container_width=True)
    
    # Footer con información adicional
    st.markdown("---")
    st.markdown(f"""
    <div style='text-align: center; color: gray;'>
        <p>Dashboard de Análisis de Anomalías Energéticas - UPTC</p>
        <p><strong>Anomalías Reales (Post-Filtrado Estacional)</strong></p>
        <p>Datos filtrados: {len(df_filtrado):,} anomalías | 
        Periodo: {df_filtrado['timestamp'].min().strftime('%Y-%m-%d')} a {df_filtrado['timestamp'].max().strftime('%Y-%m-%d')}</p>
        <p style='font-size: 0.9em;'>Nota: Este reporte excluye patrones estacionales y solo muestra anomalías verdaderas</p>
    </div>
    """, unsafe_allow_html=True)

except FileNotFoundError:
    st.error("❌ Error: No se encontró el archivo 'reporte_anomalias_reales.csv'")
    st.info("""Asegúrate de que el archivo esté en el mismo directorio que este script.
    
    Para generar este archivo, ejecuta:
    ```
    python deteccion_anomalias_con_estacionalidad.py
    ```""")
except Exception as e:
    st.error(f"❌ Error al cargar los datos: {str(e)}")
    st.exception(e)
