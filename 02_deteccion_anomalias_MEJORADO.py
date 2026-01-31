"""
═══════════════════════════════════════════════════════════════════════════
🔍 DETECTOR DE ANOMALÍAS MEJORADO - AJUSTADO PARA UPTC
═══════════════════════════════════════════════════════════════════════════

Versión optimizada que considera:
- Contexto académico (vacaciones, parciales, finales)
- Festivos y fines de semana
- Ocupación real de las sedes
- Patrones estacionales por mes
- Umbrales adaptativos por contexto

Autor: Sistema de Gestión Energética UPTC
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

plt.style.use('seaborn-v0_8-darkgrid')
sns.set_palette("husl")


class DetectorAnomaliasMejorado:
    """Detector inteligente de anomalías considerando contexto UPTC"""
    
    def __init__(self, df, contamination=0.03):  # Reducido a 3% más conservador
        """
        Args:
            df: DataFrame con datos
            contamination: % esperado de anomalías (3% más conservador)
        """
        self.df = df.copy()
        self.contamination = contamination
        self.anomalias_ml = None
        self.ineficiencias = None
        self.modelo_if = None
        
    def preparar_features_contextuales(self):
        """Prepara features considerando el contexto académico"""
        
        print("\n" + "="*70)
        print("🔧 PREPARANDO FEATURES CONTEXTUALES")
        print("="*70)
        
        # Features temporales cíclicas (como en tu modelo)
        self.df['hora_sin'] = np.sin(2 * np.pi * self.df['hora'] / 24)
        self.df['hora_cos'] = np.cos(2 * np.pi * self.df['hora'] / 24)
        self.df['dia_sin'] = np.sin(2 * np.pi * self.df['dia_semana'] / 7)
        self.df['dia_cos'] = np.cos(2 * np.pi * self.df['dia_semana'] / 7)
        self.df['mes_sin'] = np.sin(2 * np.pi * self.df['mes'] / 12)
        self.df['mes_cos'] = np.cos(2 * np.pi * self.df['mes'] / 12)
        
        # Features de calendario
        self.df['es_laborable'] = (~self.df['es_fin_semana']) & (~self.df['es_festivo'])
        self.df['es_horario_laboral'] = ((self.df['hora'] >= 7) & (self.df['hora'] <= 18)).astype(int)
        self.df['es_noche'] = ((self.df['hora'] >= 22) | (self.df['hora'] <= 5)).astype(int)
        
        # Contexto académico específico
        self.df['es_vacaciones'] = self.df['periodo_academico'].str.contains('vacaciones', case=False, na=False)
        self.df['es_parciales'] = self.df['es_semana_parciales'].astype(bool)
        self.df['es_finales'] = self.df['es_semana_finales'].astype(bool)
        
        # Ratios normalizados por ocupación
        self.df['consumo_por_ocupacion'] = (
            self.df['energia_total_kwh'] / (self.df['ocupacion_pct'] + 1)  # +1 para evitar div/0
        )
        
        # Baseline esperado según contexto
        self.df['consumo_esperado'] = self._calcular_baseline_contextual()
        self.df['desviacion_baseline'] = (
            (self.df['energia_total_kwh'] - self.df['consumo_esperado']) / 
            (self.df['consumo_esperado'] + 0.1)
        )
        
        print(f"✅ Features contextuales preparados")
        print(f"   Columnas totales: {len(self.df.columns)}")
        
    def _calcular_baseline_contextual(self):
        """Calcula consumo baseline esperado según contexto"""
        
        baseline = pd.Series(index=self.df.index, dtype=float)
        
        for sede in self.df['sede'].unique():
            mask_sede = self.df['sede'] == sede
            df_sede = self.df[mask_sede].copy()
            
            # Calcular baseline por contexto
            for idx, row in df_sede.iterrows():
                # Contexto: vacaciones
                if row['es_vacaciones']:
                    similar = df_sede[
                        (df_sede['es_vacaciones']) &
                        (df_sede['hora'] == row['hora']) &
                        (df_sede['dia_semana'] == row['dia_semana'])
                    ]['energia_total_kwh']
                
                # Contexto: fin de semana
                elif row['es_fin_semana']:
                    similar = df_sede[
                        (df_sede['es_fin_semana']) &
                        (df_sede['hora'] == row['hora']) &
                        (~df_sede['es_vacaciones'])
                    ]['energia_total_kwh']
                
                # Contexto: festivo
                elif row['es_festivo']:
                    similar = df_sede[
                        (df_sede['es_festivo']) &
                        (df_sede['hora'] == row['hora'])
                    ]['energia_total_kwh']
                
                # Contexto: semana de exámenes
                elif row['es_parciales'] or row['es_finales']:
                    similar = df_sede[
                        ((df_sede['es_parciales']) | (df_sede['es_finales'])) &
                        (df_sede['hora'] == row['hora']) &
                        (df_sede['dia_semana'] == row['dia_semana'])
                    ]['energia_total_kwh']
                
                # Contexto: día laboral normal
                else:
                    similar = df_sede[
                        (df_sede['es_laborable']) &
                        (~df_sede['es_vacaciones']) &
                        (~df_sede['es_parciales']) &
                        (~df_sede['es_finales']) &
                        (df_sede['hora'] == row['hora']) &
                        (df_sede['dia_semana'] == row['dia_semana']) &
                        (df_sede['mes'] == row['mes'])
                    ]['energia_total_kwh']
                
                # Si hay datos similares, usar media; si no, usar media general de esa hora
                if len(similar) > 0:
                    baseline.loc[idx] = similar.median()
                else:
                    baseline.loc[idx] = df_sede[df_sede['hora'] == row['hora']]['energia_total_kwh'].median()
        
        return baseline
    
    def detectar_anomalias_ml_contextual(self):
        """Detección ML considerando contexto"""
        
        print("\n" + "="*70)
        print("🤖 DETECCIÓN DE ANOMALÍAS CON ML CONTEXTUAL")
        print("="*70)
        
        # Features para el modelo
        features = [
            'hora_sin', 'hora_cos', 'dia_sin', 'dia_cos', 'mes_sin', 'mes_cos',
            'temperatura_exterior_c', 'ocupacion_pct',
            'es_laborable', 'es_horario_laboral', 'es_noche',
            'es_vacaciones', 'es_parciales', 'es_finales',
            'consumo_por_ocupacion', 'desviacion_baseline'
        ]
        
        # Agregar consumo solo para contexto, no para clasificación directa
        features_consumo = ['energia_total_kwh']
        
        X = self.df[features + features_consumo].copy()
        
        # Normalizar
        scaler = StandardScaler()
        X_scaled = scaler.fit_transform(X)
        
        # Entrenar con menor contaminación
        print(f"📊 Entrenando Isolation Forest (contamination={self.contamination})...")
        self.modelo_if = IsolationForest(
            contamination=self.contamination,
            random_state=42,
            n_estimators=150,  # Más árboles para mejor detección
            max_samples='auto',
            n_jobs=-1
        )
        
        predicciones = self.modelo_if.fit_predict(X_scaled)
        scores = self.modelo_if.score_samples(X_scaled)
        
        self.df['anomalia_ml'] = (predicciones == -1)
        self.df['anomalia_score'] = -scores
        
        # Filtrar falsos positivos por contexto
        self.df['anomalia_ml_ajustada'] = self.df['anomalia_ml'].copy()
        
        # No considerar anomalías en:
        # 1. Vacaciones (consumo bajo es esperado)
        mask_vacaciones_bajo = (
            (self.df['es_vacaciones']) & 
            (self.df['energia_total_kwh'] < self.df['consumo_esperado'])
        )
        self.df.loc[mask_vacaciones_bajo, 'anomalia_ml_ajustada'] = False
        
        # 2. Fines de semana con baja ocupación (esperado)
        mask_fds_bajo = (
            (self.df['es_fin_semana']) &
            (self.df['ocupacion_pct'] < 10) &
            (self.df['energia_total_kwh'] < self.df['consumo_esperado'] * 1.2)
        )
        self.df.loc[mask_fds_bajo, 'anomalia_ml_ajustada'] = False
        
        # 3. Festivos (patrón esperado)
        mask_festivos = (
            (self.df['es_festivo']) &
            (self.df['energia_total_kwh'] < self.df['consumo_esperado'] * 1.3)
        )
        self.df.loc[mask_festivos, 'anomalia_ml_ajustada'] = False
        
        # Estadísticas
        n_anomalias_raw = self.df['anomalia_ml'].sum()
        n_anomalias_ajustadas = self.df['anomalia_ml_ajustada'].sum()
        n_filtradas = n_anomalias_raw - n_anomalias_ajustadas
        
        print(f"\n📈 Resultados:")
        print(f"   Anomalías detectadas (raw): {n_anomalias_raw:,}")
        print(f"   Falsos positivos filtrados: {n_filtradas:,}")
        print(f"   Anomalías reales: {n_anomalias_ajustadas:,} ({n_anomalias_ajustadas/len(self.df)*100:.2f}%)")
        
        # Top anomalías reales
        top_anomalias = self.df[self.df['anomalia_ml_ajustada']].nlargest(10, 'anomalia_score')
        
        print(f"\n🔴 Top 10 anomalías más severas (ajustadas):")
        for idx, row in top_anomalias.iterrows():
            contexto = self._describir_contexto(row)
            print(f"   • {row['timestamp']} | {row['sede']} | {contexto}")
            print(f"     Consumo: {row['energia_total_kwh']:.2f} kWh | Esperado: {row['consumo_esperado']:.2f} kWh | Score: {row['anomalia_score']:.3f}")
        
        self.anomalias_ml = self.df[self.df['anomalia_ml_ajustada']].copy()
        return self.df
    
    def _describir_contexto(self, row):
        """Describe el contexto de un registro"""
        contextos = []
        if row['es_vacaciones']:
            contextos.append("Vacaciones")
        if row['es_festivo']:
            contextos.append("Festivo")
        if row['es_fin_semana']:
            contextos.append("Fin de semana")
        if row['es_parciales']:
            contextos.append("Semana de parciales")
        if row['es_finales']:
            contextos.append("Semana de finales")
        if not contextos:
            contextos.append(f"{row['dia_nombre']} {int(row['hora'])}:00h")
        
        return " | ".join(contextos) + f" | Ocup: {row['ocupacion_pct']:.0f}%"
    
    def detectar_ineficiencias_inteligentes(self):
        """Detección de ineficiencias considerando contexto académico"""
        
        print("\n" + "="*70)
        print("📋 DETECCIÓN INTELIGENTE DE INEFICIENCIAS")
        print("="*70)
        
        ineficiencias = []
        
        for sede in self.df['sede'].unique():
            df_sede = self.df[self.df['sede'] == sede]
            
            # REGLA 1: Alto consumo nocturno en días laborables NO en exámenes
            consumo_noche_laboral = df_sede[
                (df_sede['es_noche']) &
                (df_sede['es_laborable']) &
                (~df_sede['es_parciales']) &
                (~df_sede['es_finales']) &
                (~df_sede['es_vacaciones'])
            ]
            
            if len(consumo_noche_laboral) > 0:
                # Separar por sectores
                for sector in ['salones', 'oficinas', 'laboratorios']:
                    col = f'energia_{sector}_kwh'
                    consumo_sector = consumo_noche_laboral[col]
                    percentil_90 = consumo_sector.quantile(0.90)
                    
                    casos = consumo_noche_laboral[consumo_noche_laboral[col] > percentil_90]
                    
                    if len(casos) > 5:  # Al menos 5 casos
                        ahorro_unitario = (casos[col] - consumo_sector.median()).mean()
                        ahorro_total = ahorro_unitario * len(casos)
                        
                        ineficiencias.append({
                            'sede': sede,
                            'tipo': f'{sector}_noche_laboral',
                            'n_casos': len(casos),
                            'descripcion': f'{sector.title()} con consumo nocturno alto en días laborales',
                            'severidad': 'alta' if ahorro_total > 100 else 'media',
                            'ahorro_potencial_kwh': ahorro_total,
                            'recomendacion': f'Implementar apagado automático en {sector} después de las 22:00h'
                        })
            
            # REGLA 2: Alto consumo en vacaciones (debería ser mínimo)
            consumo_vacaciones = df_sede[df_sede['es_vacaciones']]
            
            if len(consumo_vacaciones) > 0:
                # Comparar con baseline mínimo esperado (20% del promedio laboral)
                consumo_laboral_medio = df_sede[df_sede['es_laborable']]['energia_total_kwh'].median()
                baseline_vacaciones = consumo_laboral_medio * 0.20
                
                casos_altos = consumo_vacaciones[
                    consumo_vacaciones['energia_total_kwh'] > baseline_vacaciones * 1.5
                ]
                
                if len(casos_altos) > 10:
                    ahorro_total = (casos_altos['energia_total_kwh'] - baseline_vacaciones).sum()
                    
                    ineficiencias.append({
                        'sede': sede,
                        'tipo': 'consumo_vacaciones_alto',
                        'n_casos': len(casos_altos),
                        'descripcion': f'Consumo en vacaciones 50% superior al mínimo esperado',
                        'severidad': 'alta',
                        'ahorro_potencial_kwh': ahorro_total,
                        'recomendacion': 'Auditar equipos que quedan encendidos durante vacaciones'
                    })
            
            # REGLA 3: Consumo fin de semana vs ocupación
            consumo_fds = df_sede[
                (df_sede['es_fin_semana']) &
                (~df_sede['es_vacaciones'])
            ]
            
            if len(consumo_fds) > 0:
                # Casos con consumo alto pero ocupación baja
                casos_desequilibrio = consumo_fds[
                    (consumo_fds['consumo_por_ocupacion'] > consumo_fds['consumo_por_ocupacion'].quantile(0.85)) &
                    (consumo_fds['ocupacion_pct'] < 15)
                ]
                
                if len(casos_desequilibrio) > 10:
                    ahorro_total = (casos_desequilibrio['energia_total_kwh'] * 0.4).sum()
                    
                    ineficiencias.append({
                        'sede': sede,
                        'tipo': 'fds_ocupacion_baja',
                        'n_casos': len(casos_desequilibrio),
                        'descripcion': f'Alto consumo en fines de semana con ocupación < 15%',
                        'severidad': 'media',
                        'ahorro_potencial_kwh': ahorro_total,
                        'recomendacion': 'Ajustar sistemas HVAC y apagar áreas no utilizadas en fin de semana'
                    })
            
            # REGLA 4: Comportamiento en exámenes
            consumo_examenes = df_sede[
                (df_sede['es_parciales']) | (df_sede['es_finales'])
            ]
            
            if len(consumo_examenes) > 0:
                # El consumo en exámenes debería ser similar o menor al laboral normal
                # (menos clases, solo evaluaciones)
                consumo_laboral = df_sede[
                    (df_sede['es_laborable']) &
                    (~df_sede['es_parciales']) &
                    (~df_sede['es_finales'])
                ]['energia_total_kwh'].median()
                
                consumo_examenes_medio = consumo_examenes['energia_total_kwh'].median()
                
                if consumo_examenes_medio > consumo_laboral * 1.15:
                    n_horas_examenes = len(consumo_examenes)
                    ahorro = (consumo_examenes_medio - consumo_laboral) * n_horas_examenes
                    
                    ineficiencias.append({
                        'sede': sede,
                        'tipo': 'examenes_consumo_alto',
                        'n_casos': n_horas_examenes,
                        'descripcion': f'Consumo en semanas de exámenes 15% mayor que laboral normal',
                        'severidad': 'baja',
                        'ahorro_potencial_kwh': ahorro,
                        'recomendacion': 'Optimizar uso de espacios durante semanas de exámenes'
                    })
        
        self.ineficiencias = pd.DataFrame(ineficiencias)
        
        # Resumen
        print(f"\n📊 Resumen de ineficiencias detectadas:")
        print(f"   Total: {len(self.ineficiencias)} patrones únicos")
        
        if len(self.ineficiencias) > 0:
            print(f"\n   Por tipo:")
            for tipo, grupo in self.ineficiencias.groupby('tipo'):
                casos_total = grupo['n_casos'].sum()
                ahorro = grupo['ahorro_potencial_kwh'].sum()
                print(f"      • {tipo}: {casos_total:,} casos (Ahorro: {ahorro:.2f} kWh)")
            
            print(f"\n   Por severidad:")
            for sev, grupo in self.ineficiencias.groupby('severidad'):
                print(f"      • {sev.upper()}: {len(grupo)} patrones")
            
            ahorro_total = self.ineficiencias['ahorro_potencial_kwh'].sum()
            print(f"\n💡 Ahorro energético potencial: {ahorro_total:.2f} kWh")
        
        return self.ineficiencias
    
    def visualizar_anomalias_contextuales(self, output_file='anomalias_contextuales.png'):
        """Visualizaciones mejoradas con contexto"""
        
        fig = plt.figure(figsize=(20, 12))
        gs = fig.add_gridspec(3, 3, hspace=0.3, wspace=0.3)
        
        # 1. Serie temporal con anomalías y contexto
        ax1 = fig.add_subplot(gs[0, :2])
        df_plot = self.df.set_index('timestamp').sort_index()
        
        # Plot base
        ax1.scatter(df_plot.index, df_plot['energia_total_kwh'], 
                   s=1, alpha=0.3, c='blue', label='Normal')
        
        # Anomalías
        df_anom = df_plot[df_plot['anomalia_ml_ajustada']]
        ax1.scatter(df_anom.index, df_anom['energia_total_kwh'],
                   s=15, alpha=0.8, c='red', label='Anomalía', zorder=5)
        
        # Marcar períodos especiales
        for periodo, color, alpha in [
            ('es_vacaciones', 'yellow', 0.1),
            ('es_parciales', 'orange', 0.1),
            ('es_finales', 'purple', 0.1)
        ]:
            periodos = df_plot[df_plot[periodo]]
            if len(periodos) > 0:
                ax1.axvspan(periodos.index.min(), periodos.index.max(), 
                           alpha=alpha, color=color)
        
        ax1.set_xlabel('Fecha', fontweight='bold')
        ax1.set_ylabel('Energía (kWh)', fontweight='bold')
        ax1.set_title('Detección de Anomalías con Contexto Académico', fontweight='bold', fontsize=14)
        ax1.legend()
        ax1.grid(True, alpha=0.3)
        
        # 2. Distribución de scores
        ax2 = fig.add_subplot(gs[0, 2])
        ax2.hist(self.df['anomalia_score'], bins=50, alpha=0.7, color='skyblue', edgecolor='black')
        umbral = self.df[self.df['anomalia_ml_ajustada']]['anomalia_score'].min()
        ax2.axvline(umbral, color='red', linestyle='--', linewidth=2, 
                   label=f'Umbral: {umbral:.3f}')
        ax2.set_xlabel('Anomaly Score', fontweight='bold')
        ax2.set_ylabel('Frecuencia', fontweight='bold')
        ax2.set_title('Distribución de Scores', fontweight='bold')
        ax2.legend()
        ax2.grid(True, alpha=0.3, axis='y')
        
        # 3. Anomalías por sede
        ax3 = fig.add_subplot(gs[1, 0])
        if self.anomalias_ml is not None and len(self.anomalias_ml) > 0:
            anom_sede = self.anomalias_ml.groupby('sede').size().sort_values(ascending=True)
            colors = plt.cm.Reds(np.linspace(0.4, 0.9, len(anom_sede)))
            anom_sede.plot(kind='barh', ax=ax3, color=colors)
            ax3.set_xlabel('Número de Anomalías', fontweight='bold')
            ax3.set_title('Anomalías por Sede', fontweight='bold')
            ax3.grid(True, alpha=0.3, axis='x')
        
        # 4. Ineficiencias por tipo
        ax4 = fig.add_subplot(gs[1, 1])
        if self.ineficiencias is not None and len(self.ineficiencias) > 0:
            inef_tipo = self.ineficiencias.groupby('tipo')['n_casos'].sum().sort_values(ascending=True)
            colors = plt.cm.YlOrRd(np.linspace(0.4, 0.9, len(inef_tipo)))
            inef_tipo.plot(kind='barh', ax=ax4, color=colors)
            ax4.set_xlabel('Número de Casos', fontweight='bold')
            ax4.set_title('Ineficiencias por Tipo', fontweight='bold')
            ax4.grid(True, alpha=0.3, axis='x')
        
        # 5. Ahorro potencial
        ax5 = fig.add_subplot(gs[1, 2])
        if self.ineficiencias is not None and len(self.ineficiencias) > 0:
            ahorro = self.ineficiencias.groupby('tipo')['ahorro_potencial_kwh'].sum().sort_values(ascending=True)
            colors = ['#ff6b6b' if i == len(ahorro)-1 else '#4ecdc4' for i in range(len(ahorro))]
            ahorro.plot(kind='barh', ax=ax5, color=colors)
            ax5.set_xlabel('Ahorro (kWh)', fontweight='bold')
            ax5.set_title('Ahorro Potencial por Tipo', fontweight='bold')
            ax5.grid(True, alpha=0.3, axis='x')
        
        # 6. Consumo por contexto
        ax6 = fig.add_subplot(gs[2, :])
        contextos = {
            'Laboral Normal': (self.df['es_laborable']) & (~self.df['es_parciales']) & (~self.df['es_finales']) & (~self.df['es_vacaciones']),
            'Fin de Semana': self.df['es_fin_semana'],
            'Vacaciones': self.df['es_vacaciones'],
            'Parciales': self.df['es_parciales'],
            'Finales': self.df['es_finales'],
            'Festivos': self.df['es_festivo']
        }
        
        data_box = []
        labels_box = []
        for nombre, mask in contextos.items():
            consumo = self.df[mask]['energia_total_kwh']
            if len(consumo) > 0:
                data_box.append(consumo)
                labels_box.append(f'{nombre}\n(n={len(consumo)})')
        
        bp = ax6.boxplot(data_box, labels=labels_box, patch_artist=True)
        for patch, color in zip(bp['boxes'], plt.cm.Set3(range(len(data_box)))):
            patch.set_facecolor(color)
        
        ax6.set_ylabel('Energía (kWh)', fontweight='bold')
        ax6.set_title('Distribución de Consumo por Contexto Académico', fontweight='bold', fontsize=14)
        ax6.grid(True, alpha=0.3, axis='y')
        plt.setp(ax6.xaxis.get_majorticklabels(), rotation=45, ha='right')
        
        plt.suptitle('🔍 Análisis de Anomalías y Patrones de Ineficiencia (Ajustado por Contexto)', 
                     fontsize=16, fontweight='bold', y=0.995)
        
        plt.savefig(output_file, dpi=300, bbox_inches='tight')
        print(f"\n💾 Visualización guardada: {output_file}")
        plt.show()
    
    def generar_reporte_contextual(self, output_file='reporte_anomalias_contextual.csv'):
        """Genera reporte con información contextual"""
        
        if self.anomalias_ml is None or len(self.anomalias_ml) == 0:
            print("⚠️ No hay anomalías para reportar")
            return None
        
        # Preparar reporte
        reporte = self.anomalias_ml[[
            'timestamp', 'sede', 'energia_total_kwh', 'consumo_esperado',
            'desviacion_baseline', 'anomalia_score', 'ocupacion_pct',
            'es_laborable', 'es_fin_semana', 'es_festivo', 'es_vacaciones',
            'es_parciales', 'es_finales', 'periodo_academico'
        ]].copy()
        
        # Agregar descripción de contexto
        reporte['contexto'] = reporte.apply(self._describir_contexto, axis=1)
        reporte['tipo_anomalia'] = 'consumo_anomalo_contextual'
        reporte['ahorro_potencial_kwh'] = (
            (reporte['energia_total_kwh'] - reporte['consumo_esperado']) * 0.5
        ).clip(lower=0)
        
        # Agregar ineficiencias
        if self.ineficiencias is not None and len(self.ineficiencias) > 0:
            inef_export = self.ineficiencias.copy()
            # Expandir a registros individuales (aproximado)
            # En práctica, vincularías con timestamps específicos
            inef_export['timestamp'] = datetime.now()
            inef_export['contexto'] = inef_export['descripcion']
            inef_export['tipo_anomalia'] = inef_export['tipo']
        
        reporte = reporte.sort_values(['timestamp', 'sede'])
        reporte.to_csv(output_file, index=False)
        
        print(f"\n💾 Reporte contextual guardado: {output_file}")
        print(f"   Anomalías: {len(reporte):,}")
        print(f"   Ahorro potencial: {reporte['ahorro_potencial_kwh'].sum():,.2f} kWh")
        
        return reporte


def main():
    """Función principal"""
    
    print("="*70)
    print("🔍 DETECTOR DE ANOMALÍAS MEJORADO - AJUSTADO PARA UPTC")
    print("="*70)
    
    # Cargar datos
    print("\n📂 Cargando datos...")
    df = pd.read_csv('consumos_uptc_hackday/consumos_uptc_imputados.csv')
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    print(f"✅ {len(df):,} registros cargados")
    
    # Crear detector mejorado (3% de contaminación)
    detector = DetectorAnomaliasMejorado(df, contamination=0.03)
    
    # Preparar features contextuales
    detector.preparar_features_contextuales()
    
    # Detectar anomalías con contexto
    df_con_anomalias = detector.detectar_anomalias_ml_contextual()
    
    # Detectar ineficiencias inteligentes
    ineficiencias = detector.detectar_ineficiencias_inteligentes()
    
    # Visualizar
    detector.visualizar_anomalias_contextuales()
    
    # Generar reporte
    reporte = detector.generar_reporte_contextual()
    
    print("\n" + "="*70)
    print("✅ DETECCIÓN MEJORADA COMPLETADA")
    print("="*70)
    
    # Comparación con detección original
    print("\n📊 MEJORAS APLICADAS:")
    print("   ✅ Filtrado de falsos positivos en vacaciones")
    print("   ✅ Ajuste por ocupación real")
    print("   ✅ Consideración de períodos de exámenes")
    print("   ✅ Baseline adaptativo por contexto académico")
    print("   ✅ Reducción de contaminación a 3% (más conservador)")
    
    return detector, reporte, ineficiencias


if __name__ == "__main__":
    detector, reporte, ineficiencias = main()
