"""
Análisis Completo de Anomalías en Consumo Energético de Laboratorios UPTC
==========================================================================

Objetivo:
- Detectar valores anómalos en energia_laboratorios_kwh por sede
- Usar modelo predictivo con TODAS las variables temporales disponibles
- Analizar componentes temporales y cíclicos
- Establecer márgenes de seguridad para clasificar anomalías
- Proponer medidas de ahorro energético

Autor: Análisis UPTC
Fecha: 2026-01-31
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

# Modelos
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
import lightgbm as lgb
from scipy import stats
from statsmodels.tsa.seasonal import seasonal_decompose

# Configuración de visualización
plt.style.use('seaborn-v0_8-whitegrid')
sns.set_palette('husl')
plt.rcParams['figure.figsize'] = (16, 10)

print("="*80)
print("🔬 ANÁLISIS DE ANOMALÍAS EN CONSUMO ENERGÉTICO - LABORATORIOS UPTC")
print("="*80)

# ============================================================================
# 1. CARGA Y EXPLORACIÓN DE DATOS
# ============================================================================

print("\n📊 1. CARGANDO Y EXPLORANDO DATOS...")

df = pd.read_csv('consumos_uptc_hackday/consumos_uptc_imputados.csv')
df['timestamp'] = pd.to_datetime(df['timestamp'])
df = df.sort_values(['sede', 'timestamp']).reset_index(drop=True)

print(f"  ✓ Registros totales: {len(df):,}")
print(f"  ✓ Periodo: {df['timestamp'].min().date()} a {df['timestamp'].max().date()}")
print(f"  ✓ Sedes: {df['sede'].unique().tolist()}")
print(f"  ✓ Rango temporal: {(df['timestamp'].max() - df['timestamp'].min()).days} días")

# Estadísticas generales por sede
print("\n📈 Estadísticas de consumo energético en laboratorios por sede:")
stats_general = df.groupby('sede')['energia_laboratorios_kwh'].agg([
    ('Promedio', 'mean'),
    ('Desv_Std', 'std'),
    ('Mínimo', 'min'),
    ('Q1', lambda x: x.quantile(0.25)),
    ('Mediana', 'median'),
    ('Q3', lambda x: x.quantile(0.75)),
    ('Máximo', 'max')
]).round(2)
print(stats_general)

# Análisis de valores faltantes en variables adicionales
print("\n⚠️  Valores faltantes en variables contextuales:")
missing_cols = ['agua_litros', 'temperatura_exterior_c', 'ocupacion_pct']
for col in missing_cols:
    missing_pct = (df[col].isna().sum() / len(df)) * 100
    print(f"  • {col}: {missing_pct:.1f}% faltantes")

# ============================================================================
# 2. ANÁLISIS EXPLORATORIO POR SEDE
# ============================================================================

print("\n📊 2. ANÁLISIS EXPLORATORIO POR SEDE...")

sedes = df['sede'].unique()

# Análisis de distribución por hora del día
print("\n🕐 Consumo promedio por hora del día (por sede):")
consumo_hora = df.groupby(['sede', 'hora'])['energia_laboratorios_kwh'].mean().unstack(level=0)
print(consumo_hora.round(2))

# Análisis por día de semana
print("\n📅 Consumo promedio por día de semana (por sede):")
consumo_dia = df.groupby(['sede', 'dia_nombre'])['energia_laboratorios_kwh'].mean().unstack(level=0)
dia_orden = ['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado', 'Domingo']
consumo_dia = consumo_dia.reindex(dia_orden)
print(consumo_dia.round(2))

# Análisis por periodo académico
print("\n🎓 Consumo promedio por periodo académico (por sede):")
consumo_periodo = df.groupby(['sede', 'periodo_academico'])['energia_laboratorios_kwh'].mean().unstack(level=0)
print(consumo_periodo.round(2))

# ============================================================================
# 3. ANÁLISIS DE COMPONENTES TEMPORALES Y CÍCLICOS
# ============================================================================

print("\n📊 3. ANÁLISIS DE COMPONENTES TEMPORALES Y CÍCLICOS...")

def analizar_componentes_temporales(df_sede, sede_nombre):
    """Descompone la serie temporal en tendencia, estacionalidad y residuos"""

    print(f"\n  → Analizando {sede_nombre}...")

    # Preparar datos agregados diarios para decomposición
    df_daily = df_sede.groupby(df_sede['timestamp'].dt.date)['energia_laboratorios_kwh'].mean()
    df_daily.index = pd.to_datetime(df_daily.index)
    df_daily = df_daily.sort_index()

    # Rellenar valores faltantes si existen
    df_daily = df_daily.asfreq('D').fillna(method='ffill')

    # Decomposición estacional (aditiva)
    try:
        decomposition = seasonal_decompose(df_daily, model='additive', period=7)

        # Estadísticas de componentes
        trend_strength = 1 - (decomposition.resid.var() / (decomposition.trend.var() + decomposition.resid.var()))
        seasonal_strength = 1 - (decomposition.resid.var() / (decomposition.seasonal.var() + decomposition.resid.var()))

        print(f"     ✓ Fuerza de tendencia: {trend_strength:.3f}")
        print(f"     ✓ Fuerza estacional: {seasonal_strength:.3f}")

        # Detectar anomalías en residuos
        residuos = decomposition.resid.dropna()
        threshold = 3 * residuos.std()
        anomalias_residuos = residuos[np.abs(residuos) > threshold]
        print(f"     ✓ Anomalías detectadas en residuos: {len(anomalias_residuos)}")

        return decomposition

    except Exception as e:
        print(f"     ⚠️  Error en descomposición: {str(e)}")
        return None

# Analizar componentes para cada sede
componentes_por_sede = {}
for sede in sedes:
    df_sede = df[df['sede'] == sede].copy()
    componentes = analizar_componentes_temporales(df_sede, sede)
    if componentes is not None:
        componentes_por_sede[sede] = componentes

# ============================================================================
# 4. PREPARACIÓN DE VARIABLES PARA MODELO PREDICTIVO
# ============================================================================

print("\n🔧 4. PREPARANDO VARIABLES PARA MODELO PREDICTIVO...")

# Variables temporales disponibles
variables_temporales = [
    'hora',
    'dia_semana',
    'mes',
    'trimestre',
    'año',
    'es_fin_semana',
    'es_festivo',
    'es_semana_parciales',
    'es_semana_finales'
]

# Crear variables cíclicas para capturar periodicidad
df['hora_sin'] = np.sin(2 * np.pi * df['hora'] / 24)
df['hora_cos'] = np.cos(2 * np.pi * df['hora'] / 24)
df['mes_sin'] = np.sin(2 * np.pi * df['mes'] / 12)
df['mes_cos'] = np.cos(2 * np.pi * df['mes'] / 12)
df['dia_semana_sin'] = np.sin(2 * np.pi * df['dia_semana'] / 7)
df['dia_semana_cos'] = np.cos(2 * np.pi * df['dia_semana'] / 7)

# Variables adicionales derivadas
df['es_horario_laboral'] = ((df['hora'] >= 7) & (df['hora'] <= 18) &
                             (~df['es_fin_semana'])).astype(int)
df['es_horario_nocturno'] = ((df['hora'] >= 22) | (df['hora'] <= 5)).astype(int)

# Lista completa de features
features = variables_temporales + [
    'hora_sin', 'hora_cos',
    'mes_sin', 'mes_cos',
    'dia_semana_sin', 'dia_semana_cos',
    'es_horario_laboral',
    'es_horario_nocturno'
]

# Codificar periodo_academico
from sklearn.preprocessing import LabelEncoder
le_periodo = LabelEncoder()
df['periodo_academico_encoded'] = le_periodo.fit_transform(df['periodo_academico'].fillna('desconocido'))
features.append('periodo_academico_encoded')

print(f"  ✓ Variables temporales base: {len(variables_temporales)}")
print(f"  ✓ Variables cíclicas creadas: 6 (sin/cos para hora, mes, dia_semana)")
print(f"  ✓ Variables derivadas: 2 (es_horario_laboral, es_horario_nocturno)")
print(f"  ✓ Total features para modelo: {len(features)}")

# ============================================================================
# 5. ENTRENAMIENTO DE MODELO PREDICTIVO POR SEDE
# ============================================================================

print("\n🤖 5. ENTRENANDO MODELOS PREDICTIVOS POR SEDE...")

modelos_por_sede = {}
metricas_por_sede = {}
predicciones_por_sede = {}

MARGEN_SEGURIDAD_PCT = 30  # ±30% para clasificar anomalías

for sede in sedes:
    print(f"\n  {'='*70}")
    print(f"  🏛️  SEDE: {sede}")
    print(f"  {'='*70}")

    # Filtrar datos de la sede
    df_sede = df[df['sede'] == sede].copy()

    # Preparar features y target
    X = df_sede[features].copy()
    y = df_sede['energia_laboratorios_kwh'].copy()

    # Split temporal (80% train, 20% test)
    split_idx = int(len(X) * 0.8)
    X_train, X_test = X[:split_idx], X[split_idx:]
    y_train, y_test = y[:split_idx], y[split_idx:]

    print(f"     📊 Datos entrenamiento: {len(X_train):,} registros")
    print(f"     📊 Datos prueba: {len(X_test):,} registros")

    # Entrenar modelo LightGBM
    print(f"     🔄 Entrenando LightGBM...")

    params = {
        'objective': 'regression',
        'metric': 'rmse',
        'boosting_type': 'gbdt',
        'num_leaves': 31,
        'learning_rate': 0.05,
        'feature_fraction': 0.9,
        'bagging_fraction': 0.8,
        'bagging_freq': 5,
        'verbose': -1,
        'max_depth': 8
    }

    train_data = lgb.Dataset(X_train, label=y_train)
    model = lgb.train(params, train_data, num_boost_round=500)

    # Predicciones en conjunto completo
    y_pred = model.predict(X, num_iteration=model.best_iteration)
    df_sede['prediccion_kwh'] = y_pred

    # Calcular métricas
    y_pred_test = model.predict(X_test, num_iteration=model.best_iteration)
    mae = mean_absolute_error(y_test, y_pred_test)
    rmse = np.sqrt(mean_squared_error(y_test, y_pred_test))
    r2 = r2_score(y_test, y_pred_test)
    mape = np.mean(np.abs((y_test - y_pred_test) / (y_test + 0.01))) * 100

    metricas = {
        'MAE': mae,
        'RMSE': rmse,
        'R2': r2,
        'MAPE': mape
    }

    print(f"     ✓ MAE: {mae:.3f} kWh")
    print(f"     ✓ RMSE: {rmse:.3f} kWh")
    print(f"     ✓ R²: {r2:.3f}")
    print(f"     ✓ MAPE: {mape:.2f}%")

    # Importancia de features (top 10)
    feature_importance = pd.DataFrame({
        'feature': features,
        'importance': model.feature_importance()
    }).sort_values('importance', ascending=False).head(10)

    print(f"\n     🎯 Top 10 variables más importantes:")
    for idx, row in feature_importance.iterrows():
        print(f"        {row['feature']:25s}: {row['importance']:6.0f}")

    # Guardar
    modelos_por_sede[sede] = model
    metricas_por_sede[sede] = metricas
    predicciones_por_sede[sede] = df_sede

# ============================================================================
# 6. DETECCIÓN DE ANOMALÍAS CON MÁRGENES DE SEGURIDAD
# ============================================================================

print(f"\n{'='*80}")
print(f"📊 6. DETECTANDO ANOMALÍAS CON MÁRGENES DE SEGURIDAD (±{MARGEN_SEGURIDAD_PCT}%)")
print(f"{'='*80}")

anomalias_todas = []

for sede in sedes:
    print(f"\n  → {sede}:")

    df_sede = predicciones_por_sede[sede]

    # Calcular márgenes de seguridad
    df_sede['limite_superior'] = df_sede['prediccion_kwh'] * (1 + MARGEN_SEGURIDAD_PCT/100)
    df_sede['limite_inferior'] = df_sede['prediccion_kwh'] * (1 - MARGEN_SEGURIDAD_PCT/100)

    # Detectar anomalías (valores fuera del margen)
    df_sede['es_anomalia'] = (
        (df_sede['energia_laboratorios_kwh'] > df_sede['limite_superior']) |
        (df_sede['energia_laboratorios_kwh'] < df_sede['limite_inferior'])
    )

    # Calcular desviaciones
    df_sede['desviacion_kwh'] = df_sede['energia_laboratorios_kwh'] - df_sede['prediccion_kwh']
    df_sede['desviacion_pct'] = (df_sede['desviacion_kwh'] / (df_sede['prediccion_kwh'] + 0.01)) * 100

    # Clasificar tipo de anomalía
    df_sede['tipo_anomalia'] = 'Normal'
    df_sede.loc[df_sede['energia_laboratorios_kwh'] > df_sede['limite_superior'], 'tipo_anomalia'] = 'Consumo_Excesivo'
    df_sede.loc[df_sede['energia_laboratorios_kwh'] < df_sede['limite_inferior'], 'tipo_anomalia'] = 'Consumo_Bajo'

    # Filtrar solo anomalías de consumo excesivo (para ahorro energético)
    anomalias_sede = df_sede[df_sede['tipo_anomalia'] == 'Consumo_Excesivo'].copy()

    # Calcular ahorro potencial
    anomalias_sede['ahorro_potencial_kwh'] = (
        anomalias_sede['energia_laboratorios_kwh'] - anomalias_sede['limite_superior']
    )

    # Clasificar contexto
    anomalias_sede['contexto'] = 'Horario_Normal'
    anomalias_sede.loc[anomalias_sede['es_horario_nocturno'] == 1, 'contexto'] = 'Horario_Nocturno'
    anomalias_sede.loc[anomalias_sede['es_fin_semana'] == True, 'contexto'] = 'Fin_de_Semana'
    anomalias_sede.loc[anomalias_sede['es_festivo'] == True, 'contexto'] = 'Festivo'

    print(f"     ✓ Anomalías detectadas: {len(anomalias_sede):,} ({len(anomalias_sede)/len(df_sede)*100:.2f}%)")
    print(f"     ✓ Ahorro potencial: {anomalias_sede['ahorro_potencial_kwh'].sum():.2f} kWh")

    # Distribución por contexto
    if len(anomalias_sede) > 0:
        print(f"\n     📊 Distribución por contexto:")
        contexto_dist = anomalias_sede['contexto'].value_counts()
        for ctx, count in contexto_dist.items():
            pct = (count / len(anomalias_sede)) * 100
            ahorro_ctx = anomalias_sede[anomalias_sede['contexto'] == ctx]['ahorro_potencial_kwh'].sum()
            print(f"        • {ctx:20s}: {count:5d} ({pct:5.1f}%) - Ahorro: {ahorro_ctx:8.2f} kWh")

    anomalias_todas.append(anomalias_sede)
    predicciones_por_sede[sede] = df_sede

# Consolidar todas las anomalías
df_anomalias = pd.concat(anomalias_todas, ignore_index=True)

print(f"\n{'='*80}")
print(f"📊 RESUMEN GLOBAL DE ANOMALÍAS")
print(f"{'='*80}")
print(f"  ✓ Total anomalías detectadas: {len(df_anomalias):,}")
print(f"  ✓ Ahorro potencial total: {df_anomalias['ahorro_potencial_kwh'].sum():.2f} kWh")

# ============================================================================
# 7. ANÁLISIS DETALLADO DE ANOMALÍAS POR SEDE
# ============================================================================

print(f"\n{'='*80}")
print(f"📊 7. ANÁLISIS DETALLADO DE ANOMALÍAS POR SEDE")
print(f"{'='*80}")

for sede in sedes:
    anomalias_sede = df_anomalias[df_anomalias['sede'] == sede]

    if len(anomalias_sede) == 0:
        continue

    print(f"\n  {'='*70}")
    print(f"  🏛️  {sede}")
    print(f"  {'='*70}")

    # Top 10 anomalías por ahorro potencial
    top_10 = anomalias_sede.nlargest(10, 'ahorro_potencial_kwh')

    print(f"\n  🔥 Top 10 anomalías con mayor potencial de ahorro:")
    print(f"     {'Fecha':<20} {'Hora':<5} {'Real':<8} {'Pred':<8} {'Desv%':<8} {'Ahorro':<8} {'Contexto':<20}")
    print(f"     {'-'*85}")

    for idx, row in top_10.iterrows():
        fecha_str = row['timestamp'].strftime('%Y-%m-%d')
        print(f"     {fecha_str:<20} {row['hora']:2d}:00 "
              f"{row['energia_laboratorios_kwh']:6.2f}  "
              f"{row['prediccion_kwh']:6.2f}  "
              f"{row['desviacion_pct']:+6.1f}% "
              f"{row['ahorro_potencial_kwh']:6.2f}  "
              f"{row['contexto']}")

    # Patrones de anomalías
    print(f"\n  📈 Patrones identificados:")

    # Por hora del día
    anomalias_por_hora = anomalias_sede.groupby('hora')['ahorro_potencial_kwh'].agg(['count', 'sum']).sort_values('sum', ascending=False).head(5)
    print(f"\n     Horas con mayor ahorro potencial:")
    for hora, row in anomalias_por_hora.iterrows():
        print(f"        {hora:2d}:00 - {row['count']:4.0f} anomalías, {row['sum']:8.2f} kWh")

    # Por día de semana
    anomalias_por_dia = anomalias_sede.groupby('dia_nombre')['ahorro_potencial_kwh'].agg(['count', 'sum']).sort_values('sum', ascending=False).head(5)
    print(f"\n     Días con mayor ahorro potencial:")
    for dia, row in anomalias_por_dia.iterrows():
        print(f"        {dia:<12s} - {row['count']:4.0f} anomalías, {row['sum']:8.2f} kWh")

    # Por mes
    anomalias_por_mes = anomalias_sede.groupby('mes')['ahorro_potencial_kwh'].agg(['count', 'sum']).sort_values('sum', ascending=False).head(5)
    print(f"\n     Meses con mayor ahorro potencial:")
    meses_nombres = {1:'Enero', 2:'Febrero', 3:'Marzo', 4:'Abril', 5:'Mayo', 6:'Junio',
                     7:'Julio', 8:'Agosto', 9:'Septiembre', 10:'Octubre', 11:'Noviembre', 12:'Diciembre'}
    for mes, row in anomalias_por_mes.iterrows():
        print(f"        {meses_nombres[mes]:<12s} - {row['count']:4.0f} anomalías, {row['sum']:8.2f} kWh")

# ============================================================================
# 8. GENERACIÓN DE RECOMENDACIONES
# ============================================================================

print(f"\n{'='*80}")
print(f"💡 8. RECOMENDACIONES PARA AHORRO ENERGÉTICO")
print(f"{'='*80}")

recomendaciones = []

for sede in sedes:
    anomalias_sede = df_anomalias[df_anomalias['sede'] == sede]

    if len(anomalias_sede) == 0:
        continue

    print(f"\n  🏛️  {sede}:")
    print(f"  {'-'*70}")

    ahorro_total = anomalias_sede['ahorro_potencial_kwh'].sum()

    # Análisis por contexto
    contexto_stats = anomalias_sede.groupby('contexto')['ahorro_potencial_kwh'].agg(['count', 'sum'])

    for contexto, row in contexto_stats.sort_values('sum', ascending=False).iterrows():
        ahorro_ctx = row['sum']
        count_ctx = row['count']
        pct_ahorro = (ahorro_ctx / ahorro_total) * 100

        # Generar recomendación específica
        if contexto == 'Horario_Nocturno':
            rec = f"Implementar apagado automático de equipos en horario nocturno (22:00-05:00)"
            impacto = f"{ahorro_ctx:.2f} kWh ({pct_ahorro:.1f}%)"
        elif contexto == 'Fin_de_Semana':
            rec = f"Revisar y optimizar consumo en fines de semana (solo equipos esenciales)"
            impacto = f"{ahorro_ctx:.2f} kWh ({pct_ahorro:.1f}%)"
        elif contexto == 'Festivo':
            rec = f"Establecer protocolo de reducción energética en días festivos"
            impacto = f"{ahorro_ctx:.2f} kWh ({pct_ahorro:.1f}%)"
        else:
            rec = f"Revisar uso de equipos en horario normal (posibles equipos defectuosos o mal uso)"
            impacto = f"{ahorro_ctx:.2f} kWh ({pct_ahorro:.1f}%)"

        prioridad = 'ALTA' if pct_ahorro > 30 else ('MEDIA' if pct_ahorro > 15 else 'BAJA')

        print(f"     [{prioridad:5s}] {rec}")
        print(f"              Impacto: {impacto}, Casos: {count_ctx}")

        recomendaciones.append({
            'sede': sede,
            'contexto': contexto,
            'recomendacion': rec,
            'ahorro_potencial_kwh': ahorro_ctx,
            'casos': count_ctx,
            'prioridad': prioridad
        })

# Guardar recomendaciones
df_recomendaciones = pd.DataFrame(recomendaciones)
df_recomendaciones = df_recomendaciones.sort_values(['prioridad', 'ahorro_potencial_kwh'], ascending=[True, False])

ts = datetime.now().strftime('%Y%m%d_%H%M%S')
archivo_recomendaciones = f"recomendaciones_ahorro_completo_{ts}.csv"
df_recomendaciones.to_csv(archivo_recomendaciones, index=False)

print(f"\n  ✅ Recomendaciones guardadas en: {archivo_recomendaciones}")

# ============================================================================
# 9. EXPORTAR RESULTADOS
# ============================================================================

print(f"\n{'='*80}")
print(f"💾 9. EXPORTANDO RESULTADOS")
print(f"{'='*80}")

# Exportar anomalías detectadas
columnas_export = [
    'sede', 'timestamp', 'hora', 'dia_nombre', 'dia_semana', 'mes',
    'periodo_academico', 'es_fin_semana', 'es_festivo', 'es_semana_parciales',
    'es_semana_finales', 'energia_laboratorios_kwh', 'prediccion_kwh',
    'limite_superior', 'limite_inferior', 'desviacion_kwh', 'desviacion_pct',
    'tipo_anomalia', 'contexto', 'ahorro_potencial_kwh'
]

df_anomalias_export = df_anomalias[columnas_export].copy()
df_anomalias_export = df_anomalias_export.sort_values(['sede', 'ahorro_potencial_kwh'], ascending=[True, False])

archivo_anomalias = f"anomalias_detalladas_{ts}.csv"
df_anomalias_export.to_csv(archivo_anomalias, index=False)

print(f"  ✅ Anomalías exportadas: {archivo_anomalias}")
print(f"     • Total registros: {len(df_anomalias_export):,}")
print(f"     • Ahorro potencial: {df_anomalias_export['ahorro_potencial_kwh'].sum():.2f} kWh")

# Exportar resumen por sede
resumen_sedes = df_anomalias.groupby('sede').agg({
    'ahorro_potencial_kwh': ['count', 'sum', 'mean', 'median', 'max']
}).round(2)
resumen_sedes.columns = ['Anomalias', 'Ahorro_Total_kWh', 'Ahorro_Promedio_kWh', 'Ahorro_Mediana_kWh', 'Ahorro_Max_kWh']

archivo_resumen = f"resumen_sedes_{ts}.csv"
resumen_sedes.to_csv(archivo_resumen)

print(f"  ✅ Resumen por sede: {archivo_resumen}")

# Exportar métricas de modelos
df_metricas = pd.DataFrame(metricas_por_sede).T
archivo_metricas = f"metricas_modelos_{ts}.csv"
df_metricas.to_csv(archivo_metricas)

print(f"  ✅ Métricas de modelos: {archivo_metricas}")

# ============================================================================
# 10. RESUMEN EJECUTIVO
# ============================================================================

print(f"\n{'='*80}")
print(f"📋 RESUMEN EJECUTIVO")
print(f"{'='*80}")

print(f"\n📊 Datos procesados:")
print(f"  • Registros totales: {len(df):,}")
print(f"  • Periodo: {df['timestamp'].min().date()} a {df['timestamp'].max().date()}")
print(f"  • Sedes analizadas: {len(sedes)}")

print(f"\n🤖 Modelos predictivos:")
print(f"  • Algoritmo: LightGBM")
print(f"  • Variables utilizadas: {len(features)}")
print(f"  • Rendimiento promedio R²: {np.mean([m['R2'] for m in metricas_por_sede.values()]):.3f}")

print(f"\n⚠️  Anomalías detectadas:")
print(f"  • Total: {len(df_anomalias):,}")
print(f"  • Margen de seguridad: ±{MARGEN_SEGURIDAD_PCT}%")
print(f"  • Ahorro potencial total: {df_anomalias['ahorro_potencial_kwh'].sum():.2f} kWh")

print(f"\n📁 Archivos generados:")
print(f"  • {archivo_anomalias}")
print(f"  • {archivo_recomendaciones}")
print(f"  • {archivo_resumen}")
print(f"  • {archivo_metricas}")

print(f"\n💡 Siguiente paso:")
print(f"  → Revisar recomendaciones priorizadas en: {archivo_recomendaciones}")
print(f"  → Validar anomalías críticas en: {archivo_anomalias}")
print(f"  → Implementar medidas de ahorro según prioridad")

print(f"\n{'='*80}")
print(f"✅ ANÁLISIS COMPLETADO")
print(f"{'='*80}\n")
