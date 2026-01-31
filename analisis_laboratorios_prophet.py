"""
Detección de Anomalías en Laboratorios usando Prophet
=====================================================

Análisis por sede de consumos anómalos en energia_laboratorios_kwh
usando Prophet para modelar estacionalidad y fechas especiales del
calendario académico (festivos, parciales, finales).

Objetivo: Identificar consumos inexplicables para proponer acciones
de ahorro energético específicas por sede.
"""

import pandas as pd
import numpy as np
from prophet import Prophet
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

print("="*70)
print("ANÁLISIS DE ANOMALÍAS EN LABORATORIOS - PROPHET")
print("="*70)

# ========================================================================
# 1. CARGAR Y EXPLORAR DATOS
# ========================================================================
print("\n📊 Cargando datos...")
df = pd.read_csv('consumos_uptc_hackday/consumos_uptc_imputados.csv')
df['timestamp'] = pd.to_datetime(df['timestamp'])

print(f"  ✓ Registros totales: {len(df):,}")
print(f"  ✓ Periodo: {df['timestamp'].min()} a {df['timestamp'].max()}")
print(f"  ✓ Sedes: {df['sede'].unique().tolist()}")

# Estadísticas por sede
print("\n📈 Estadísticas de laboratorios por sede:")
stats_sede = df.groupby('sede')['energia_laboratorios_kwh'].describe().round(2)
print(stats_sede[['mean', 'std', '50%', '75%', 'max']])

# ========================================================================
# 2. PREPARAR HOLIDAYS ACADÉMICOS
# ========================================================================
print("\n🗓️  Preparando fechas especiales del calendario académico...")

def crear_holidays_academicos(df):
    """
    Extrae fechas especiales del calendario académico para Prophet
    """
    holidays_list = []
    
    # Festivos colombianos
    festivos = df[df['es_festivo'] == True][['timestamp']].drop_duplicates()
    festivos['holiday'] = 'festivo_colombia'
    festivos = festivos.rename(columns={'timestamp': 'ds'})
    
    # Semanas de parciales
    parciales = df[df['es_semana_parciales'] == True][['timestamp']].drop_duplicates()
    parciales['holiday'] = 'semana_parciales'
    parciales = parciales.rename(columns={'timestamp': 'ds'})
    
    # Semanas de finales
    finales = df[df['es_semana_finales'] == True][['timestamp']].drop_duplicates()
    finales['holiday'] = 'semana_finales'
    finales = finales.rename(columns={'timestamp': 'ds'})
    
    # Combinar todos
    holidays = pd.concat([festivos, parciales, finales], ignore_index=True)
    
    print(f"  ✓ Festivos: {len(festivos)}")
    print(f"  ✓ Semanas parciales: {len(parciales)}")
    print(f"  ✓ Semanas finales: {len(finales)}")
    print(f"  ✓ Total fechas especiales: {len(holidays)}")
    
    return holidays

holidays = crear_holidays_academicos(df)

# ========================================================================
# 3. ENTRENAR PROPHET POR SEDE Y DETECTAR ANOMALÍAS
# ========================================================================
print("\n🤖 Entrenando modelos Prophet por sede...")

sedes = df['sede'].unique()
resultados_anomalias = []
predicciones_all = []

