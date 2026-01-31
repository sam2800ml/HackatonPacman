"""
Generación de Visualizaciones para el Análisis de Anomalías
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

# Configuración
plt.style.use('seaborn-v0_8-whitegrid')
sns.set_palette('husl')

print("=" * 80)
print("📊 GENERANDO VISUALIZACIONES DEL ANÁLISIS DE ANOMALÍAS")
print("=" * 80)

# Cargar datos
df = pd.read_csv('consumos_uptc_hackday/consumos_uptc_imputados.csv')
df['timestamp'] = pd.to_datetime(df['timestamp'])

# Buscar archivos más recientes generados
import glob
archivos_anomalias = sorted(glob.glob('anomalias_detalladas_*.csv'), reverse=True)
archivos_recomendaciones = sorted(glob.glob('recomendaciones_ahorro_completo_*.csv'), reverse=True)

if archivos_anomalias:
    df_anomalias = pd.read_csv(archivos_anomalias[0])
    df_anomalias['timestamp'] = pd.to_datetime(df_anomalias['timestamp'])
    print(f"✓ Cargadas anomalías de: {archivos_anomalias[0]}")
else:
    print("⚠️  No se encontraron archivos de anomalías")
    exit()

if archivos_recomendaciones:
    df_recomendaciones = pd.read_csv(archivos_recomendaciones[0])
    print(f"✓ Cargadas recomendaciones de: {archivos_recomendaciones[0]}")

sedes = df['sede'].unique()

# ============================================================================
# VISUALIZACIÓN 1: Distribución de consumo y anomalías por sede
# ============================================================================

print("\n📊 Generando visualización 1: Distribución por sede...")

fig, axes = plt.subplots(2, 2, figsize=(20, 14))
fig.suptitle('Análisis de Consumo Energético en Laboratorios - Por Sede',
             fontsize=18, fontweight='bold', y=0.995)

for idx, sede in enumerate(sedes):
    ax = axes[idx // 2, idx % 2]

    # Datos de la sede
    df_sede = df[df['sede'] == sede].copy()
    anomalias_sede = df_anomalias[df_anomalias['sede'] == sede]

    # Histograma con distribución
    ax.hist(df_sede['energia_laboratorios_kwh'], bins=50, alpha=0.6,
            color='steelblue', edgecolor='black', label='Normal')

    if len(anomalias_sede) > 0:
        ax.hist(anomalias_sede['energia_laboratorios_kwh'], bins=30, alpha=0.7,
                color='red', edgecolor='darkred', label='Anomalías')

    # Línea vertical de media
    media = df_sede['energia_laboratorios_kwh'].mean()
    ax.axvline(media, color='green', linestyle='--', linewidth=2,
               label=f'Media: {media:.2f} kWh')

    # Estadísticas
    total_anomalias = len(anomalias_sede)
    pct_anomalias = (total_anomalias / len(df_sede)) * 100 if len(df_sede) > 0 else 0
    ahorro_total = anomalias_sede['ahorro_potencial_kwh'].sum() if len(anomalias_sede) > 0 else 0

    ax.set_title(f'{sede}\nAnomalías: {total_anomalias} ({pct_anomalias:.2f}%) | Ahorro: {ahorro_total:.2f} kWh',
                 fontweight='bold', fontsize=13)
    ax.set_xlabel('Consumo Energético (kWh)', fontweight='bold')
    ax.set_ylabel('Frecuencia', fontweight='bold')
    ax.legend()
    ax.grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig('viz_distribucion_sedes.png', dpi=150, bbox_inches='tight')
print("✓ Guardado: viz_distribucion_sedes.png")
plt.close()

# ============================================================================
# VISUALIZACIÓN 2: Patrones temporales de anomalías
# ============================================================================

print("📊 Generando visualización 2: Patrones temporales...")

fig, axes = plt.subplots(2, 2, figsize=(20, 12))
fig.suptitle('Patrones Temporales de Anomalías en Laboratorios',
             fontsize=18, fontweight='bold')

# 2.1: Por hora del día
ax = axes[0, 0]
anomalias_hora = df_anomalias.groupby(['sede', 'hora'])['ahorro_potencial_kwh'].sum().unstack(level=0)
anomalias_hora.plot(kind='bar', ax=ax, width=0.8)
ax.set_title('Ahorro Potencial por Hora del Día', fontweight='bold', fontsize=13)
ax.set_xlabel('Hora del Día', fontweight='bold')
ax.set_ylabel('Ahorro Potencial (kWh)', fontweight='bold')
ax.legend(title='Sede', bbox_to_anchor=(1.05, 1), loc='upper left')
ax.grid(True, alpha=0.3, axis='y')
ax.set_xticklabels(ax.get_xticklabels(), rotation=0)

# 2.2: Por día de semana
ax = axes[0, 1]
dia_orden = ['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado', 'Domingo']
anomalias_dia = df_anomalias.groupby(['sede', 'dia_nombre'])['ahorro_potencial_kwh'].sum().unstack(level=0)
anomalias_dia = anomalias_dia.reindex(dia_orden)
anomalias_dia.plot(kind='bar', ax=ax, width=0.8)
ax.set_title('Ahorro Potencial por Día de la Semana', fontweight='bold', fontsize=13)
ax.set_xlabel('Día de la Semana', fontweight='bold')
ax.set_ylabel('Ahorro Potencial (kWh)', fontweight='bold')
ax.legend(title='Sede', bbox_to_anchor=(1.05, 1), loc='upper left')
ax.grid(True, alpha=0.3, axis='y')
ax.set_xticklabels(ax.get_xticklabels(), rotation=45)

# 2.3: Por mes
ax = axes[1, 0]
anomalias_mes = df_anomalias.groupby(['sede', 'mes'])['ahorro_potencial_kwh'].sum().unstack(level=0)
anomalias_mes.plot(kind='bar', ax=ax, width=0.8)
ax.set_title('Ahorro Potencial por Mes', fontweight='bold', fontsize=13)
ax.set_xlabel('Mes', fontweight='bold')
ax.set_ylabel('Ahorro Potencial (kWh)', fontweight='bold')
ax.legend(title='Sede', bbox_to_anchor=(1.05, 1), loc='upper left')
ax.grid(True, alpha=0.3, axis='y')

# 2.4: Por contexto
ax = axes[1, 1]
contexto_stats = df_anomalias.groupby(['sede', 'contexto'])['ahorro_potencial_kwh'].sum().unstack(level=0)
contexto_stats.plot(kind='barh', ax=ax, width=0.8)
ax.set_title('Ahorro Potencial por Contexto', fontweight='bold', fontsize=13)
ax.set_xlabel('Ahorro Potencial (kWh)', fontweight='bold')
ax.set_ylabel('Contexto', fontweight='bold')
ax.legend(title='Sede', bbox_to_anchor=(1.05, 1), loc='upper left')
ax.grid(True, alpha=0.3, axis='x')

plt.tight_layout()
plt.savefig('viz_patrones_temporales.png', dpi=150, bbox_inches='tight')
print("✓ Guardado: viz_patrones_temporales.png")
plt.close()

# ============================================================================
# VISUALIZACIÓN 3: Serie temporal con anomalías (últimos 90 días)
# ============================================================================

print("📊 Generando visualización 3: Series temporales...")

fig, axes = plt.subplots(4, 1, figsize=(20, 16))
fig.suptitle('Consumo Real vs Predicho - Últimos 90 Días',
             fontsize=18, fontweight='bold', y=0.995)

dias_mostrar = 90

for idx, sede in enumerate(sedes):
    ax = axes[idx]

    # Filtrar últimos 90 días
    df_sede = df[df['sede'] == sede].tail(dias_mostrar * 24)
    anomalias_sede = df_anomalias[
        (df_anomalias['sede'] == sede) &
        (df_anomalias['timestamp'] >= df_sede['timestamp'].min())
    ]

    # Consumo real
    ax.plot(df_sede['timestamp'], df_sede['energia_laboratorios_kwh'],
            'o-', markersize=2, alpha=0.5, color='steelblue',
            linewidth=1, label='Consumo Real')

    # Marcar anomalías
    if len(anomalias_sede) > 0:
        ax.scatter(anomalias_sede['timestamp'],
                   anomalias_sede['energia_laboratorios_kwh'],
                   color='red', s=100, zorder=5, marker='X',
                   linewidths=2, edgecolors='darkred',
                   label=f'Anomalías ({len(anomalias_sede)})')

    # Estadísticas
    ahorro_sede = anomalias_sede['ahorro_potencial_kwh'].sum() if len(anomalias_sede) > 0 else 0

    ax.set_title(f'{sede} - Ahorro Potencial: {ahorro_sede:.2f} kWh',
                 fontweight='bold', fontsize=13)
    ax.set_ylabel('Energía (kWh)', fontweight='bold')
    ax.legend(loc='upper right', fontsize=10)
    ax.grid(True, alpha=0.3)

    # Formato de fecha
    ax.tick_params(axis='x', rotation=45)

axes[-1].set_xlabel('Fecha', fontweight='bold', fontsize=12)
plt.tight_layout()
plt.savefig('viz_series_temporales.png', dpi=150, bbox_inches='tight')
print("✓ Guardado: viz_series_temporales.png")
plt.close()

# ============================================================================
# VISUALIZACIÓN 4: Recomendaciones priorizadas
# ============================================================================

print("📊 Generando visualización 4: Recomendaciones...")

fig, axes = plt.subplots(2, 2, figsize=(20, 14))
fig.suptitle('Recomendaciones Priorizadas para Ahorro Energético',
             fontsize=18, fontweight='bold')

for idx, sede in enumerate(sedes):
    ax = axes[idx // 2, idx % 2]

    # Filtrar recomendaciones de la sede
    rec_sede = df_recomendaciones[df_recomendaciones['sede'] == sede].copy()

    if len(rec_sede) == 0:
        ax.text(0.5, 0.5, 'Sin recomendaciones',
                ha='center', va='center', fontsize=14)
        ax.set_title(sede, fontweight='bold')
        continue

    # Ordenar por ahorro potencial
    rec_sede = rec_sede.sort_values('ahorro_potencial_kwh', ascending=True)

    # Colores por prioridad
    colores = {'ALTA': 'red', 'MEDIA': 'orange', 'BAJA': 'green'}
    colors = [colores.get(p, 'gray') for p in rec_sede['prioridad']]

    # Gráfico de barras horizontal
    y_pos = np.arange(len(rec_sede))
    ax.barh(y_pos, rec_sede['ahorro_potencial_kwh'], color=colors,
            edgecolor='black', linewidth=1.5, alpha=0.7)

    # Etiquetas
    ax.set_yticks(y_pos)
    ax.set_yticklabels(rec_sede['contexto'], fontsize=10)
    ax.set_xlabel('Ahorro Potencial (kWh)', fontweight='bold', fontsize=11)

    # Título con total
    total_ahorro = rec_sede['ahorro_potencial_kwh'].sum()
    ax.set_title(f'{sede}\nAhorro Total: {total_ahorro:.2f} kWh',
                 fontweight='bold', fontsize=13)

    # Leyenda de prioridad
    from matplotlib.patches import Patch
    legend_elements = [
        Patch(facecolor='red', alpha=0.7, label='ALTA'),
        Patch(facecolor='orange', alpha=0.7, label='MEDIA'),
        Patch(facecolor='green', alpha=0.7, label='BAJA')
    ]
    ax.legend(handles=legend_elements, title='Prioridad',
              loc='lower right', fontsize=9)

    ax.grid(True, alpha=0.3, axis='x')

plt.tight_layout()
plt.savefig('viz_recomendaciones.png', dpi=150, bbox_inches='tight')
print("✓ Guardado: viz_recomendaciones.png")
plt.close()

# ============================================================================
# VISUALIZACIÓN 5: Heatmap de anomalías (Hora vs Día)
# ============================================================================

print("📊 Generando visualización 5: Heatmaps...")

fig, axes = plt.subplots(2, 2, figsize=(20, 14))
fig.suptitle('Heatmap de Anomalías - Hora vs Día de la Semana',
             fontsize=18, fontweight='bold')

for idx, sede in enumerate(sedes):
    ax = axes[idx // 2, idx % 2]

    # Filtrar anomalías de la sede
    anomalias_sede = df_anomalias[df_anomalias['sede'] == sede]

    if len(anomalias_sede) == 0:
        ax.text(0.5, 0.5, 'Sin anomalías', ha='center', va='center', fontsize=14)
        ax.set_title(sede, fontweight='bold')
        continue

    # Crear matriz hora x día
    pivot = anomalias_sede.pivot_table(
        values='ahorro_potencial_kwh',
        index='hora',
        columns='dia_semana',
        aggfunc='sum',
        fill_value=0
    )

    # Renombrar columnas a nombres de días
    dia_nombres = ['Lun', 'Mar', 'Mié', 'Jue', 'Vie', 'Sáb', 'Dom']
    pivot.columns = [dia_nombres[int(i)] for i in pivot.columns]

    # Heatmap
    sns.heatmap(pivot, annot=True, fmt='.1f', cmap='YlOrRd',
                cbar_kws={'label': 'Ahorro (kWh)'}, ax=ax,
                linewidths=0.5, linecolor='gray')

    ax.set_title(f'{sede}', fontweight='bold', fontsize=13)
    ax.set_xlabel('Día de la Semana', fontweight='bold')
    ax.set_ylabel('Hora del Día', fontweight='bold')

plt.tight_layout()
plt.savefig('viz_heatmap_anomalias.png', dpi=150, bbox_inches='tight')
print("✓ Guardado: viz_heatmap_anomalias.png")
plt.close()

# ============================================================================
# RESUMEN
# ============================================================================

print("\n" + "=" * 80)
print("✅ VISUALIZACIONES GENERADAS")
print("=" * 80)

print("\n📁 Archivos creados:")
print("  • viz_distribucion_sedes.png - Distribución de consumo y anomalías")
print("  • viz_patrones_temporales.png - Patrones por hora, día, mes y contexto")
print("  • viz_series_temporales.png - Series temporales de últimos 90 días")
print("  • viz_recomendaciones.png - Recomendaciones priorizadas por sede")
print("  • viz_heatmap_anomalias.png - Heatmap de anomalías (hora vs día)")

print("\n" + "=" * 80)
