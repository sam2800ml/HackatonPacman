"""
═══════════════════════════════════════════════════════════════════════════
🔍 DETECTOR DE ANOMALÍAS MEJORADO V2 - UPTC (CORREGIDO)
═══════════════════════════════════════════════════════════════════════════

Versión corregida con manejo robusto de errores y validación de datos.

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
    
    def __init__(self, df, contamination=0.03):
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
        
        # Validar columnas requeridas
        self._validar_columnas()
        
    def _validar_columnas(self):
        """Valida que existan las columnas necesarias"""
        
        required_cols = [
            'timestamp', 'sede', 'energia_total_kwh', 'hora', 
            'dia_semana', 'mes', 'temperatura_exterior_c', 'ocupacion_pct'
        ]
        
        missing = [col for col in required_cols if col not in self.df.columns]
        if missing:
            raise ValueError(f"Columnas faltantes: {missing}")
        
        # Crear columnas opcionales si no existen
        if 'dia_nombre' not in self.df.columns:
            dias = ['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado', 'Domingo']
            self.df['dia_nombre'] = self.df['dia_semana'].apply(lambda x: dias[int(x)])
        
        if 'es_fin_semana' not in self.df.columns:
            self.df['es_fin_semana'] = self.df['dia_semana'].isin([5, 6])
        
        if 'es_festivo' not in self.df.columns:
            self.df['es_festivo'] = False
        
        if 'periodo_academico' not in self.df.columns:
            self.df['periodo_academico'] = 'regular'
        
        if 'es_semana_parciales' not in self.df.columns:
            self.df['es_semana_parciales'] = False
        
        if 'es_semana_finales' not in self.df.columns:
            self.df['es_semana_finales'] = False
        
        print("✅ Validación de columnas completada")
        
    def preparar_features_contextuales(self):
        """Prepara features considerando el contexto académico"""
        
        print("\n" + "="*70)
        print("🔧 PREPARANDO FEATURES CONTEXTUALES")
        print("="*70)
        
        # Features temporales cíclicas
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
        self.df['es_vacaciones'] = self.df['periodo_academico'].astype(str).str.contains('vacaciones', case=False, na=False)
        self.df['es_parciales'] = self.df['es_semana_parciales'].astype(bool)
        self.df['es_finales'] = self.df['es_semana_finales'].astype(bool)
        
        # Ratios normalizados por ocupación
        self.df['consumo_por_ocupacion'] = (
            self.df['energia_total_kwh'] / (self.df['ocupacion_pct'].replace(0, 0.1) + 1)
        )
        
        # Baseline esperado según contexto
        print("🔄 Calculando baseline contextual...")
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
        
        # Calcular por sede para mejor precisión
        for sede in self.df['sede'].unique():
            mask_sede = self.df['sede'] == sede
            df_sede = self.df[mask_sede].copy()
            
            # Baseline por grupos de contexto
            for contexto_key, contexto_value in [
                ('es_vacaciones', True),
                ('es_festivo', True),
                ('es_fin_semana', True),
                ('es_parciales', True),
                ('es_finales', True)
            ]:
                mask_contexto = df_sede[contexto_key] == contexto_value
                indices_contexto = df_sede[mask_contexto].index
                
                if len(indices_contexto) > 0:
                    # Baseline por hora en este contexto
                    for hora in df_sede[mask_contexto]['hora'].unique():
                        mask_hora = (df_sede[contexto_key] == contexto_value) & (df_sede['hora'] == hora)
                        indices_hora = df_sede[mask_hora].index
                        
                        if len(indices_hora) > 0:
                            baseline.loc[indices_hora] = df_sede[mask_hora]['energia_total_kwh'].median()
            
            # Contexto laboral normal (default)
            mask_normal = (
                df_sede['es_laborable'] &
                (~df_sede['es_vacaciones']) &
                (~df_sede['es_parciales']) &
                (~df_sede['es_finales'])
            )
            indices_normal = df_sede[mask_normal].index
            
            if len(indices_normal) > 0:
                for hora in df_sede[mask_normal]['hora'].unique():
                    mask_hora = mask_normal & (df_sede['hora'] == hora)
                    indices_hora = df_sede[mask_hora].index
                    
                    if len(indices_hora) > 0:
                        baseline.loc[indices_hora] = df_sede[mask_hora]['energia_total_kwh'].median()
        
        # Rellenar NaN con media por hora de la sede
        if baseline.isna().any():
            for sede in self.df['sede'].unique():
                mask_sede = self.df['sede'] == sede
                for hora in self.df['hora'].unique():
                    mask = mask_sede & (self.df['hora'] == hora) & baseline.isna()
                    if mask.any():
                        baseline.loc[mask] = self.df[mask_sede & (self.df['hora'] == hora)]['energia_total_kwh'].median()
        
        # Último recurso: media global
        baseline = baseline.fillna(self.df['energia_total_kwh'].median())
        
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
            'consumo_por_ocupacion', 'desviacion_baseline',
            'energia_total_kwh'
        ]
        
        X = self.df[features].copy()
        
        # Manejar infinitos y NaN
        X = X.replace([np.inf, -np.inf], np.nan)
        X = X.fillna(X.median())
        
        # Normalizar
        scaler = StandardScaler()
        X_scaled = scaler.fit_transform(X)
        
        # Entrenar con menor contaminación
        print(f"📊 Entrenando Isolation Forest (contamination={self.contamination})...")
        self.modelo_if = IsolationForest(
            contamination=self.contamination,
            random_state=42,
            n_estimators=150,
            max_samples='auto',
            n_jobs=-1
        )
        
        predicciones = self.modelo_if.fit_predict(X_scaled)
        scores = self.modelo_if.score_samples(X_scaled)
        
        self.df['anomalia_ml'] = (predicciones == -1)
        self.df['anomalia_score'] = -scores
        
        # Filtrar falsos positivos por contexto
        self.df['anomalia_ml_ajustada'] = self.df['anomalia_ml'].copy()
        
        # 1. No considerar anomalías en vacaciones con consumo bajo
        mask_vacaciones_bajo = (
            self.df['es_vacaciones'] & 
            (self.df['energia_total_kwh'] <= self.df['consumo_esperado'] * 1.1)
        )
        self.df.loc[mask_vacaciones_bajo, 'anomalia_ml_ajustada'] = False
        
        # 2. Fines de semana con baja ocupación
        mask_fds_bajo = (
            self.df['es_fin_semana'] &
            (self.df['ocupacion_pct'] < 10) &
            (self.df['energia_total_kwh'] <= self.df['consumo_esperado'] * 1.2)
        )
        self.df.loc[mask_fds_bajo, 'anomalia_ml_ajustada'] = False
        
        # 3. Festivos
        mask_festivos = (
            self.df['es_festivo'] &
            (self.df['energia_total_kwh'] <= self.df['consumo_esperado'] * 1.3)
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
            print(f"   • {row['timestamp']} | {row['sede']}")
            print(f"     {contexto}")
            print(f"     Consumo: {row['energia_total_kwh']:.2f} kWh | Esperado: {row['consumo_esperado']:.2f} kWh")
        
        self.anomalias_ml = self.df[self.df['anomalia_ml_ajustada']].copy()
        return self.df
    
    def _describir_contexto(self, row):
        """Describe el contexto de un registro"""
        contextos = []
        
        # Usar .get() para acceso seguro
        if row.get('es_vacaciones', False):
            contextos.append("Vacaciones")
        if row.get('es_festivo', False):
            contextos.append("Festivo")
        if row.get('es_fin_semana', False):
            contextos.append("Fin de semana")
        if row.get('es_parciales', False):
            contextos.append("Semana de parciales")
        if row.get('es_finales', False):
            contextos.append("Semana de finales")
        
        if not contextos:
            dia = row.get('dia_nombre', 'Día')
            hora = int(row.get('hora', 0))
            contextos.append(f"{dia} {hora}:00h")
        
        ocupacion = row.get('ocupacion_pct', 0)
        return " | ".join(contextos) + f" | Ocup: {ocupacion:.0f}%"
    
    def detectar_ineficiencias_inteligentes(self):
        """Detección de ineficiencias considerando contexto académico"""
        
        print("\n" + "="*70)
        print("📋 DETECCIÓN INTELIGENTE DE INEFICIENCIAS")
        print("="*70)
        
        ineficiencias = []
        
        for sede in self.df['sede'].unique():
            df_sede = self.df[self.df['sede'] == sede]
            
            # REGLA 1: Alto consumo nocturno en días laborables
            consumo_noche_laboral = df_sede[
                (df_sede['es_noche']) &
                (df_sede['es_laborable']) &
                (~df_sede['es_parciales']) &
                (~df_sede['es_finales']) &
                (~df_sede['es_vacaciones'])
            ]
            
            if len(consumo_noche_laboral) > 10:
                # Por sectores si existen
                for sector in ['salones', 'oficinas', 'laboratorios']:
                    col = f'energia_{sector}_kwh'
                    if col in df_sede.columns:
                        consumo_sector = consumo_noche_laboral[col]
                        if len(consumo_sector) > 0:
                            percentil_85 = consumo_sector.quantile(0.85)
                            median_sector = consumo_sector.median()
                            
                            if percentil_85 > median_sector * 1.5:
                                casos = consumo_noche_laboral[consumo_noche_laboral[col] > percentil_85]
                                
                                if len(casos) >= 5:
                                    ahorro_total = ((casos[col] - median_sector) * 0.7).sum()
                                    
                                    ineficiencias.append({
                                        'sede': sede,
                                        'tipo': f'{sector}_noche_laboral',
                                        'n_casos': len(casos),
                                        'descripcion': f'{sector.title()}: consumo nocturno alto en días laborales',
                                        'severidad': 'alta' if ahorro_total > 100 else 'media',
                                        'ahorro_potencial_kwh': ahorro_total,
                                        'recomendacion': f'Implementar apagado automático en {sector} después de las 22:00h'
                                    })
            
            # REGLA 2: Alto consumo en vacaciones
            consumo_vacaciones = df_sede[df_sede['es_vacaciones']]
            
            if len(consumo_vacaciones) > 20:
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
            
            if len(consumo_fds) > 20:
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
                        'recomendacion': 'Ajustar sistemas HVAC y apagar áreas no utilizadas'
                    })
        
        self.ineficiencias = pd.DataFrame(ineficiencias)
        
        # Resumen
        print(f"\n📊 Resumen de ineficiencias detectadas:")
        if len(self.ineficiencias) > 0:
            print(f"   Total: {len(self.ineficiencias)} patrones únicos")
            
            print(f"\n   Por tipo:")
            for tipo, grupo in self.ineficiencias.groupby('tipo'):
                casos_total = grupo['n_casos'].sum()
                ahorro = grupo['ahorro_potencial_kwh'].sum()
                print(f"      • {tipo}: {casos_total:,} casos (Ahorro: {ahorro:.2f} kWh)")
            
            ahorro_total = self.ineficiencias['ahorro_potencial_kwh'].sum()
            print(f"\n💡 Ahorro energético potencial: {ahorro_total:.2f} kWh")
        else:
            print("   No se detectaron ineficiencias significativas")
        
        return self.ineficiencias
    
    def visualizar_anomalias_contextuales(self, output_file='anomalias_contextuales.png'):
        """Visualizaciones mejoradas con contexto"""
        
        print(f"\n📊 Generando visualizaciones...")
        
        fig = plt.figure(figsize=(20, 10))
        gs = fig.add_gridspec(2, 3, hspace=0.3, wspace=0.3)
        
        # 1. Serie temporal con anomalías
        ax1 = fig.add_subplot(gs[0, :2])
        df_plot = self.df.set_index('timestamp').sort_index()
        
        # Muestrear si hay muchos datos
        if len(df_plot) > 10000:
            df_sample = df_plot.sample(n=10000, random_state=42).sort_index()
        else:
            df_sample = df_plot
        
        ax1.scatter(df_sample.index, df_sample['energia_total_kwh'], 
                   s=1, alpha=0.3, c='blue', label='Normal')
        
        df_anom = df_sample[df_sample['anomalia_ml_ajustada']]
        if len(df_anom) > 0:
            ax1.scatter(df_anom.index, df_anom['energia_total_kwh'],
                       s=15, alpha=0.8, c='red', label='Anomalía', zorder=5)
        
        ax1.set_xlabel('Fecha', fontweight='bold')
        ax1.set_ylabel('Energía (kWh)', fontweight='bold')
        ax1.set_title('Detección de Anomalías con Contexto Académico', fontweight='bold', fontsize=14)
        ax1.legend()
        ax1.grid(True, alpha=0.3)
        
        # 2. Distribución de scores
        ax2 = fig.add_subplot(gs[0, 2])
        ax2.hist(self.df['anomalia_score'], bins=50, alpha=0.7, color='skyblue', edgecolor='black')
        if self.df['anomalia_ml_ajustada'].any():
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
        else:
            ax3.text(0.5, 0.5, 'No hay anomalías', ha='center', va='center', transform=ax3.transAxes)
            ax3.set_title('Anomalías por Sede', fontweight='bold')
        
        # 4. Ineficiencias
        ax4 = fig.add_subplot(gs[1, 1])
        if self.ineficiencias is not None and len(self.ineficiencias) > 0:
            inef_tipo = self.ineficiencias.groupby('tipo')['n_casos'].sum().sort_values(ascending=True)
            colors = plt.cm.YlOrRd(np.linspace(0.4, 0.9, len(inef_tipo)))
            inef_tipo.plot(kind='barh', ax=ax4, color=colors)
            ax4.set_xlabel('Número de Casos', fontweight='bold')
            ax4.set_title('Ineficiencias por Tipo', fontweight='bold')
            ax4.grid(True, alpha=0.3, axis='x')
        else:
            ax4.text(0.5, 0.5, 'No hay ineficiencias', ha='center', va='center', transform=ax4.transAxes)
            ax4.set_title('Ineficiencias por Tipo', fontweight='bold')
        
        # 5. Ahorro potencial
        ax5 = fig.add_subplot(gs[1, 2])
        if self.ineficiencias is not None and len(self.ineficiencias) > 0:
            ahorro = self.ineficiencias.groupby('tipo')['ahorro_potencial_kwh'].sum().sort_values(ascending=True)
            colors = ['#ff6b6b' if i == len(ahorro)-1 else '#4ecdc4' for i in range(len(ahorro))]
            ahorro.plot(kind='barh', ax=ax5, color=colors)
            ax5.set_xlabel('Ahorro (kWh)', fontweight='bold')
            ax5.set_title('Ahorro Potencial por Tipo', fontweight='bold')
            ax5.grid(True, alpha=0.3, axis='x')
        else:
            ax5.text(0.5, 0.5, 'No hay datos de ahorro', ha='center', va='center', transform=ax5.transAxes)
            ax5.set_title('Ahorro Potencial por Tipo', fontweight='bold')
        
        plt.suptitle('🔍 Análisis de Anomalías y Patrones de Ineficiencia', 
                     fontsize=16, fontweight='bold', y=0.995)
        
        plt.savefig(output_file, dpi=300, bbox_inches='tight')
        print(f"💾 Visualización guardada: {output_file}")
        plt.close()
    
    def generar_reporte_contextual(self, output_file='reporte_anomalias_contextual.csv'):
        """Genera reporte con información contextual"""
        
        if self.anomalias_ml is None or len(self.anomalias_ml) == 0:
            print("⚠️ No hay anomalías para reportar")
            return None
        
        # Preparar reporte
        cols_reporte = [
            'timestamp', 'sede', 'energia_total_kwh', 'consumo_esperado',
            'desviacion_baseline', 'anomalia_score', 'ocupacion_pct'
        ]
        
        # Agregar columnas opcionales si existen
        for col in ['es_laborable', 'es_fin_semana', 'es_festivo', 'es_vacaciones',
                    'es_parciales', 'es_finales', 'periodo_academico']:
            if col in self.anomalias_ml.columns:
                cols_reporte.append(col)
        
        reporte = self.anomalias_ml[cols_reporte].copy()
        
        # Agregar descripción de contexto
        reporte['contexto'] = reporte.apply(self._describir_contexto, axis=1)
        reporte['tipo_anomalia'] = 'consumo_anomalo_contextual'
        reporte['ahorro_potencial_kwh'] = (
            (reporte['energia_total_kwh'] - reporte['consumo_esperado']) * 0.5
        ).clip(lower=0)
        
        reporte = reporte.sort_values(['timestamp', 'sede'])
        reporte.to_csv(output_file, index=False)
        
        print(f"\n💾 Reporte contextual guardado: {output_file}")
        print(f"   Anomalías: {len(reporte):,}")
        print(f"   Ahorro potencial: {reporte['ahorro_potencial_kwh'].sum():,.2f} kWh")
        
        return reporte


def main():
    """Función principal"""
    
    print("="*70)
    print("🔍 DETECTOR DE ANOMALÍAS MEJORADO V2 - UPTC")
    print("="*70)
    
    try:
        # Cargar datos
        print("\n📂 Cargando datos...")
        df = pd.read_csv('consumos_uptc_hackday/consumos_uptc_imputados.csv')
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        print(f"✅ {len(df):,} registros cargados")
        
        # Crear detector mejorado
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
        
        return detector, reporte, ineficiencias
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return None, None, None


if __name__ == "__main__":
    detector, reporte, ineficiencias = main()