for sede in sedes:
    print(f"\n{'='*70}")
    print(f"SEDE: {sede}")
    print(f"{'='*70}")
    
    # Filtrar datos de la sede
    df_sede = df[df['sede'] == sede].copy()
    df_sede = df_sede.sort_values('timestamp')
    
    # Preparar para Prophet (requiere columnas 'ds' y 'y')
    df_prophet = pd.DataFrame({
        'ds': df_sede['timestamp'],
        'y': df_sede['energia_laboratorios_kwh']
    })
    
    # Agregar regresores (variables temporales)
    df_prophet['hora'] = df_sede['hora'].values
    df_prophet['es_fin_semana'] = df_sede['es_fin_semana'].astype(int).values
    df_prophet['dia_semana'] = df_sede['dia_semana'].values
    
    print(f"  📊 Registros: {len(df_prophet):,}")
    print(f"  📊 Consumo promedio: {df_prophet['y'].mean():.2f} kWh")
    print(f"  📊 Consumo máximo: {df_prophet['y'].max():.2f} kWh")
    
    # Configurar modelo Prophet
    model = Prophet(
        daily_seasonality=True,
        weekly_seasonality=True,
        yearly_seasonality=True,
        holidays=holidays,
        seasonality_mode='multiplicative',  # Para capturar patrones proporcionales
        interval_width=0.95,  # Intervalo de confianza 95%
        changepoint_prior_scale=0.05  # Flexibilidad para cambios de tendencia
    )
    
    # Agregar regresores adicionales
    model.add_regressor('hora')
    model.add_regressor('es_fin_semana')
    model.add_regressor('dia_semana')
    
    # Entrenar modelo
    print("  🔄 Entrenando modelo...")
    model.fit(df_prophet)
    
    # Hacer predicciones sobre los mismos datos
    forecast = model.predict(df_prophet)
    
    # Calcular residuos y detectar anomalías
    df_sede['yhat'] = forecast['yhat'].values
    df_sede['yhat_lower'] = forecast['yhat_lower'].values
    df_sede['yhat_upper'] = forecast['yhat_upper'].values
    
    # Anomalía: valor real fuera del intervalo de confianza
    df_sede['es_anomalia'] = (
        (df_sede['energia_laboratorios_kwh'] < df_sede['yhat_lower']) |
        (df_sede['energia_laboratorios_kwh'] > df_sede['yhat_upper'])
    )
    
    # Calcular magnitud de la anomalía
    df_sede['residuo'] = df_sede['energia_laboratorios_kwh'] - df_sede['yhat']
    df_sede['residuo_pct'] = (df_sede['residuo'] / df_sede['yhat'] * 100).round(1)
    
    # Solo anomalías positivas (exceso de consumo)
    anomalias = df_sede[
        (df_sede['es_anomalia']) & 
        (df_sede['residuo'] > 0)  # Solo excesos
    ].copy()
    
    print(f"  ⚠️  Anomalías detectadas: {len(anomalias)} ({len(anomalias)/len(df_sede)*100:.2f}%)")
    
    if len(anomalias) > 0:
        # Clasificar anomalías
        anomalias['tipo_anomalia'] = 'consumo_excesivo_laboratorio'
        
        # Clasificar por contexto
        anomalias.loc[anomalias['es_fin_semana'] == True, 'tipo_anomalia'] = 'exceso_fin_semana'
        anomalias.loc[(anomalias['hora'] >= 22) | (anomalias['hora'] <= 5), 'tipo_anomalia'] = 'exceso_nocturno'
        anomalias.loc[anomalias['es_festivo'] == True, 'tipo_anomalia'] = 'exceso_festivo'
        
        # Calcular ahorro potencial (diferencia con lo esperado)
        anomalias['ahorro_potencial_kwh'] = anomalias['residuo']
        
        resultados_anomalias.append(anomalias)
        
        print(f"  💰 Ahorro potencial: {anomalias['ahorro_potencial_kwh'].sum():.2f} kWh")
        print(f"\n  📊 Distribución por tipo:")
        print(anomalias['tipo_anomalia'].value_counts().to_string())
        
        # Top 5 anomalías
        top_anomalias = anomalias.nlargest(5, 'ahorro_potencial_kwh')
        print(f"\n  🔥 Top 5 anomalías:")
        for idx, row in top_anomalias.iterrows():
            print(f"     • {row['timestamp']}: {row['energia_laboratorios_kwh']:.2f} kWh "
                  f"(esperado: {row['yhat']:.2f}, +{row['residuo_pct']:.0f}%) "
                  f"- {row['tipo_anomalia']}")
    
    # Guardar predicciones para visualización
    df_sede['sede'] = sede
    predicciones_all.append(df_sede[['timestamp', 'sede', 'energia_laboratorios_kwh', 
                                      'yhat', 'yhat_lower', 'yhat_upper', 'es_anomalia', 'residuo']])

