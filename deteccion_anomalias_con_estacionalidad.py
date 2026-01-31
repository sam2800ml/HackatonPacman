"""
═══════════════════════════════════════════════════════════════════════════
🔍 DETECTOR DE ANOMALÍAS CON ANÁLISIS DE ESTACIONALIDAD - UPTC
═══════════════════════════════════════════════════════════════════════════

Mejora del detector que considera componentes cíclicos y estacionales
para evitar marcar como anomalías comportamientos esperados y recurrentes.

Autor: Sistema de Gestión Energética UPTC
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from datetime import datetime
from statsmodels.tsa.seasonal import STL
import warnings
warnings.filterwarnings('ignore')

plt.style.use('seaborn-v0_8-darkgrid')
sns.set_palette("husl")


class DetectorAnomaliasMejoradoConEstacionalidad:
    """Detector inteligente que considera patrones cíclicos y estacionales"""
    
    def __init__(self, df, contamination=0.02):
        """
        Args:
            df: DataFrame con datos
            contamination: % esperado de anomalías REALES (2% más estricto)
        """
        self.df = df.copy()
        self.contamination = contamination
        self.anomalias_reales = None
        self.componentes_temporales = {}
        self.modelo_if = None
        
        self._validar_columnas()
        
    def _validar_columnas(self):
        """Valida columnas necesarias"""
        required_cols = [
            'timestamp', 'sede', 'energia_total_kwh', 'hora', 
            'dia_semana', 'mes', 'temperatura_exterior_c', 'ocupacion_pct'
        ]
        
        missing = [col for col in required_cols if col not in self.df.columns]
        if missing:
            raise ValueError(f"Columnas faltantes: {missing}")
        
        # Crear columnas opcionales
        if 'es_fin_semana' not in self.df.columns:
            self.df['es_fin_semana'] = self.df['dia_semana'].isin([5, 6])
        
        if 'es_festivo' not in self.df.columns:
            self.df['es_festivo'] = False
        
        if 'periodo_academico' not in self.df.columns:
            self.df['periodo_academico'] = 'regular'
        
        print("✅ Validación de columnas completada")
    
    def descomponer_series_temporales(self):
        """Descompone series temporales para identificar tendencia, estacionalidad y residuos"""
        
        print("\n" + "="*70)
        print("📊 DESCOMPOSICIÓN DE SERIES TEMPORALES (STL)")
        print("="*70)
        
        for sede in self.df['sede'].unique():
            print(f"\n🏢 Procesando sede: {sede}")
            df_sede = self.df[self.df['sede'] == sede].copy()
            df_sede = df_sede.sort_values('timestamp')
            df_sede = df_sede.set_index('timestamp')
            
            # Resamplear a diario para STL (más estable)
            ts_diario = df_sede['energia_total_kwh'].resample('D').sum()
            
            # Rellenar gaps si existen
            ts_diario = ts_diario.fillna(method='ffill').fillna(method='bfill')
            
            if len(ts_diario) > 730:  # Al menos 2 años de datos
                try:
                    # STL Decomposition
                    # period=365 para estacionalidad anual
                    stl = STL(ts_diario, seasonal=365, trend=None)
                    resultado = stl.fit()
                    
                    # Guardar componentes
                    self.componentes_temporales[sede] = {
                        'tendencia': resultado.trend,
                        'estacional': resultado.seasonal,
                        'residuos': resultado.resid,
                        'observado': ts_diario
                    }
                    
                    print(f"   ✅ Descomposición completada")
                    print(f"   📈 Varianza estacional: {resultado.seasonal.var():.2f}")
                    print(f"   📉 Varianza residuos: {resultado.resid.var():.2f}")
                    
                except Exception as e:
                    print(f"   ⚠️ No se pudo descomponer: {e}")
            else:
                print(f"   ⚠️ Datos insuficientes para descomposición (< 2 años)")
        
        print(f"\n✅ Descomposición completada para {len(self.componentes_temporales)} sedes")
    
    def calcular_baseline_con_estacionalidad(self):
        """Calcula baseline considerando componentes estacionales Y periodos académicos"""
        
        print("\n" + "="*70)
        print("🔧 CALCULANDO BASELINE CON ESTACIONALIDAD Y CALENDARIO ACADÉMICO")
        print("="*70)
        
        # Identificar periodos académicos específicos
        self.df['es_inicio_semestre'] = (
            ((self.df['mes'] == 1) & (self.df['timestamp'].dt.day <= 21)) |
            ((self.df['mes'] == 7) & (self.df['timestamp'].dt.day <= 21))
        )
        
        self.df['es_fin_semestre'] = (
            self.df['mes'].isin([5, 6, 11, 12])
        )
        
        # Crear baseline por sede, periodo académico, día de semana y hora
        self.df['consumo_esperado_base'] = 0.0
        
        for sede in self.df['sede'].unique():
            mask_sede = self.df['sede'] == sede
            
            # Baseline específico para INICIO DE SEMESTRE
            for es_laborable in [True, False]:
                for hora in range(24):
                    mask = (
                        mask_sede &
                        (self.df['es_inicio_semestre'] == True) &
                        (self.df['es_laborable'] == es_laborable) &
                        (self.df['hora'] == hora)
                    )
                    
                    if mask.sum() > 3:
                        baseline = self.df[mask]['energia_total_kwh'].median()
                        self.df.loc[mask, 'consumo_esperado_base'] = baseline
            
            # Baseline específico para FIN DE SEMESTRE
            for es_laborable in [True, False]:
                for hora in range(24):
                    mask = (
                        mask_sede &
                        (self.df['es_fin_semestre'] == True) &
                        (self.df['es_laborable'] == es_laborable) &
                        (self.df['hora'] == hora) &
                        (self.df['consumo_esperado_base'] == 0)  # Solo si no se asignó antes
                    )
                    
                    if mask.sum() > 3:
                        baseline = self.df[mask]['energia_total_kwh'].median()
                        self.df.loc[mask, 'consumo_esperado_base'] = baseline
            
            # Baseline por mes regular (excluye inicio y fin de semestre)
            for mes in range(1, 13):
                for es_laborable in [True, False]:
                    for hora in range(24):
                        mask = (
                            mask_sede &
                            (self.df['mes'] == mes) &
                            (self.df['es_laborable'] == es_laborable) &
                            (self.df['hora'] == hora) &
                            (self.df['es_inicio_semestre'] == False) &
                            (self.df['es_fin_semestre'] == False) &
                            (self.df['consumo_esperado_base'] == 0)
                        )
                        
                        if mask.sum() > 5:
                            baseline = self.df[mask]['energia_total_kwh'].median()
                            self.df.loc[mask, 'consumo_esperado_base'] = baseline
        
        # Rellenar valores faltantes con media general por hora
        mask_zero = self.df['consumo_esperado_base'] == 0
        if mask_zero.any():
            for sede in self.df['sede'].unique():
                for hora in range(24):
                    mask = (self.df['sede'] == sede) & (self.df['hora'] == hora) & mask_zero
                    if mask.any():
                        media_hora = self.df[(self.df['sede'] == sede) & 
                                            (self.df['hora'] == hora)]['energia_total_kwh'].median()
                        self.df.loc[mask, 'consumo_esperado_base'] = media_hora
        
        # Calcular desviación del baseline
        self.df['desviacion_baseline'] = (
            (self.df['energia_total_kwh'] - self.df['consumo_esperado_base']) / 
            (self.df['consumo_esperado_base'] + 0.1)
        )
        
        print("✅ Baseline con estacionalidad y calendario académico calculado")
        print(f"   Periodos de inicio de semestre: {self.df['es_inicio_semestre'].sum():,} registros")
        print(f"   Periodos de fin de semestre: {self.df['es_fin_semestre'].sum():,} registros")
    
    def preparar_features_mejoradas(self):
        """Prepara features considerando estacionalidad"""
        
        print("\n" + "="*70)
        print("🔧 PREPARANDO FEATURES CON ANÁLISIS DE ESTACIONALIDAD")
        print("="*70)
        
        # Features cíclicas básicas
        self.df['hora_sin'] = np.sin(2 * np.pi * self.df['hora'] / 24)
        self.df['hora_cos'] = np.cos(2 * np.pi * self.df['hora'] / 24)
        self.df['dia_sin'] = np.sin(2 * np.pi * self.df['dia_semana'] / 7)
        self.df['dia_cos'] = np.cos(2 * np.pi * self.df['dia_semana'] / 7)
        self.df['mes_sin'] = np.sin(2 * np.pi * self.df['mes'] / 12)
        self.df['mes_cos'] = np.cos(2 * np.pi * self.df['mes'] / 12)
        
        # Componente anual (estacionalidad)
        self.df['dia_año'] = self.df['timestamp'].dt.dayofyear
        self.df['estacion_sin'] = np.sin(2 * np.pi * self.df['dia_año'] / 365.25)
        self.df['estacion_cos'] = np.cos(2 * np.pi * self.df['dia_año'] / 365.25)
        
        # Tendencia temporal (años desde inicio)
        fecha_inicio = self.df['timestamp'].min()
        self.df['años_desde_inicio'] = (
            (self.df['timestamp'] - fecha_inicio).dt.total_seconds() / (365.25 * 24 * 3600)
        )
        
        # Features de contexto
        self.df['es_laborable'] = (~self.df['es_fin_semana']) & (~self.df['es_festivo'])
        self.df['es_horario_laboral'] = ((self.df['hora'] >= 7) & (self.df['hora'] <= 18)).astype(int)
        self.df['es_noche'] = ((self.df['hora'] >= 22) | (self.df['hora'] <= 5)).astype(int)
        
        # Calcular baseline con estacionalidad
        self.calcular_baseline_con_estacionalidad()
        
        # Ratio normalizado por ocupación
        self.df['consumo_por_ocupacion'] = (
            self.df['energia_total_kwh'] / (self.df['ocupacion_pct'].replace(0, 0.1) + 1)
        )
        
        print(f"✅ Features preparados (total: {len(self.df.columns)} columnas)")
    
    def detectar_anomalias_reales(self):
        """Detección de anomalías REALES excluyendo patrones estacionales"""
        
        print("\n" + "="*70)
        print("🤖 DETECCIÓN DE ANOMALÍAS REALES (Post-Estacionalidad)")
        print("="*70)
        
        # Features para el modelo
        features = [
            'hora_sin', 'hora_cos', 'dia_sin', 'dia_cos', 
            'mes_sin', 'mes_cos', 'estacion_sin', 'estacion_cos',
            'años_desde_inicio', 'temperatura_exterior_c', 'ocupacion_pct',
            'es_laborable', 'es_horario_laboral', 'es_noche',
            'consumo_por_ocupacion', 'desviacion_baseline'
        ]
        
        X = self.df[features].copy()
        
        # Manejar valores especiales
        X = X.replace([np.inf, -np.inf], np.nan)
        X = X.fillna(X.median())
        
        # Normalizar
        scaler = StandardScaler()
        X_scaled = scaler.fit_transform(X)
        
        # Entrenar con contaminación más baja (solo anomalías reales)
        print(f"📊 Entrenando Isolation Forest (contamination={self.contamination})...")
        self.modelo_if = IsolationForest(
            contamination=self.contamination,
            random_state=42,
            n_estimators=200,
            max_samples='auto',
            n_jobs=-1
        )
        
        predicciones = self.modelo_if.fit_predict(X_scaled)
        scores = self.modelo_if.score_samples(X_scaled)
        
        self.df['es_anomalia_ml'] = (predicciones == -1)
        self.df['anomalia_score'] = -scores
        
        # Filtrado adicional: solo considerar anomalías si la desviación es muy alta
        umbral_desviacion = 0.5  # 50% por encima del esperado
        self.df['es_anomalia_real'] = (
            self.df['es_anomalia_ml'] & 
            (self.df['desviacion_baseline'] > umbral_desviacion)
        )
        
        # Excluir patrones conocidos/esperados
        # 1. Inicio de semestres (picos normales en enero y julio)
        # Estas son semanas específicas donde es NORMAL tener picos
        self.df['semana_año'] = self.df['timestamp'].dt.isocalendar().week
        
        # Semanas de inicio de semestre (primeras 3 semanas de enero y julio)
        mask_inicio_semestre = (
            ((self.df['mes'] == 1) & (self.df['timestamp'].dt.day <= 21)) |  # Primeras 3 semanas de enero
            ((self.df['mes'] == 7) & (self.df['timestamp'].dt.day <= 21))    # Primeras 3 semanas de julio
        )
        
        # Si está en periodo de inicio de semestre Y la desviación no es extrema (>150%), no es anomalía
        mask_pico_esperado = (
            mask_inicio_semestre &
            (self.df['desviacion_baseline'] < 1.5)  # Menos de 150% por encima
        )
        self.df.loc[mask_pico_esperado, 'es_anomalia_real'] = False
        
        # 2. Fin de semestre y periodo de exámenes (mayo-junio, noviembre-diciembre)
        # También son periodos con patrones esperados
        meses_fin_semestre = [5, 6, 11, 12]
        mask_fin_semestre = (
            self.df['mes'].isin(meses_fin_semestre) &
            (self.df['desviacion_baseline'] < 1.0)  # Menos de 100% por encima
        )
        self.df.loc[mask_fin_semestre, 'es_anomalia_real'] = False
        
        # 2. Fines de semana con ocupación baja
        mask_fds = (
            self.df['es_fin_semana'] &
            (self.df['ocupacion_pct'] < 10) &
            (self.df['desviacion_baseline'] < 1.2)  # Menos de 120% por encima
        )
        self.df.loc[mask_fds, 'es_anomalia_real'] = False
        
        # 3. Vacaciones con bajo consumo (esperado)
        mask_vacaciones = (
            (self.df['periodo_academico'].astype(str).str.contains('vacaciones', case=False, na=False)) &
            (self.df['desviacion_baseline'] < 0.8)
        )
        self.df.loc[mask_vacaciones, 'es_anomalia_real'] = False
        
        # Resultados
        n_ml = self.df['es_anomalia_ml'].sum()
        n_reales = self.df['es_anomalia_real'].sum()
        n_filtradas = n_ml - n_reales
        
        print(f"\n📈 Resultados:")
        print(f"   Anomalías detectadas (ML): {n_ml:,}")
        print(f"   Patrones estacionales filtrados: {n_filtradas:,}")
        print(f"   ⚠️  Anomalías REALES: {n_reales:,} ({n_reales/len(self.df)*100:.3f}%)")
        
        # Top anomalías reales
        if n_reales > 0:
            top_reales = self.df[self.df['es_anomalia_real']].nlargest(10, 'anomalia_score')
            
            print(f"\n🔴 Top 10 Anomalías REALES (post-filtrado estacional):")
            for idx, row in top_reales.iterrows():
                print(f"   • {row['timestamp']} | {row['sede']}")
                print(f"     Consumo: {row['energia_total_kwh']:.2f} kWh | "
                      f"Esperado: {row['consumo_esperado_base']:.2f} kWh | "
                      f"Desv: {row['desviacion_baseline']*100:.1f}%")
        
        self.anomalias_reales = self.df[self.df['es_anomalia_real']].copy()
        return self.df
    
    def visualizar_estacionalidad_y_anomalias(self, output_file='analisis_estacionalidad.png'):
        """Visualiza componentes estacionales y anomalías reales"""
        
        print(f"\n📊 Generando visualizaciones de estacionalidad...")
        
        fig = plt.figure(figsize=(20, 12))
        gs = fig.add_gridspec(3, 2, hspace=0.3, wspace=0.3)
        
        # 1. Descomposición STL (primera sede con componentes)
        if self.componentes_temporales:
            sede_ejemplo = list(self.componentes_temporales.keys())[0]
            comp = self.componentes_temporales[sede_ejemplo]
            
            ax1 = fig.add_subplot(gs[0, :])
            ax1.plot(comp['observado'].index, comp['observado'], 
                    label='Observado', alpha=0.7, linewidth=1)
            ax1.plot(comp['tendencia'].index, comp['tendencia'], 
                    label='Tendencia', linewidth=2, color='red')
            ax1.set_title(f'Serie Temporal Observada vs Tendencia - {sede_ejemplo}', 
                         fontweight='bold', fontsize=12)
            ax1.set_xlabel('Fecha')
            ax1.set_ylabel('Energía Diaria (kWh)')
            ax1.legend()
            ax1.grid(True, alpha=0.3)
            
            # 2. Componente estacional
            ax2 = fig.add_subplot(gs[1, 0])
            ax2.plot(comp['estacional'].index, comp['estacional'], 
                    color='green', linewidth=1)
            ax2.set_title(f'Componente Estacional - {sede_ejemplo}', fontweight='bold')
            ax2.set_xlabel('Fecha')
            ax2.set_ylabel('Efecto Estacional (kWh)')
            ax2.grid(True, alpha=0.3)
            ax2.axhline(y=0, color='black', linestyle='--', alpha=0.5)
            
            # 3. Residuos
            ax3 = fig.add_subplot(gs[1, 1])
            ax3.plot(comp['residuos'].index, comp['residuos'], 
                    color='orange', alpha=0.6, linewidth=0.5)
            ax3.set_title(f'Residuos (Anomalías Potenciales) - {sede_ejemplo}', fontweight='bold')
            ax3.set_xlabel('Fecha')
            ax3.set_ylabel('Residuos (kWh)')
            ax3.grid(True, alpha=0.3)
            ax3.axhline(y=0, color='black', linestyle='--', alpha=0.5)
            
            # Marcar anomalías extremas en residuos
            umbral_residuo = comp['residuos'].std() * 3
            anomalias_res = comp['residuos'][abs(comp['residuos']) > umbral_residuo]
            ax3.scatter(anomalias_res.index, anomalias_res, 
                       color='red', s=20, alpha=0.8, zorder=5, label='Anomalías (>3σ)')
            ax3.legend()
        
        # 4. Comparación: Anomalías ML vs Reales
        ax4 = fig.add_subplot(gs[2, 0])
        categorias = ['ML Original', 'Reales\n(Post-Filtrado)']
        valores = [self.df['es_anomalia_ml'].sum(), self.df['es_anomalia_real'].sum()]
        colors = ['#ff6b6b', '#51cf66']
        
        bars = ax4.bar(categorias, valores, color=colors, alpha=0.7, edgecolor='black')
        ax4.set_ylabel('Cantidad de Anomalías', fontweight='bold')
        ax4.set_title('Comparación: Detección ML vs Anomalías Reales', fontweight='bold')
        ax4.grid(True, alpha=0.3, axis='y')
        
        # Añadir valores en las barras
        for bar in bars:
            height = bar.get_height()
            ax4.text(bar.get_x() + bar.get_width()/2., height,
                    f'{int(height):,}',
                    ha='center', va='bottom', fontweight='bold')
        
        # 5. Distribución de desviaciones
        ax5 = fig.add_subplot(gs[2, 1])
        
        # Histograma de desviaciones
        ax5.hist(self.df['desviacion_baseline'], bins=100, 
                alpha=0.6, color='skyblue', edgecolor='black', label='Todas')
        
        if self.df['es_anomalia_real'].any():
            ax5.hist(self.df[self.df['es_anomalia_real']]['desviacion_baseline'], 
                    bins=50, alpha=0.8, color='red', edgecolor='black', 
                    label='Anomalías Reales')
        
        ax5.axvline(x=0.5, color='orange', linestyle='--', 
                   linewidth=2, label='Umbral 50%')
        ax5.set_xlabel('Desviación del Baseline', fontweight='bold')
        ax5.set_ylabel('Frecuencia', fontweight='bold')
        ax5.set_title('Distribución de Desviaciones del Baseline', fontweight='bold')
        ax5.legend()
        ax5.grid(True, alpha=0.3, axis='y')
        
        plt.suptitle('🔍 Análisis de Estacionalidad y Detección de Anomalías Reales', 
                     fontsize=16, fontweight='bold', y=0.995)
        
        plt.savefig(output_file, dpi=300, bbox_inches='tight')
        print(f"💾 Visualización guardada: {output_file}")
        plt.close()
    
    def generar_reporte_anomalias_reales(self, output_file='reporte_anomalias_reales.csv'):
        """Genera reporte solo con anomalías reales (no estacionales)"""
        
        if self.anomalias_reales is None or len(self.anomalias_reales) == 0:
            print("⚠️ No hay anomalías reales para reportar")
            return None
        
        # Columnas del reporte
        cols_reporte = [
            'timestamp', 'sede', 'energia_total_kwh', 'consumo_esperado_base',
            'desviacion_baseline', 'anomalia_score', 'ocupacion_pct',
            'es_laborable', 'es_fin_semana', 'periodo_academico'
        ]
        
        reporte = self.anomalias_reales[cols_reporte].copy()
        
        # Clasificar tipo de anomalía
        def clasificar_anomalia(row):
            if row['es_noche'] and row['desviacion_baseline'] > 1.0:
                return 'consumo_nocturno_excesivo'
            elif not row['es_laborable'] and row['desviacion_baseline'] > 0.8:
                return 'consumo_no_laborable_alto'
            elif row['consumo_por_ocupacion'] > 50:
                return 'ineficiencia_por_ocupacion'
            else:
                return 'anomalia_general'
        
        reporte['tipo_anomalia'] = self.anomalias_reales.apply(clasificar_anomalia, axis=1)
        reporte['ahorro_potencial_kwh'] = (
            (reporte['energia_total_kwh'] - reporte['consumo_esperado_base']) * 0.6
        ).clip(lower=0)
        
        reporte = reporte.sort_values(['timestamp', 'sede'])
        reporte.to_csv(output_file, index=False)
        
        print(f"\n💾 Reporte de anomalías REALES guardado: {output_file}")
        print(f"   Anomalías: {len(reporte):,} (solo no-estacionales)")
        print(f"   Ahorro potencial: {reporte['ahorro_potencial_kwh'].sum():,.2f} kWh")
        
        # Resumen por tipo
        print(f"\n📊 Distribución por tipo de anomalía:")
        for tipo, grupo in reporte.groupby('tipo_anomalia'):
            print(f"   • {tipo}: {len(grupo):,} casos ({len(grupo)/len(reporte)*100:.1f}%)")
        
        return reporte


def main():
    """Función principal"""
    
    print("="*70)
    print("🔍 DETECTOR DE ANOMALÍAS CON ANÁLISIS DE ESTACIONALIDAD - UPTC")
    print("="*70)
    
    try:
        # Cargar datos
        print("\n📂 Cargando datos...")
        df = pd.read_csv('consumos_uptc_hackday/consumos_uptc_imputados.csv')
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        print(f"✅ {len(df):,} registros cargados")
        
        # Crear detector mejorado
        detector = DetectorAnomaliasMejoradoConEstacionalidad(df, contamination=0.02)
        
        # Descomponer series temporales
        detector.descomponer_series_temporales()
        
        # Preparar features con estacionalidad
        detector.preparar_features_mejoradas()
        
        # Detectar anomalías REALES
        df_con_anomalias = detector.detectar_anomalias_reales()
        
        # Visualizar
        detector.visualizar_estacionalidad_y_anomalias()
        
        # Generar reporte
        reporte = detector.generar_reporte_anomalias_reales()
        
        print("\n" + "="*70)
        print("✅ ANÁLISIS COMPLETADO CON ÉXITO")
        print("="*70)
        print("\n📌 Archivos generados:")
        print("   1. analisis_estacionalidad.png - Visualizaciones")
        print("   2. reporte_anomalias_reales.csv - Solo anomalías no-estacionales")
        
        return detector, reporte
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return None, None


if __name__ == "__main__":
    detector, reporte = main()
