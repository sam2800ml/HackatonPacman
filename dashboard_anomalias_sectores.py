"""
Dashboard de Análisis de Anomalías por Sector Energético
Identifica qué sector (comedores, salones, laboratorios, auditorios, oficinas) 
genera consumos anómalos en las sedes UPTC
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
    page_title="Dashboard de Anomalías por Sector - UPTC",
    page_icon="🏢",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Título principal
st.title("🏢 Dashboard de Anomalías por Sector Energético - UPTC")
st.markdown("### Análisis de Anomalías Reales por Sector (Post-Filtrado Estacional)")
st.markdown("---")

# Cargar datos
@st.cache_data
def cargar_datos():
    """Carga anomalías reales y consumos históricos"""
    # Cargar anomalías reales (filtradas por estacionalidad)
    df_anomalias = pd.read_csv('reporte_anomalias_reales.csv')
    df_anomalias['timestamp'] = pd.to_datetime(df_anomalias['timestamp'])
    
    # Cargar consumos históricos
    df_consumos = pd.read_csv('consumos_uptc_hackday/consumos_uptc_imputados.csv')
    df_consumos['timestamp'] = pd.to_datetime(df_consumos['timestamp'])
    
    # Preparar datos temporales para anomalías
    df_anomalias['fecha'] = df_anomalias['timestamp'].dt.date
    df_anomalias['hora'] = df_anomalias['timestamp'].dt.hour
    df_anomalias['mes'] = df_anomalias['timestamp'].dt.month
    df_anomalias['año'] = df_anomalias['timestamp'].dt.year
    
    # Cruzar anomalías con consumos por sectores
    df_merged = df_anomalias.merge(
        df_consumos[['timestamp', 'sede', 'energia_comedor_kwh', 'energia_salones_kwh', 
                     'energia_laboratorios_kwh', 'energia_auditorios_kwh', 'energia_oficinas_kwh']],
        on=['timestamp', 'sede'],
        how='left'
    )
    
    # Identificar sector con mayor consumo para cada anomalía
    sectores = ['energia_comedor_kwh', 'energia_salones_kwh', 'energia_laboratorios_kwh', 
                'energia_auditorios_kwh', 'energia_oficinas_kwh']
    
    # Manejar valores NaN
    for sector in sectores:
        df_merged[sector] = df_merged[sector].fillna(0)
    
    # Calcular sector predominante
    df_merged['sector_mayor_consumo'] = df_merged[sectores].idxmax(axis=1)
    df_merged['consumo_sector_mayor'] = df_merged[sectores].max(axis=1)
    df_merged['pct_sector_mayor'] = (df_merged['consumo_sector_mayor'] / 
                                      df_merged['energia_total_kwh'] * 100).round(2)
    
    # Limpiar nombres de sectores
    sector_nombres = {
        'energia_comedor_kwh': 'Comedor',
        'energia_salones_kwh': 'Salones',
        'energia_laboratorios_kwh': 'Laboratorios',
        'energia_auditorios_kwh': 'Auditorios',
        'energia_oficinas_kwh': 'Oficinas'
    }
    df_merged['sector_principal'] = df_merged['sector_mayor_consumo'].map(sector_nombres)
    
    # Calcular consumo esperado por sector (baseline)
    for sector in sectores:
        sector_nombre = sector.replace('energia_', '').replace('_kwh', '')
        df_merged[f'baseline_{sector_nombre}'] = df_consumos.groupby(['sede', 'hora'])[sector].transform('median')
    
    return df_merged, df_consumos

try:
    df_anomalias, df_consumos = cargar_datos()
    
    # Sidebar - Filtros
    st.sidebar.header("🔍 Filtros de Análisis")
    
    # Filtro por sede
    sedes_disponibles = ['Todas'] + sorted(df_anomalias['sede'].unique().tolist())
    sede_seleccionada = st.sidebar.selectbox("Seleccionar Sede:", sedes_disponibles)
    
    # Filtro por sector
    sectores_disponibles = ['Todos'] + sorted(df_anomalias['sector_principal'].dropna().unique().tolist())
    sector_seleccionado = st.sidebar.selectbox("Sector Principal:", sectores_disponibles)
    
    # Filtro por mes
    meses_nombres = {
        1: 'Enero', 2: 'Febrero', 3: 'Marzo', 4: 'Abril',
        5: 'Mayo', 6: 'Junio', 7: 'Julio', 8: 'Agosto',
        9: 'Septiembre', 10: 'Octubre', 11: 'Noviembre', 12: 'Diciembre'
    }
    meses_en_datos = sorted(df_anomalias['mes'].unique().tolist())
    meses_disponibles = ['Todos'] + [meses_nombres[m] for m in meses_en_datos]
    mes_seleccionado = st.sidebar.selectbox("Mes:", meses_disponibles)
    
    # Filtro por año
    años_disponibles = ['Todos'] + sorted(df_anomalias['año'].unique().tolist(), reverse=True)
    año_seleccionado = st.sidebar.selectbox("Año:", años_disponibles)
    
    # Filtro por contexto
    st.sidebar.subheader("🎯 Contexto Académico")
    mostrar_vacaciones = st.sidebar.checkbox("Incluir Vacaciones", value=True)
    mostrar_fines_semana = st.sidebar.checkbox("Incluir Fines de Semana", value=True)
    mostrar_festivos = st.sidebar.checkbox("Incluir Festivos", value=True)
    
    # Aplicar filtros
    df_filtrado = df_anomalias.copy()
    
    if sede_seleccionada != 'Todas':
        df_filtrado = df_filtrado[df_filtrado['sede'] == sede_seleccionada]
    
    if sector_seleccionado != 'Todos':
        df_filtrado = df_filtrado[df_filtrado['sector_principal'] == sector_seleccionado]
    
    if mes_seleccionado != 'Todos':
        mes_num = [k for k, v in meses_nombres.items() if v == mes_seleccionado][0]
        df_filtrado = df_filtrado[df_filtrado['mes'] == mes_num]
    
    if año_seleccionado != 'Todos':
        df_filtrado = df_filtrado[df_filtrado['año'] == año_seleccionado]
    
    # Filtros de contexto
    if not mostrar_vacaciones:
        df_filtrado = df_filtrado[~df_filtrado['es_vacaciones'].fillna(False)]
    
    if not mostrar_fines_semana:
        df_filtrado = df_filtrado[~df_filtrado['es_fin_semana'].fillna(False)]
    
    if not mostrar_festivos:
        df_filtrado = df_filtrado[~df_filtrado['es_festivo'].fillna(False)]
    
    # Métricas principales
    st.header("📊 Resumen Ejecutivo por Sectores")
    col1, col2, col3, col4, col5 = st.columns(5)
    
    with col1:
        st.metric(
            "Total Anomalías",
            f"{len(df_filtrado):,}"
        )
    
    with col2:
        energia_anomala = df_filtrado['energia_total_kwh'].sum()
        st.metric(
            "Energía Anómala",
            f"{energia_anomala:,.0f} kWh"
        )
    
    with col3:
        if len(df_filtrado) > 0:
            sector_critico = df_filtrado['sector_principal'].mode()[0] if len(df_filtrado['sector_principal'].mode()) > 0 else "N/A"
        else:
            sector_critico = "N/A"
        st.metric(
            "Sector Más Crítico",
            sector_critico
        )
    
    with col4:
        ahorro_potencial = df_filtrado['ahorro_potencial_kwh'].sum()
        st.metric(
            "Ahorro Potencial",
            f"{ahorro_potencial:,.0f} kWh"
        )
    
    with col5:
        pct_promedio = df_filtrado['pct_sector_mayor'].mean()
        st.metric(
            "% Sector Principal",
            f"{pct_promedio:.1f}%"
        )
    
    st.markdown("---")
    
    # Tabs para diferentes visualizaciones
    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
        "🏢 Análisis por Sector",
        "📊 Comparativa Sectores",
        "🕐 Patrones Temporales",
        "🎯 Anomalías Críticas",
        "📈 Tendencias",
        "📋 Datos Detallados"
    ])
    
    # TAB 1: Análisis por Sector
    with tab1:
        st.subheader("Distribución de Anomalías por Sector")
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Cantidad de anomalías por sector
            df_sector = df_filtrado.groupby('sector_principal').size().reset_index(name='count')
            df_sector = df_sector.sort_values('count', ascending=False)
            
            fig_sector = px.bar(
                df_sector,
                x='sector_principal',
                y='count',
                title='Cantidad de Anomalías por Sector',
                labels={'sector_principal': 'Sector', 'count': 'Cantidad'},
                color='count',
                color_continuous_scale='Reds',
                text='count'
            )
            fig_sector.update_traces(textposition='outside')
            st.plotly_chart(fig_sector, use_container_width=True)
        
        with col2:
            # Distribución porcentual
            fig_pie = px.pie(
                df_sector,
                values='count',
                names='sector_principal',
                title='Distribución Porcentual de Anomalías',
                hole=0.4
            )
            st.plotly_chart(fig_pie, use_container_width=True)
        
        # Energía consumida por sector en anomalías
        st.markdown("### Energía Total Anómala por Sector")
        
        sectores_cols = ['energia_comedor_kwh', 'energia_salones_kwh', 
                        'energia_laboratorios_kwh', 'energia_auditorios_kwh', 
                        'energia_oficinas_kwh']
        
        energia_por_sector = {}
        for col in sectores_cols:
            sector_nombre = col.replace('energia_', '').replace('_kwh', '').title()
            energia_por_sector[sector_nombre] = df_filtrado[col].sum()
        
        df_energia_sector = pd.DataFrame(list(energia_por_sector.items()), 
                                         columns=['Sector', 'Energia_kWh'])
        df_energia_sector = df_energia_sector.sort_values('Energia_kWh', ascending=False)
        
        fig_energia = px.bar(
            df_energia_sector,
            x='Sector',
            y='Energia_kWh',
            title='Consumo Energético Anómalo por Sector (kWh)',
            labels={'Energia_kWh': 'Energía (kWh)', 'Sector': 'Sector'},
            color='Energia_kWh',
            color_continuous_scale='RdYlGn_r',
            text='Energia_kWh'
        )
        fig_energia.update_traces(texttemplate='%{text:,.0f}', textposition='outside')
        st.plotly_chart(fig_energia, use_container_width=True)
        
        # Tabla resumen por sector
        st.markdown("### Resumen Estadístico por Sector")
        
        resumen_sectores = []
        for sector in df_filtrado['sector_principal'].unique():
            if pd.notna(sector):
                df_sec = df_filtrado[df_filtrado['sector_principal'] == sector]
                resumen_sectores.append({
                    'Sector': sector,
                    'Anomalías': len(df_sec),
                    'Energía Total (kWh)': df_sec['energia_total_kwh'].sum(),
                    'Energía Promedio (kWh)': df_sec['energia_total_kwh'].mean(),
                    'Score Promedio': df_sec['anomalia_score'].mean(),
                    'Ahorro Potencial (kWh)': df_sec['ahorro_potencial_kwh'].sum()
                })
        
        df_resumen = pd.DataFrame(resumen_sectores)
        df_resumen = df_resumen.round(2)
        st.dataframe(df_resumen, use_container_width=True)
    
    # TAB 2: Comparativa Sectores
    with tab2:
        st.subheader("Análisis Comparativo entre Sectores y Sedes")
        
        # Heatmap: Anomalías por Sede y Sector
        df_heatmap = df_filtrado.groupby(['sede', 'sector_principal']).size().reset_index(name='count')
        pivot_heatmap = df_heatmap.pivot(index='sede', columns='sector_principal', values='count').fillna(0)
        
        fig_heatmap = px.imshow(
            pivot_heatmap,
            labels=dict(x="Sector", y="Sede", color="Anomalías"),
            title="Heatmap: Anomalías por Sede y Sector",
            color_continuous_scale='Reds',
            aspect='auto',
            text_auto=True
        )
        st.plotly_chart(fig_heatmap, use_container_width=True)
        
        # Comparativa de consumo por sede y sector
        col1, col2 = st.columns(2)
        
        with col1:
            # Boxplot de consumo por sector
            sectores_data = []
            for col in sectores_cols:
                sector_nombre = col.replace('energia_', '').replace('_kwh', '').title()
                temp_df = df_filtrado[df_filtrado[col] > 0][['timestamp', col]].copy()
                temp_df['sector'] = sector_nombre
                temp_df['consumo'] = temp_df[col]
                sectores_data.append(temp_df[['sector', 'consumo']])
            
            if sectores_data:
                df_box = pd.concat(sectores_data, ignore_index=True)
                
                fig_box = px.box(
                    df_box,
                    x='sector',
                    y='consumo',
                    title='Distribución de Consumo por Sector',
                    labels={'consumo': 'Consumo (kWh)', 'sector': 'Sector'},
                    color='sector'
                )
                st.plotly_chart(fig_box, use_container_width=True)
        
        with col2:
            # Proporción de cada sector en el consumo total
            df_proporcion = df_filtrado.groupby('sede').agg({
                'energia_comedor_kwh': 'sum',
                'energia_salones_kwh': 'sum',
                'energia_laboratorios_kwh': 'sum',
                'energia_auditorios_kwh': 'sum',
                'energia_oficinas_kwh': 'sum'
            }).reset_index()
            
            # Convertir a formato largo
            df_prop_long = df_proporcion.melt(
                id_vars='sede',
                value_vars=['energia_comedor_kwh', 'energia_salones_kwh', 
                           'energia_laboratorios_kwh', 'energia_auditorios_kwh', 
                           'energia_oficinas_kwh'],
                var_name='sector',
                value_name='energia'
            )
            df_prop_long['sector'] = df_prop_long['sector'].str.replace('energia_', '').str.replace('_kwh', '').str.title()
            
            fig_stack = px.bar(
                df_prop_long,
                x='sede',
                y='energia',
                color='sector',
                title='Composición de Consumo Anómalo por Sede',
                labels={'energia': 'Energía (kWh)', 'sede': 'Sede'},
                barmode='stack'
            )
            st.plotly_chart(fig_stack, use_container_width=True)
    
    # TAB 3: Patrones Temporales
    with tab3:
        st.subheader("Patrones Temporales de Anomalías por Sector")
        
        # Anomalías por hora y sector
        df_hora_sector = df_filtrado.groupby(['hora', 'sector_principal']).size().reset_index(name='count')
        
        fig_hora = px.line(
            df_hora_sector,
            x='hora',
            y='count',
            color='sector_principal',
            title='Anomalías por Hora del Día y Sector',
            labels={'hora': 'Hora', 'count': 'Cantidad', 'sector_principal': 'Sector'},
            markers=True
        )
        st.plotly_chart(fig_hora, use_container_width=True)
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Anomalías por mes y sector
            df_mes_sector = df_filtrado.groupby(['mes', 'sector_principal']).size().reset_index(name='count')
            df_mes_sector['mes_nombre'] = df_mes_sector['mes'].map(meses_nombres)
            
            fig_mes = px.bar(
                df_mes_sector,
                x='mes_nombre',
                y='count',
                color='sector_principal',
                title='Anomalías por Mes y Sector',
                labels={'mes_nombre': 'Mes', 'count': 'Cantidad', 'sector_principal': 'Sector'},
                barmode='group'
            )
            st.plotly_chart(fig_mes, use_container_width=True)
        
        with col2:
            # Consumo promedio por hora y sector (top 3 sectores)
            top_sectores = df_filtrado['sector_principal'].value_counts().head(3).index.tolist()
            df_consumo_hora = df_filtrado[df_filtrado['sector_principal'].isin(top_sectores)]
            
            df_consumo_prom = df_consumo_hora.groupby(['hora', 'sector_principal'])['energia_total_kwh'].mean().reset_index()
            
            fig_consumo = px.line(
                df_consumo_prom,
                x='hora',
                y='energia_total_kwh',
                color='sector_principal',
                title=f'Consumo Promedio por Hora (Top 3 Sectores)',
                labels={'hora': 'Hora', 'energia_total_kwh': 'Consumo Promedio (kWh)', 
                       'sector_principal': 'Sector'},
                markers=True
            )
            st.plotly_chart(fig_consumo, use_container_width=True)
    
    # TAB 4: Anomalías Críticas
    with tab4:
        st.subheader("🎯 Anomalías Más Críticas por Sector")
        
        # Selector de sector para análisis detallado
        sector_analizar = st.selectbox(
            "Seleccionar sector para análisis detallado:",
            sorted(df_filtrado['sector_principal'].dropna().unique().tolist())
        )
        
        df_sector_detalle = df_filtrado[df_filtrado['sector_principal'] == sector_analizar]
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric(
                f"Anomalías en {sector_analizar}",
                f"{len(df_sector_detalle):,}"
            )
        
        with col2:
            st.metric(
                "Energía Total",
                f"{df_sector_detalle['energia_total_kwh'].sum():,.0f} kWh"
            )
        
        with col3:
            st.metric(
                "Ahorro Potencial",
                f"{df_sector_detalle['ahorro_potencial_kwh'].sum():,.0f} kWh"
            )
        
        # Top 20 anomalías del sector
        st.markdown(f"### Top 20 Anomalías en {sector_analizar}")
        
        top_anomalias = df_sector_detalle.nlargest(20, 'energia_total_kwh')[
            ['timestamp', 'sede', 'energia_total_kwh', 'consumo_esperado_base',
             'pct_sector_mayor', 'anomalia_score', 'tipo_anomalia']
        ].copy()
        
        top_anomalias['timestamp'] = top_anomalias['timestamp'].dt.strftime('%Y-%m-%d %H:%M')
        top_anomalias = top_anomalias.round(2)
        
        st.dataframe(top_anomalias, use_container_width=True)
        
        # Gráfico de dispersión: Consumo vs Score
        fig_scatter = px.scatter(
            df_sector_detalle.nlargest(100, 'energia_total_kwh'),
            x='consumo_esperado_base',
            y='energia_total_kwh',
            size='anomalia_score',
            color='sede',
            hover_data=['timestamp', 'tipo_anomalia', 'pct_sector_mayor'],
            title=f'Top 100 Anomalías en {sector_analizar}: Consumo Real vs Esperado',
            labels={
                'consumo_esperado_base': 'Consumo Esperado (kWh)',
                'energia_total_kwh': 'Consumo Real (kWh)',
                'anomalia_score': 'Score'
            }
        )
        
        # Línea de referencia
        max_val = max(df_sector_detalle['energia_total_kwh'].max(), 
                     df_sector_detalle['consumo_esperado_base'].max())
        fig_scatter.add_trace(
            go.Scatter(
                x=[0, max_val],
                y=[0, max_val],
                mode='lines',
                line=dict(dash='dash', color='gray'),
                name='Consumo Normal',
                showlegend=True
            )
        )
        
        st.plotly_chart(fig_scatter, use_container_width=True)
    
    # TAB 5: Tendencias
    with tab5:
        st.subheader("📈 Tendencias de Anomalías por Sector")
        
        # Serie temporal de anomalías por sector
        df_tendencia = df_filtrado.groupby([df_filtrado['timestamp'].dt.to_period('M'), 
                                            'sector_principal']).size().reset_index(name='count')
        df_tendencia['periodo'] = df_tendencia['timestamp'].astype(str)
        
        fig_tendencia = px.line(
            df_tendencia,
            x='periodo',
            y='count',
            color='sector_principal',
            title='Evolución Mensual de Anomalías por Sector',
            labels={'periodo': 'Periodo', 'count': 'Cantidad', 'sector_principal': 'Sector'},
            markers=True
        )
        st.plotly_chart(fig_tendencia, use_container_width=True)
        
        # Energía anómala acumulada por sector
        df_energia_tendencia = df_filtrado.groupby([df_filtrado['timestamp'].dt.to_period('M'), 
                                                     'sector_principal'])['energia_total_kwh'].sum().reset_index()
        df_energia_tendencia['periodo'] = df_energia_tendencia['timestamp'].astype(str)
        
        fig_energia_tend = px.area(
            df_energia_tendencia,
            x='periodo',
            y='energia_total_kwh',
            color='sector_principal',
            title='Energía Anómala Acumulada por Sector (kWh)',
            labels={'periodo': 'Periodo', 'energia_total_kwh': 'Energía (kWh)', 
                   'sector_principal': 'Sector'}
        )
        st.plotly_chart(fig_energia_tend, use_container_width=True)
        
        # Tabla de tendencias
        st.markdown("### Resumen de Tendencias")
        
        # Comparar primer y último periodo
        periodos = sorted(df_filtrado['timestamp'].dt.to_period('M').unique())
        if len(periodos) >= 2:
            primer_periodo = periodos[0]
            ultimo_periodo = periodos[-1]
            
            tendencias = []
            for sector in df_filtrado['sector_principal'].unique():
                if pd.notna(sector):
                    primer = df_filtrado[(df_filtrado['timestamp'].dt.to_period('M') == primer_periodo) & 
                                        (df_filtrado['sector_principal'] == sector)]
                    ultimo = df_filtrado[(df_filtrado['timestamp'].dt.to_period('M') == ultimo_periodo) & 
                                        (df_filtrado['sector_principal'] == sector)]
                    
                    tendencias.append({
                        'Sector': sector,
                        f'Anomalías {primer_periodo}': len(primer),
                        f'Anomalías {ultimo_periodo}': len(ultimo),
                        'Cambio': len(ultimo) - len(primer),
                        'Variación %': ((len(ultimo) - len(primer)) / len(primer) * 100) if len(primer) > 0 else 0
                    })
            
            df_tendencias = pd.DataFrame(tendencias)
            df_tendencias = df_tendencias.round(2)
            st.dataframe(df_tendencias, use_container_width=True)
    
    # TAB 6: Datos Detallados
    with tab6:
        st.subheader("📋 Datos Detallados de Anomalías por Sector")
        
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
                ['timestamp', 'energia_total_kwh', 'anomalia_score', 
                 'ahorro_potencial_kwh', 'pct_sector_mayor'],
                index=1
            )
        
        with col3:
            orden = st.radio("Orden:", ['Descendente', 'Ascendente'])
        
        # Preparar datos para mostrar
        cols_mostrar = ['timestamp', 'sede', 'sector_principal', 'energia_total_kwh', 
                       'consumo_esperado_base', 'consumo_sector_mayor', 'pct_sector_mayor',
                       'anomalia_score', 'ocupacion_pct', 'ahorro_potencial_kwh', 'tipo_anomalia']
        
        df_mostrar = df_filtrado[cols_mostrar].copy()
        df_mostrar = df_mostrar.sort_values(
            by=ordenar_por,
            ascending=(orden == 'Ascendente')
        )
        
        if mostrar_filas != "Todas":
            df_mostrar = df_mostrar.head(mostrar_filas)
        
        # Formatear timestamp
        df_mostrar['timestamp'] = df_mostrar['timestamp'].dt.strftime('%Y-%m-%d %H:%M')
        
        # Redondear valores numéricos
        cols_redondear = ['energia_total_kwh', 'consumo_esperado_base', 'consumo_sector_mayor',
                          'pct_sector_mayor', 'anomalia_score', 'ocupacion_pct', 
                          'ahorro_potencial_kwh']
        for col in cols_redondear:
            if col in df_mostrar.columns:
                df_mostrar[col] = df_mostrar[col].round(2)
        
        st.dataframe(df_mostrar, use_container_width=True, height=500)
        
        # Botones de descarga
        col1, col2 = st.columns(2)
        
        with col1:
            csv = df_filtrado.to_csv(index=False)
            st.download_button(
                label="📥 Descargar anomalías filtradas (CSV)",
                data=csv,
                file_name=f"anomalias_sectores_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                mime="text/csv"
            )
        
        with col2:
            # Descargar resumen por sector
            resumen_csv = df_resumen.to_csv(index=False) if 'df_resumen' in locals() else ""
            if resumen_csv:
                st.download_button(
                    label="📥 Descargar resumen por sector (CSV)",
                    data=resumen_csv,
                    file_name=f"resumen_sectores_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                    mime="text/csv"
                )
        
        # Estadísticas descriptivas
        st.markdown("### Estadísticas Descriptivas por Sector")
        
        cols_stats = ['energia_total_kwh', 'consumo_esperado_base', 'consumo_sector_mayor',
                     'pct_sector_mayor', 'anomalia_score', 'ahorro_potencial_kwh']
        stats = df_filtrado[cols_stats].describe()
        st.dataframe(stats, use_container_width=True)
    
    # Footer
    st.markdown("---")
    st.markdown(f"""
    <div style='text-align: center; color: gray;'>
        <p>Dashboard de Análisis de Anomalías por Sector Energético - UPTC</p>
        <p><strong>Anomalías Reales (Post-Filtrado Estacional)</strong></p>
        <p>Datos filtrados: {len(df_filtrado):,} anomalías | 
        Periodo: {df_filtrado['timestamp'].min().strftime('%Y-%m-%d')} a {df_filtrado['timestamp'].max().strftime('%Y-%m-%d')}</p>
        <p>Sectores analizados: Comedores, Salones, Laboratorios, Auditorios, Oficinas</p>
        <p style='font-size: 0.9em;'>Nota: Este reporte excluye patrones estacionales y solo muestra anomalías verdaderas</p>
    </div>
    """, unsafe_allow_html=True)

except FileNotFoundError as e:
    st.error(f"❌ Error: No se encontraron los archivos necesarios")
    st.info("Asegúrate de que los siguientes archivos existan:")
    st.code("""
    - reporte_anomalias_reales.csv
    - consumos_uptc_hackday/consumos_uptc_imputados.csv
    """)
    st.markdown("""Para generar el archivo de anomalías reales, ejecuta:
    ```bash
    python deteccion_anomalias_con_estacionalidad.py
    ```""")
except Exception as e:
    st.error(f"❌ Error al cargar los datos: {str(e)}")
    st.exception(e)