# ========================================================================
# 4. CONSOLIDAR RESULTADOS
# ========================================================================
print("\n" + "="*70)
print("CONSOLIDANDO RESULTADOS")
print("="*70)

if len(resultados_anomalias) > 0:
    df_anomalias = pd.concat(resultados_anomalias, ignore_index=True)
    
    # Ordenar por ahorro potencial
    df_anomalias = df_anomalias.sort_values('ahorro_potencial_kwh', ascending=False)
    
    # Seleccionar columnas relevantes
    columnas_reporte = [
        'timestamp', 'sede', 'energia_laboratorios_kwh', 'yhat', 
        'residuo', 'residuo_pct', 'ahorro_potencial_kwh',
        'tipo_anomalia', 'hora', 'dia_nombre', 'es_fin_semana', 
        'es_festivo', 'es_semana_parciales', 'es_semana_finales',
        'periodo_academico'
    ]
    
    df_anomalias = df_anomalias[columnas_reporte].copy()
    df_anomalias = df_anomalias.rename(columns={
        'yhat': 'consumo_esperado_kwh',
        'residuo': 'exceso_kwh',
        'residuo_pct': 'exceso_pct'
    })
    
    # Guardar reporte
    archivo_reporte = f"anomalias_laboratorios_prophet_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    df_anomalias.to_csv(archivo_reporte, index=False)
    
    print(f"\n✅ Anomalías totales detectadas: {len(df_anomalias):,}")
    print(f"✅ Ahorro potencial total: {df_anomalias['ahorro_potencial_kwh'].sum():.2f} kWh")
    print(f"✅ Reporte guardado: {archivo_reporte}")
    
    # Estadísticas por sede
    print("\n📊 Resumen por sede:")
    resumen = df_anomalias.groupby('sede').agg({
        'ahorro_potencial_kwh': ['count', 'sum', 'mean']
    }).round(2)
    resumen.columns = ['Cantidad', 'Ahorro_Total_kWh', 'Ahorro_Promedio_kWh']
    print(resumen.to_string())
    
    # Distribución por tipo
    print("\n📊 Distribución por tipo de anomalía:")
    dist_tipo = df_anomalias.groupby('tipo_anomalia').agg({
        'ahorro_potencial_kwh': ['count', 'sum']
    }).round(2)
    dist_tipo.columns = ['Cantidad', 'Ahorro_Total_kWh']
    dist_tipo['Porcentaje'] = (dist_tipo['Cantidad'] / len(df_anomalias) * 100).round(1)
    print(dist_tipo.to_string())
    
else:
    print("⚠️  No se detectaron anomalías significativas")

# ========================================================================
# 5. VISUALIZACIONES
# ========================================================================
print("\n📊 Generando visualizaciones...")

df_predicciones = pd.concat(predicciones_all, ignore_index=True)

# Figura 1: Series temporales por sede con anomalías
fig, axes = plt.subplots(4, 1, figsize=(16, 14))
fig.suptitle('Consumo de Laboratorios - Predicciones Prophet y Anomalías', 
             fontsize=16, fontweight='bold')

