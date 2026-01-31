"""
═══════════════════════════════════════════════════════════════════════════
🎯 SISTEMA DE RETROALIMENTACIÓN Y CLASIFICACIÓN DE ANOMALÍAS - UPTC
═══════════════════════════════════════════════════════════════════════════

Sistema interactivo que permite al usuario:
1. Filtrar anomalías por mes
2. Clasificar manualmente anomalías (verdaderas/falsas)
3. Retroalimentación automática para mejorar el modelo

Autor: Sistema de Gestión Energética UPTC
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, confusion_matrix
import json
import os
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

# Importar el detector base
from deteccion_anomalias_mejorado_v2 import DetectorAnomaliasMejorado


class SistemaRetroalimentacion:
    """Sistema de clasificación manual y aprendizaje supervisado"""

    def __init__(self, detector, archivo_clasificaciones='clasificaciones_usuario.json'):
        """
        Args:
            detector: Instancia de DetectorAnomaliasMejorado
            archivo_clasificaciones: Archivo para guardar las clasificaciones del usuario
        """
        self.detector = detector
        self.archivo_clasificaciones = archivo_clasificaciones
        self.clasificaciones = self._cargar_clasificaciones()
        self.modelo_supervisado = None

    def _cargar_clasificaciones(self):
        """Carga clasificaciones previas del usuario"""
        if os.path.exists(self.archivo_clasificaciones):
            try:
                with open(self.archivo_clasificaciones, 'r') as f:
                    data = json.load(f)
                print(f"✅ Cargadas {len(data)} clasificaciones previas")
                return data
            except Exception as e:
                print(f"⚠️ Error cargando clasificaciones: {e}")
                return {}
        else:
            print("📝 No hay clasificaciones previas. Creando nuevo archivo.")
            return {}

    def _guardar_clasificaciones(self):
        """Guarda las clasificaciones del usuario"""
        try:
            with open(self.archivo_clasificaciones, 'w') as f:
                json.dump(self.clasificaciones, f, indent=2, default=str)
            print(f"💾 Clasificaciones guardadas: {len(self.clasificaciones)} registros")
        except Exception as e:
            print(f"❌ Error guardando clasificaciones: {e}")

    def filtrar_anomalias_por_mes(self, año, mes):
        """
        Filtra anomalías detectadas para un mes específico

        Args:
            año: Año (ej: 2024)
            mes: Mes (1-12)

        Returns:
            DataFrame con anomalías del mes seleccionado
        """
        print(f"\n{'='*70}")
        print(f"📅 ANOMALÍAS DETECTADAS - {año}/{mes:02d}")
        print(f"{'='*70}")

        if self.detector.anomalias_ml is None or len(self.detector.anomalias_ml) == 0:
            print("⚠️ No hay anomalías detectadas. Ejecuta primero la detección.")
            return None

        # Filtrar por mes y año
        anomalias_mes = self.detector.anomalias_ml.copy()
        anomalias_mes['año'] = anomalias_mes['timestamp'].dt.year
        anomalias_mes['mes'] = anomalias_mes['timestamp'].dt.month

        filtradas = anomalias_mes[
            (anomalias_mes['año'] == año) &
            (anomalias_mes['mes'] == mes)
        ].copy()

        print(f"\n📊 Resultados:")
        print(f"   Total anomalías en {año}/{mes:02d}: {len(filtradas)}")

        if len(filtradas) > 0:
            # Estadísticas
            print(f"\n   Por sede:")
            for sede, grupo in filtradas.groupby('sede'):
                print(f"      • {sede}: {len(grupo)} anomalías")

            print(f"\n   Rango de consumo:")
            print(f"      Min: {filtradas['energia_total_kwh'].min():.2f} kWh")
            print(f"      Max: {filtradas['energia_total_kwh'].max():.2f} kWh")
            print(f"      Media: {filtradas['energia_total_kwh'].mean():.2f} kWh")

        return filtradas

    def clasificar_anomalias_interactivo(self, anomalias_df, limite=20):
        """
        Interfaz interactiva para clasificar anomalías

        Args:
            anomalias_df: DataFrame con anomalías a clasificar
            limite: Número máximo de anomalías a mostrar por sesión
        """
        if anomalias_df is None or len(anomalias_df) == 0:
            print("⚠️ No hay anomalías para clasificar")
            return

        print(f"\n{'='*70}")
        print(f"🎯 CLASIFICACIÓN MANUAL DE ANOMALÍAS")
        print(f"{'='*70}")
        print(f"\nVas a clasificar hasta {min(limite, len(anomalias_df))} anomalías.")
        print(f"Para cada una, indica si es una ANOMALÍA REAL o un FALSO POSITIVO.\n")

        # Ordenar por severidad (score más alto primero)
        anomalias_ordenadas = anomalias_df.nlargest(limite, 'anomalia_score')

        clasificadas_en_sesion = 0

        for idx, row in anomalias_ordenadas.iterrows():
            # Verificar si ya fue clasificada
            key = f"{row['timestamp']}_{row['sede']}"

            if key in self.clasificaciones:
                continue  # Ya clasificada, saltar

            # Mostrar información de la anomalía
            self._mostrar_detalle_anomalia(row, idx + 1)

            # Solicitar clasificación
            while True:
                respuesta = input("\n¿Es una anomalía REAL? (s/n/salir): ").strip().lower()

                if respuesta == 'salir':
                    print("\n🛑 Clasificación interrumpida por el usuario")
                    self._guardar_clasificaciones()
                    return

                if respuesta in ['s', 'n']:
                    es_anomalia = (respuesta == 's')

                    # Guardar clasificación
                    self.clasificaciones[key] = {
                        'timestamp': str(row['timestamp']),
                        'sede': row['sede'],
                        'energia_kwh': float(row['energia_total_kwh']),
                        'consumo_esperado': float(row['consumo_esperado']),
                        'anomalia_score': float(row['anomalia_score']),
                        'es_anomalia_real': es_anomalia,
                        'fecha_clasificacion': str(datetime.now()),
                        'contexto': self.detector._describir_contexto(row)
                    }

                    clasificadas_en_sesion += 1

                    if es_anomalia:
                        print("   ✅ Marcada como ANOMALÍA REAL")
                    else:
                        print("   ❌ Marcada como FALSO POSITIVO")

                    break
                else:
                    print("   ⚠️ Respuesta inválida. Por favor ingresa 's', 'n' o 'salir'")

            print("\n" + "-"*70)

        # Guardar después de la sesión
        self._guardar_clasificaciones()

        print(f"\n✅ Sesión completada: {clasificadas_en_sesion} anomalías clasificadas")
        print(f"📊 Total histórico: {len(self.clasificaciones)} clasificaciones")

    def _mostrar_detalle_anomalia(self, row, numero):
        """Muestra detalles de una anomalía para clasificación"""
        print(f"\n{'='*70}")
        print(f"📍 ANOMALÍA #{numero}")
        print(f"{'='*70}")
        print(f"🕐 Fecha/Hora:    {row['timestamp']}")
        print(f"🏢 Sede:          {row['sede']}")
        print(f"⚡ Consumo:       {row['energia_total_kwh']:.2f} kWh")
        print(f"📊 Esperado:      {row['consumo_esperado']:.2f} kWh")
        print(f"📈 Desviación:    {row['desviacion_baseline']*100:+.1f}%")
        print(f"🎯 Score:         {row['anomalia_score']:.3f}")
        print(f"👥 Ocupación:     {row['ocupacion_pct']:.1f}%")
        print(f"🌡️  Temperatura:   {row['temperatura_exterior_c']:.1f}°C")
        print(f"📅 Contexto:      {self.detector._describir_contexto(row)}")

        # Mostrar banderas de contexto
        contextos_activos = []
        if row.get('es_fin_semana', False):
            contextos_activos.append("Fin de semana")
        if row.get('es_festivo', False):
            contextos_activos.append("Festivo")
        if row.get('es_vacaciones', False):
            contextos_activos.append("Vacaciones")
        if row.get('es_parciales', False):
            contextos_activos.append("Semana de parciales")
        if row.get('es_finales', False):
            contextos_activos.append("Semana de finales")

        if contextos_activos:
            print(f"🚩 Banderas:      {', '.join(contextos_activos)}")

    def entrenar_modelo_supervisado(self, min_muestras=30):
        """
        Entrena un modelo supervisado con las clasificaciones del usuario

        Args:
            min_muestras: Número mínimo de clasificaciones requeridas
        """
        print(f"\n{'='*70}")
        print(f"🤖 ENTRENAMIENTO DE MODELO SUPERVISADO")
        print(f"{'='*70}")

        if len(self.clasificaciones) < min_muestras:
            print(f"⚠️ Insuficientes clasificaciones: {len(self.clasificaciones)}/{min_muestras}")
            print(f"   Necesitas clasificar al menos {min_muestras - len(self.clasificaciones)} anomalías más")
            return None

        print(f"📊 Preparando datos de entrenamiento...")
        print(f"   Total clasificaciones: {len(self.clasificaciones)}")

        # Crear dataset de entrenamiento
        X_train_list = []
        y_train_list = []

        for key, clasificacion in self.clasificaciones.items():
            # Buscar el registro en el DataFrame
            timestamp = pd.to_datetime(clasificacion['timestamp'])
            sede = clasificacion['sede']

            mask = (
                (self.detector.df['timestamp'] == timestamp) &
                (self.detector.df['sede'] == sede)
            )

            if mask.any():
                row = self.detector.df[mask].iloc[0]

                # Extraer features
                features = self._extraer_features_para_entrenamiento(row)
                X_train_list.append(features)
                y_train_list.append(1 if clasificacion['es_anomalia_real'] else 0)

        X_train = np.array(X_train_list)
        y_train = np.array(y_train_list)

        # Balancear clases
        n_anomalias = y_train.sum()
        n_normales = len(y_train) - n_anomalias

        print(f"\n📈 Distribución de clases:")
        print(f"   Anomalías reales: {n_anomalias} ({n_anomalias/len(y_train)*100:.1f}%)")
        print(f"   Falsos positivos: {n_normales} ({n_normales/len(y_train)*100:.1f}%)")

        # Entrenar modelo
        print(f"\n🔄 Entrenando RandomForest...")
        self.modelo_supervisado = RandomForestClassifier(
            n_estimators=100,
            max_depth=10,
            min_samples_split=5,
            class_weight='balanced',
            random_state=42,
            n_jobs=-1
        )

        self.modelo_supervisado.fit(X_train, y_train)

        # Evaluar en training set (para ver si aprende)
        y_pred = self.modelo_supervisado.predict(X_train)
        accuracy = (y_pred == y_train).mean()

        print(f"\n✅ Modelo entrenado exitosamente")
        print(f"   Accuracy en datos de entrenamiento: {accuracy*100:.2f}%")

        # Importancia de features
        feature_names = self._get_feature_names()
        importancias = pd.DataFrame({
            'feature': feature_names,
            'importancia': self.modelo_supervisado.feature_importances_
        }).sort_values('importancia', ascending=False)

        print(f"\n📊 Top 5 features más importantes:")
        for idx, row in importancias.head(5).iterrows():
            print(f"   {row['feature']:30s}: {row['importancia']:.4f}")

        return self.modelo_supervisado

    def _extraer_features_para_entrenamiento(self, row):
        """Extrae features de un registro para entrenamiento"""
        features = [
            row['hora_sin'], row['hora_cos'],
            row['dia_sin'], row['dia_cos'],
            row['mes_sin'], row['mes_cos'],
            row['temperatura_exterior_c'],
            row['ocupacion_pct'],
            float(row['es_laborable']),
            float(row['es_horario_laboral']),
            float(row['es_noche']),
            float(row['es_vacaciones']),
            float(row['es_parciales']),
            float(row['es_finales']),
            row['consumo_por_ocupacion'],
            row['desviacion_baseline'],
            row['anomalia_score'],  # Score del Isolation Forest
            row['energia_total_kwh']
        ]
        return features

    def _get_feature_names(self):
        """Retorna nombres de features"""
        return [
            'hora_sin', 'hora_cos', 'dia_sin', 'dia_cos', 'mes_sin', 'mes_cos',
            'temperatura_exterior_c', 'ocupacion_pct',
            'es_laborable', 'es_horario_laboral', 'es_noche',
            'es_vacaciones', 'es_parciales', 'es_finales',
            'consumo_por_ocupacion', 'desviacion_baseline',
            'anomalia_score_if', 'energia_total_kwh'
        ]

    def aplicar_modelo_hibrido(self):
        """
        Aplica modelo híbrido: Isolation Forest + clasificador supervisado
        """
        if self.modelo_supervisado is None:
            print("⚠️ Modelo supervisado no entrenado. Ejecuta entrenar_modelo_supervisado() primero")
            return None

        print(f"\n{'='*70}")
        print(f"🔄 APLICANDO MODELO HÍBRIDO")
        print(f"{'='*70}")

        # Extraer features para todas las anomalías detectadas por IF
        anomalias_if = self.detector.df[self.detector.df['anomalia_ml_ajustada']].copy()

        if len(anomalias_if) == 0:
            print("⚠️ No hay anomalías del Isolation Forest para refinar")
            return None

        print(f"📊 Anomalías de Isolation Forest: {len(anomalias_if)}")

        # Predecir con modelo supervisado
        X_predict = np.array([
            self._extraer_features_para_entrenamiento(row)
            for _, row in anomalias_if.iterrows()
        ])

        predicciones = self.modelo_supervisado.predict(X_predict)
        probabilidades = self.modelo_supervisado.predict_proba(X_predict)[:, 1]

        # Agregar predicciones al DataFrame
        anomalias_if['es_anomalia_supervisado'] = predicciones
        anomalias_if['prob_anomalia'] = probabilidades

        # Filtrar solo las confirmadas por el modelo supervisado
        anomalias_refinadas = anomalias_if[anomalias_if['es_anomalia_supervisado'] == 1].copy()

        print(f"\n✅ Resultados del modelo híbrido:")
        print(f"   Anomalías IF originales:    {len(anomalias_if)}")
        print(f"   Anomalías confirmadas:       {len(anomalias_refinadas)} ({len(anomalias_refinadas)/len(anomalias_if)*100:.1f}%)")
        print(f"   Falsos positivos filtrados:  {len(anomalias_if) - len(anomalias_refinadas)}")

        # Top anomalías refinadas
        print(f"\n🔴 Top 10 anomalías confirmadas:")
        top_refinadas = anomalias_refinadas.nlargest(10, 'prob_anomalia')

        for idx, row in top_refinadas.iterrows():
            print(f"   • {row['timestamp']} | {row['sede']}")
            print(f"     Prob: {row['prob_anomalia']*100:.1f}% | Consumo: {row['energia_total_kwh']:.2f} kWh")
            print(f"     {self.detector._describir_contexto(row)}")

        return anomalias_refinadas

    def generar_reporte_mejorado(self, anomalias_refinadas, output_file='anomalias_refinadas.csv'):
        """Genera reporte con anomalías refinadas por el modelo supervisado"""

        if anomalias_refinadas is None or len(anomalias_refinadas) == 0:
            print("⚠️ No hay anomalías refinadas para reportar")
            return None

        # Preparar reporte
        cols_reporte = [
            'timestamp', 'sede', 'energia_total_kwh', 'consumo_esperado',
            'desviacion_baseline', 'anomalia_score', 'prob_anomalia',
            'ocupacion_pct', 'temperatura_exterior_c'
        ]

        reporte = anomalias_refinadas[cols_reporte].copy()
        reporte['contexto'] = anomalias_refinadas.apply(self.detector._describir_contexto, axis=1)
        reporte = reporte.sort_values(['prob_anomalia', 'anomalia_score'], ascending=False)

        reporte.to_csv(output_file, index=False)

        print(f"\n💾 Reporte de anomalías refinadas guardado: {output_file}")
        print(f"   Total anomalías: {len(reporte)}")

        return reporte

    def visualizar_mejoras(self, output_file='mejoras_modelo.png'):
        """Visualiza la mejora del modelo con retroalimentación"""

        if len(self.clasificaciones) == 0:
            print("⚠️ No hay clasificaciones para visualizar")
            return

        fig, axes = plt.subplots(2, 2, figsize=(15, 10))

        # 1. Distribución de clasificaciones
        ax1 = axes[0, 0]
        clasificaciones_df = pd.DataFrame([
            {'es_anomalia': v['es_anomalia_real']}
            for v in self.clasificaciones.values()
        ])

        conteo = clasificaciones_df['es_anomalia'].value_counts()
        colors = ['#ff6b6b', '#4ecdc4']
        ax1.bar(['Falso Positivo', 'Anomalía Real'],
                [conteo.get(False, 0), conteo.get(True, 0)],
                color=colors)
        ax1.set_ylabel('Cantidad', fontweight='bold')
        ax1.set_title('Clasificaciones del Usuario', fontweight='bold')
        ax1.grid(True, alpha=0.3, axis='y')

        # 2. Timeline de clasificaciones
        ax2 = axes[0, 1]
        timestamps = [pd.to_datetime(v['fecha_clasificacion']) for v in self.clasificaciones.values()]
        if timestamps:
            clasificaciones_por_dia = pd.DataFrame({'fecha': timestamps}).groupby(
                pd.Grouper(key='fecha', freq='D')
            ).size()

            ax2.plot(clasificaciones_por_dia.index, clasificaciones_por_dia.values,
                    marker='o', linewidth=2, markersize=6, color='#45aaf2')
            ax2.set_xlabel('Fecha', fontweight='bold')
            ax2.set_ylabel('Clasificaciones', fontweight='bold')
            ax2.set_title('Actividad de Clasificación', fontweight='bold')
            ax2.grid(True, alpha=0.3)
            plt.setp(ax2.xaxis.get_majorticklabels(), rotation=45)

        # 3. Distribución de scores por clasificación
        ax3 = axes[1, 0]
        scores_fp = [v['anomalia_score'] for v in self.clasificaciones.values()
                     if not v['es_anomalia_real']]
        scores_tp = [v['anomalia_score'] for v in self.clasificaciones.values()
                     if v['es_anomalia_real']]

        if scores_fp:
            ax3.hist(scores_fp, bins=20, alpha=0.7, label='Falso Positivo', color='#ff6b6b')
        if scores_tp:
            ax3.hist(scores_tp, bins=20, alpha=0.7, label='Anomalía Real', color='#4ecdc4')

        ax3.set_xlabel('Anomaly Score', fontweight='bold')
        ax3.set_ylabel('Frecuencia', fontweight='bold')
        ax3.set_title('Distribución de Scores por Clasificación', fontweight='bold')
        ax3.legend()
        ax3.grid(True, alpha=0.3, axis='y')

        # 4. Estadísticas generales
        ax4 = axes[1, 1]
        ax4.axis('off')

        n_total = len(self.clasificaciones)
        n_anomalias = sum(1 for v in self.clasificaciones.values() if v['es_anomalia_real'])
        n_falsos = n_total - n_anomalias

        stats_text = f"""
        📊 ESTADÍSTICAS DE RETROALIMENTACIÓN

        Total clasificaciones: {n_total}

        Anomalías reales: {n_anomalias} ({n_anomalias/n_total*100:.1f}%)
        Falsos positivos: {n_falsos} ({n_falsos/n_total*100:.1f}%)

        {'✅ Modelo supervisado entrenado' if self.modelo_supervisado else '⏳ Modelo no entrenado aún'}

        Precisión estimada del sistema:
        {'(Requiere más clasificaciones)' if n_total < 30 else f'{n_anomalias/n_total*100:.1f}%'}
        """

        ax4.text(0.1, 0.5, stats_text, fontsize=12, verticalalignment='center',
                family='monospace', bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.3))

        plt.suptitle('🎯 Análisis de Retroalimentación del Usuario',
                     fontsize=16, fontweight='bold')
        plt.tight_layout()

        plt.savefig(output_file, dpi=300, bbox_inches='tight')
        print(f"\n💾 Visualización guardada: {output_file}")
        plt.close()


def workflow_completo_con_retroalimentacion():
    """Workflow completo con retroalimentación del usuario"""

    print("="*70)
    print("🎯 SISTEMA DE DETECCIÓN CON RETROALIMENTACIÓN DEL USUARIO")
    print("="*70)

    # 1. Cargar datos y ejecutar detección base
    print("\n📂 Paso 1: Cargando datos y ejecutando detección base...")
    df = pd.read_csv('consumos_uptc_hackday/consumos_uptc_imputados.csv')
    df['timestamp'] = pd.to_datetime(df['timestamp'])

    detector = DetectorAnomaliasMejorado(df, contamination=0.03)
    detector.preparar_features_contextuales()
    detector.detectar_anomalias_ml_contextual()

    # 2. Crear sistema de retroalimentación
    print("\n📝 Paso 2: Inicializando sistema de retroalimentación...")
    sistema = SistemaRetroalimentacion(detector)

    # 3. Mostrar menú interactivo
    while True:
        print(f"\n{'='*70}")
        print("🎯 MENÚ PRINCIPAL")
        print(f"{'='*70}")
        print("1. Filtrar y clasificar anomalías por mes")
        print("2. Ver estadísticas de clasificaciones")
        print("3. Entrenar modelo supervisado")
        print("4. Aplicar modelo híbrido (IF + Supervisado)")
        print("5. Generar visualizaciones")
        print("6. Salir")
        print(f"{'='*70}")

        opcion = input("\nSelecciona una opción (1-6): ").strip()

        if opcion == '1':
            # Filtrar por mes y clasificar
            año = int(input("Ingresa el año (ej: 2024): ").strip())
            mes = int(input("Ingresa el mes (1-12): ").strip())

            anomalias_mes = sistema.filtrar_anomalias_por_mes(año, mes)

            if anomalias_mes is not None and len(anomalias_mes) > 0:
                clasificar = input("\n¿Deseas clasificar estas anomalías? (s/n): ").strip().lower()
                if clasificar == 's':
                    limite = int(input("¿Cuántas anomalías deseas clasificar? (máx 50): ").strip() or "20")
                    sistema.clasificar_anomalias_interactivo(anomalias_mes, limite=min(limite, 50))

        elif opcion == '2':
            # Estadísticas
            print(f"\n{'='*70}")
            print(f"📊 ESTADÍSTICAS DE CLASIFICACIONES")
            print(f"{'='*70}")
            print(f"Total clasificaciones: {len(sistema.clasificaciones)}")

            if len(sistema.clasificaciones) > 0:
                n_reales = sum(1 for v in sistema.clasificaciones.values() if v['es_anomalia_real'])
                n_falsos = len(sistema.clasificaciones) - n_reales
                print(f"Anomalías reales:      {n_reales} ({n_reales/len(sistema.clasificaciones)*100:.1f}%)")
                print(f"Falsos positivos:      {n_falsos} ({n_falsos/len(sistema.clasificaciones)*100:.1f}%)")

        elif opcion == '3':
            # Entrenar modelo
            sistema.entrenar_modelo_supervisado(min_muestras=30)

        elif opcion == '4':
            # Aplicar modelo híbrido
            anomalias_refinadas = sistema.aplicar_modelo_hibrido()
            if anomalias_refinadas is not None:
                sistema.generar_reporte_mejorado(anomalias_refinadas)

        elif opcion == '5':
            # Visualizaciones
            sistema.visualizar_mejoras()
            detector.visualizar_anomalias_contextuales()

        elif opcion == '6':
            print("\n👋 ¡Hasta pronto!")
            break

        else:
            print("⚠️ Opción inválida")


if __name__ == "__main__":
    workflow_completo_con_retroalimentacion()
