"""
Dashboard para Análisis Detallado de Laboratorios por Sede
Permite análisis comparativo entre sedes y validación contextual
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
    page_title="Análisis Comparativo Laboratorios",
    page_icon="🏛️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Título principal
st.title("🏛️ Análisis Comparativo de Laboratorios por Sede")
st.markdown("### Comparación de Consumos y Anomalías entre Sedes")
st.markdown("---")

# Cargar datos de anomalías
@st.cache_data
def cargar_anomalias():
    """Carga el archivo de anomalías más reciente"""
    archivos = glob.glob('anomalias_laboratorios_VALIDAR_*.csv')
    
    if not archivos:
        return None
    
    archivo_mas_reciente = max(archivos, key=os.path.getctime)
    df = pd.read_csv(archivo_mas_reciente)
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    df['fecha'] = df['timestamp'].dt.date
    df['mes'] = df['timestamp'].dt.month
    df['año'] = df['timestamp'].dt.year
    
    return df

# Cargar datos históricos completos
@st.cache_data
def cargar_datos_completos():
    """Carga los datos históricos completos para comparación"""
    try:
        df = pd.read_csv('consumos_uptc_hackday/consumos_uptc_imputados.csv')
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        return df
    except:
        return None

df_anomalias = cargar_anomalias()
df_historico = cargar_datos_completos()

if df_anomalias is None:
    st.error("❌ No se encontró archivo de anomalías")
    st.info("💡 Ejecuta primero el notebook 'analisis_laboratorios_prophet.ipynb'")
    st.stop()

# Sidebar - Configuración
st.sidebar.header("🎯 Configuración de Análisis")

# Selector de sedes para comparar
sedes_disponibles = sorted(df_anomalias['sede'].unique().tolist())
sedes_seleccionadas = st.sidebar.multiselect(
    "Seleccionar sedes para comparar:",
    sedes_disponibles,
    default=sedes_disponibles
)

if len(sedes_seleccionadas) == 0:
    st.warning("⚠️ Selecciona al menos una sede")
    st.stop()

# Filtrar por sedes
df_filtrado = df_anomalias[df_anomalias['sede'].isin(sedes_seleccionadas)]

# Periodo de análisis
st.sidebar.markdown("### 📅 Periodo")
años = sorted(df_filtrado['año'].unique().tolist())
año_sel = st.sidebar.selectbox("Año:", años, index=len(años)-1)

meses_nombres = {
    1: 'Enero', 2: 'Febrero', 3: 'Marzo', 4: 'Abril',
    5: 'Mayo', 6: 'Junio', 7: 'Julio', 8: 'Agosto',
    9: 'Septiembre', 10: 'Octubre', 11: 'Noviembre', 12: 'Diciembre'
}

df_filtrado = df_filtrado[df_filtrado['año'] == año_sel]

# Métricas comparativas por sede
st.header("📊 Comparativa General por Sede")

# Crear métricas en columnas
cols = st.columns(len(sedes_seleccionadas))

for idx, sede in enumerate(sedes_seleccionadas):
    df_sede = df_filtrado[df_filtrado['sede'] == sede]
    
    with cols[idx]:
        st.markdown(f"### {sede}")
        st.metric("Candidatas", f"{len(df_sede):,}")
        st.metric("Ahorro Potencial", f"{df_sede['ahorro_potencial_kwh'].sum():,.0f} kWh")
        st.metric("Desv. Promedio", f"{df_sede['desviacion_pct'].mean():.1f}%")
        
        # Contexto más frecuente
        if len(df_sede) > 0:
            contexto_top = df_sede['contexto'].value_counts().index[0]
            st.info(f"🏷️ Principal: {contexto_top}")

st.markdown("---")

# Tabs para análisis
tab1, tab2, tab3, tab4 = st.tabs([
    "📈 Comparativa Temporal",
    "🔍 Análisis Detallado",
    "🎯 Puntos Críticos",
    "📊 Estadísticas"
])

# TAB 1: Comparativa Temporal
with tab1:
    st.subheader("Evolución Temporal Comparativa")
    
    # Serie temporal comparativa
    df_temp = df_filtrado.groupby(['fecha', 'sede']).agg({
        'energia_laboratorios_kwh': 'sum',
        'prediccion_kwh': 'sum',
        'ahorro_potencial_kwh': 'sum'
    }).reset_index()
    
    col1, col2 = st.columns(2)
    
    with col1:
        # Consumo real vs predicción
        fig = go.Figure()
        
        for sede in sedes_seleccionadas:
            df_sede = df_temp[df_temp['sede'] == sede]
            
            fig.add_trace(go.Scatter(
                x=df_sede['fecha'],
                y=df_sede['energia_laboratorios_kwh'],
                name=f'{sede} - Real',
                mode='lines+markers',
                line=dict(width=2)
            ))
            
            fig.add_trace(go.Scatter(
                x=df_sede['fecha'],
                y=df_sede['prediccion_kwh'],
                name=f'{sede} - Predicción',
                mode='lines',
                line=dict(width=2, dash='dash'),
                opacity=0.6
            ))
        
        fig.update_layout(
            title='Consumo Real vs Predicción Prophet',
            xaxis_title='Fecha',
            yaxis_title='Energía (kWh)',
            height=450,
            hovermode='x unified'
        )
        
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        # Ahorro potencial comparativo
        fig = px.bar(
            df_temp,
            x='fecha',
            y='ahorro_potencial_kwh',
            color='sede',
            title='Ahorro Potencial por Sede',
            labels={'ahorro_potencial_kwh': 'Ahorro (kWh)', 'fecha': 'Fecha'},
            barmode='group'
        )
        fig.update_layout(height=450)
        st.plotly_chart(fig, use_container_width=True)
    
    # Distribución mensual
    st.markdown("#### Distribución Mensual")
    
    df_filtrado['mes_nombre'] = df_filtrado['mes'].map(meses_nombres)
    df_mensual = df_filtrado.groupby(['mes_nombre', 'sede']).agg({
        'ahorro_potencial_kwh': 'sum',
        'energia_laboratorios_kwh': 'count'
    }).reset_index()
    df_mensual.columns = ['Mes', 'Sede', 'Ahorro Total', 'Cantidad']
    
    # Ordenar por mes
    orden_meses = [meses_nombres[i] for i in range(1, 13) if meses_nombres[i] in df_mensual['Mes'].unique()]
    df_mensual['Mes'] = pd.Categorical(df_mensual['Mes'], categories=orden_meses, ordered=True)
    df_mensual = df_mensual.sort_values('Mes')
    
    fig = px.bar(
        df_mensual,
        x='Mes',
        y='Cantidad',
        color='Sede',
        title='Cantidad de Anomalías por Mes',
        barmode='group'
    )
    fig.update_layout(height=400)
    st.plotly_chart(fig, use_container_width=True)

# TAB 2: Análisis Detallado
with tab2:
    st.subheader("Análisis Detallado por Contexto")
    
    # Análisis por contexto y sede
    contexto_sede = df_filtrado.groupby(['contexto', 'sede']).agg({
        'ahorro_potencial_kwh': ['count', 'sum', 'mean'],
        'desviacion_pct': 'mean'
    }).round(2)
    
    contexto_sede.columns = ['Cantidad', 'Ahorro Total', 'Ahorro Promedio', 'Desviación %']
    contexto_sede = contexto_sede.reset_index()
    
    # Visualizaciones por contexto
    contextos = df_filtrado['contexto'].unique()
    
    for contexto in contextos:
        st.markdown(f"#### 🏷️ {contexto.upper()}")
        
        df_contexto = contexto_sede[contexto_sede['contexto'] == contexto]
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            fig = px.bar(
                df_contexto,
                x='sede',
                y='Cantidad',
                title='Cantidad de Casos',
                color='Cantidad',
                color_continuous_scale='Blues'
            )
            fig.update_layout(height=300, showlegend=False)
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            fig = px.bar(
                df_contexto,
                x='sede',
                y='Ahorro Total',
                title='Ahorro Potencial Total (kWh)',
                color='Ahorro Total',
                color_continuous_scale='Oranges'
            )
            fig.update_layout(height=300, showlegend=False)
            st.plotly_chart(fig, use_container_width=True)
        
        with col3:
            fig = px.bar(
                df_contexto,
                x='sede',
                y='Desviación %',
                title='Desviación Promedio (%)',
                color='Desviación %',
                color_continuous_scale='Reds'
            )
            fig.update_layout(height=300, showlegend=False)
            st.plotly_chart(fig, use_container_width=True)

# TAB 3: Puntos Críticos
with tab3:
    st.subheader("🔥 Puntos Críticos Identificados")
    
    # Top anomalías por sede
    for sede in sedes_seleccionadas:
        st.markdown(f"### {sede}")
        
        df_sede = df_filtrado[df_filtrado['sede'] == sede]
        top_5 = df_sede.nlargest(5, 'ahorro_potencial_kwh')
        
        if len(top_5) > 0:
            # Crear tabla formateada
            display_data = top_5[[
                'timestamp', 'hora', 'dia_nombre', 'energia_laboratorios_kwh',
                'prediccion_kwh', 'desviacion_pct', 'ahorro_potencial_kwh', 'contexto'
            ]].copy()
            
            display_data['timestamp'] = display_data['timestamp'].dt.strftime('%Y-%m-%d %H:%M')
            display_data.columns = [
                'Fecha/Hora', 'Hora', 'Día', 'Consumo Real',
                'Predicción', 'Desviación %', 'Ahorro kWh', 'Contexto'
            ]
            
            st.dataframe(
                display_data.style.format({
                    'Consumo Real': '{:.2f}',
                    'Predicción': '{:.2f}',
                    'Desviación %': '{:.1f}',
                    'Ahorro kWh': '{:.2f}'
                }).background_gradient(subset=['Ahorro kWh'], cmap='Reds'),
                use_container_width=True
            )
            
            # Resumen de contextos
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("**Distribución por Contexto:**")
                contexto_counts = df_sede['contexto'].value_counts()
                for ctx, count in contexto_counts.items():
                    pct = (count / len(df_sede) * 100)
                    st.write(f"• {ctx}: {count} ({pct:.1f}%)")
            
            with col2:
                st.markdown("**Horarios Críticos:**")
                horas_criticas = df_sede.nlargest(10, 'ahorro_potencial_kwh')['hora'].value_counts().head(3)
                for hora, count in horas_criticas.items():
                    st.write(f"• {hora:02d}:00 - {count} casos")
        else:
            st.info("No hay anomalías candidatas para esta sede en el periodo seleccionado")
        
        st.markdown("---")

# TAB 4: Estadísticas
with tab4:
    st.subheader("📊 Estadísticas Comparativas")
    
    # Tabla comparativa general
    st.markdown("#### Resumen Estadístico por Sede")
    
    stats_summary = df_filtrado.groupby('sede').agg({
        'energia_laboratorios_kwh': ['count', 'sum', 'mean', 'std', 'min', 'max'],
        'prediccion_kwh': 'mean',
        'desviacion_kwh': ['mean', 'std'],
        'desviacion_pct': ['mean', 'std'],
        'ahorro_potencial_kwh': ['sum', 'mean']
    }).round(2)
    
    stats_summary.columns = [
        'Cantidad', 'Energía Total', 'Energía Media', 'Energía Std',
        'Energía Min', 'Energía Max', 'Predicción Media',
        'Desv. Media kWh', 'Desv. Std kWh', 'Desv. Media %', 'Desv. Std %',
        'Ahorro Total', 'Ahorro Medio'
    ]
    
    st.dataframe(stats_summary, use_container_width=True)
    
    # Distribuciones comparativas
    st.markdown("#### Distribuciones de Desviación Porcentual")
    
    fig = go.Figure()
    
    for sede in sedes_seleccionadas:
        df_sede = df_filtrado[df_filtrado['sede'] == sede]
        
        fig.add_trace(go.Box(
            y=df_sede['desviacion_pct'],
            name=sede,
            boxmean='sd'
        ))
    
    fig.update_layout(
        title='Distribución de Desviaciones por Sede',
        yaxis_title='Desviación (%)',
        height=400
    )
    
    st.plotly_chart(fig, use_container_width=True)
    
    # Correlaciones (si hay datos históricos)
    if df_historico is not None:
        st.markdown("#### Análisis con Datos Históricos")
        
        # Calcular estadísticas históricas por sede
        df_hist_lab = df_historico.groupby('sede')['energia_laboratorios_kwh'].agg([
            'mean', 'std', 'min', 'max'
        ]).round(2)
        df_hist_lab.columns = [
            'Media Histórica', 'Std Histórica', 'Mín Histórico', 'Máx Histórico'
        ]
        
        st.dataframe(df_hist_lab, use_container_width=True)
        
        # Comparación con histórico
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("**Consumo Promedio: Anomalías vs Histórico**")
            
            # Preparar datos para comparación
            comparacion = pd.DataFrame({
                'Sede': sedes_seleccionadas,
                'Promedio Anomalías': [
                    df_filtrado[df_filtrado['sede'] == s]['energia_laboratorios_kwh'].mean() 
                    for s in sedes_seleccionadas
                ],
                'Promedio Histórico': [
                    df_hist_lab.loc[s, 'Media Histórica'] if s in df_hist_lab.index else 0
                    for s in sedes_seleccionadas
                ]
            })
            
            fig = go.Figure(data=[
                go.Bar(name='Anomalías', x=comparacion['Sede'], y=comparacion['Promedio Anomalías']),
                go.Bar(name='Histórico', x=comparacion['Sede'], y=comparacion['Promedio Histórico'])
            ])
            fig.update_layout(barmode='group', height=350)
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            st.markdown("**Diferencia vs Histórico**")
            
            comparacion['Diferencia %'] = (
                (comparacion['Promedio Anomalías'] - comparacion['Promedio Histórico']) / 
                comparacion['Promedio Histórico'] * 100
            ).round(1)
            
            fig = px.bar(
                comparacion,
                x='Sede',
                y='Diferencia %',
                title='Incremento vs Media Histórica',
                color='Diferencia %',
                color_continuous_scale='RdYlGn_r'
            )
            fig.update_layout(height=350)
            st.plotly_chart(fig, use_container_width=True)

# Footer
st.markdown("---")
st.markdown("""
### 💡 Interpretación de Resultados

- **Desviación Positiva Alta**: Consumo muy superior a lo esperado → Prioridad alta para validación
- **Contexto Nocturno/Fin de Semana**: Revisar si hay actividades programadas o equipos encendidos innecesariamente
- **Patrones Repetitivos**: Pueden indicar equipos con fallas o prácticas ineficientes
- **Comparación entre Sedes**: Ayuda a identificar mejores prácticas y oportunidades de mejora

**Próximos pasos:** Validar anomalías candidatas con el personal de cada sede
""")