for idx, sede in enumerate(sedes):
    ax = axes[idx]
    df_sede_plot = df_predicciones[df_predicciones['sede'] == sede]
    
    # Muestra últimos 90 días para mejor visualización
    df_reciente = df_sede_plot.tail(90*24)
    
    # Serie real
    ax.plot(df_reciente['timestamp'], df_reciente['energia_laboratorios_kwh'], 
            'o-', label='Real', markersize=2, alpha=0.6, color='steelblue')
    
    # Predicción
    ax.plot(df_reciente['timestamp'], df_reciente['yhat'], 
            '-', label='Predicción Prophet', linewidth=2, color='orange')
    
    # Intervalo de confianza
    ax.fill_between(df_reciente['timestamp'], 
                     df_reciente['yhat_lower'], 
                     df_reciente['yhat_upper'],
                     alpha=0.2, color='orange', label='IC 95%')
    
    # Anomalías
    anomalias_plot = df_reciente[df_reciente['es_anomalia'] == True]
    if len(anomalias_plot) > 0:
        ax.scatter(anomalias_plot['timestamp'], 
                   anomalias_plot['energia_laboratorios_kwh'],
                   color='red', s=50, zorder=5, label='Anomalías', marker='x')
    
    ax.set_title(f'{sede}', fontweight='bold', fontsize=12)
    ax.set_ylabel('Energía (kWh)', fontsize=10)
    ax.legend(loc='upper right', fontsize=8)
    ax.grid(True, alpha=0.3)

axes[-1].set_xlabel('Fecha', fontsize=10)
plt.tight_layout()
plt.savefig('predicciones_prophet_laboratorios.png', dpi=150, bbox_inches='tight')
print("  ✓ predicciones_prophet_laboratorios.png")

# Figura 2: Distribución de anomalías
if len(resultados_anomalias) > 0:
    fig, axes = plt.subplots(2, 2, figsize=(16, 10))
    fig.suptitle('Análisis de Anomalías en Laboratorios', fontsize=16, fontweight='bold')
    
    # Anomalías por sede
    ax = axes[0, 0]
    anomalias_por_sede = df_anomalias.groupby('sede')['ahorro_potencial_kwh'].sum().sort_values(ascending=True)
    anomalias_por_sede.plot(kind='barh', ax=ax, color='coral')
    ax.set_xlabel('Ahorro Potencial (kWh)', fontsize=10)
    ax.set_title('Ahorro Potencial por Sede', fontweight='bold')
    ax.grid(True, alpha=0.3, axis='x')
    
    # Anomalías por tipo
    ax = axes[0, 1]
    tipo_counts = df_anomalias['tipo_anomalia'].value_counts()
    tipo_counts.plot(kind='bar', ax=ax, color='steelblue')
    ax.set_xlabel('Tipo de Anomalía', fontsize=10)
    ax.set_ylabel('Cantidad', fontsize=10)
    ax.set_title('Distribución por Tipo de Anomalía', fontweight='bold')
    ax.tick_params(axis='x', rotation=45)
    ax.grid(True, alpha=0.3, axis='y')
    
    # Anomalías por hora
    ax = axes[1, 0]
    hora_dist = df_anomalias.groupby('hora')['ahorro_potencial_kwh'].sum()
    hora_dist.plot(kind='bar', ax=ax, color='salmon', width=0.8)
    ax.set_xlabel('Hora del Día', fontsize=10)
    ax.set_ylabel('Ahorro Potencial (kWh)', fontsize=10)
    ax.set_title('Ahorro Potencial por Hora', fontweight='bold')
    ax.grid(True, alpha=0.3, axis='y')
    
    # Anomalías por día de semana
    ax = axes[1, 1]
    dia_orden = ['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado', 'Domingo']
    dia_dist = df_anomalias.groupby('dia_nombre')['ahorro_potencial_kwh'].sum()
    dia_dist = dia_dist.reindex(dia_orden, fill_value=0)
    dia_dist.plot(kind='bar', ax=ax, color='lightseagreen')
    ax.set_xlabel('Día de la Semana', fontsize=10)
    ax.set_ylabel('Ahorro Potencial (kWh)', fontsize=10)
    ax.set_title('Ahorro Potencial por Día', fontweight='bold')
    ax.tick_params(axis='x', rotation=45)
    ax.grid(True, alpha=0.3, axis='y')
    
    plt.tight_layout()
    plt.savefig('analisis_anomalias_laboratorios.png', dpi=150, bbox_inches='tight')
    print("  ✓ analisis_anomalias_laboratorios.png")

# ========================================================================
# 6. RECOMENDACIONES DE AHORRO
# ========================================================================
print("\n" + "="*70)
print("RECOMENDACIONES DE AHORRO ENERGÉTICO")
print("="*70)

if len(resultados_anomalias) > 0:
    recomendaciones = []
    
    for sede in sedes:
        df_sede_anom = df_anomalias[df_anomalias['sede'] == sede]
        
        if len(df_sede_anom) > 0:
            print(f"\n🏛️  SEDE: {sede}")
            print(f"{'─'*70}")
            
            total_ahorro = df_sede_anom['ahorro_potencial_kwh'].sum()
            print(f"💰 Ahorro potencial total: {total_ahorro:.2f} kWh\n")
            
            # Análisis por tipo
            tipos = df_sede_anom['tipo_anomalia'].value_counts()
            
            for tipo in tipos.index:
                df_tipo = df_sede_anom[df_sede_anom['tipo_anomalia'] == tipo]
                ahorro_tipo = df_tipo['ahorro_potencial_kwh'].sum()
                pct_tipo = ahorro_tipo / total_ahorro * 100
                
                print(f"📌 {tipo.upper()}")
                print(f"   Ocurrencias: {len(df_tipo)}")
                print(f"   Ahorro: {ahorro_tipo:.2f} kWh ({pct_tipo:.1f}%)")
                
                # Recomendaciones específicas
                if tipo == 'exceso_nocturno':
                    horas_comunes = df_tipo['hora'].mode().values
                    print(f"   🔴 Acción: Verificar equipos encendidos de noche (horas críticas: {horas_comunes})")
                    print(f"   💡 Implementar apagado automático después de las 22:00")
                    recomendaciones.append({
                        'sede': sede,
                        'tipo': tipo,
                        'accion': 'Apagado automático nocturno (22:00-06:00)',
                        'ahorro_kwh': ahorro_tipo,
                        'prioridad': 'ALTA'
                    })
                    
                elif tipo == 'exceso_fin_semana':
                    print(f"   🔴 Acción: Revisar laboratorios operando sábados/domingos")
                    print(f"   💡 Limitar acceso a laboratorios en fines de semana")
                    recomendaciones.append({
                        'sede': sede,
                        'tipo': tipo,
                        'accion': 'Restricción operación fines de semana',
                        'ahorro_kwh': ahorro_tipo,
                        'prioridad': 'MEDIA'
                    })
                    
                elif tipo == 'exceso_festivo':
                    print(f"   🔴 Acción: Verificar consumo en días festivos")
                    print(f"   💡 Protocolo de cierre en festivos")
                    recomendaciones.append({
                        'sede': sede,
                        'tipo': tipo,
                        'accion': 'Protocolo cierre en festivos',
                        'ahorro_kwh': ahorro_tipo,
                        'prioridad': 'MEDIA'
                    })
                    
                else:
                    print(f"   🔴 Acción: Auditoría de equipos y prácticas en laboratorio")
                    print(f"   💡 Capacitación en uso eficiente de equipos")
                    recomendaciones.append({
                        'sede': sede,
                        'tipo': tipo,
                        'accion': 'Auditoría equipos + capacitación',
                        'ahorro_kwh': ahorro_tipo,
                        'prioridad': 'BAJA'
                    })
                
                print()
    
    # Guardar recomendaciones
    df_recomendaciones = pd.DataFrame(recomendaciones)
    df_recomendaciones = df_recomendaciones.sort_values('ahorro_kwh', ascending=False)
    archivo_recomendaciones = f"recomendaciones_ahorro_laboratorios_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    df_recomendaciones.to_csv(archivo_recomendaciones, index=False)
    print(f"\n✅ Recomendaciones guardadas: {archivo_recomendaciones}")

print("\n" + "="*70)
print("✅ ANÁLISIS COMPLETADO")
print("="*70)
print(f"\n📁 Archivos generados:")
print(f"  • {archivo_reporte}")
print(f"  • {archivo_recomendaciones}")
print(f"  • predicciones_prophet_laboratorios.png")
print(f"  • analisis_anomalias_laboratorios.png")
