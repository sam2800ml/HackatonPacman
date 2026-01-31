"""
Módulo de Predicción Semanal para Dashboard UPTC
Permite predecir consumo energético de los próximos 6 días
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from xgboost import XGBRegressor
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
from sklearn.preprocessing import LabelEncoder
import warnings
warnings.filterwarnings('ignore')


class PredictorSemanal:
    """
    Predictor de consumo energético para 6 días
    """

    def __init__(self, df_path='consumos_uptc_hackday/consumos_uptc_imputados.csv'):
        """
        Inicializa el predictor cargando los datos

        Args:
            df_path: Ruta al archivo CSV de datos
        """
        self.df = pd.read_csv(df_path)
        self.df['timestamp'] = pd.to_datetime(self.df['timestamp'])
        self.df = self.df.sort_values('timestamp')
        self.modelo = None
        self.label_encoders = {}
        self.feature_cols = None

    def crear_features(self, df):
        """
        Crea features temporales y de lag sin leakage
        """
        df = df.copy()

        # Temporales cíclicas
        df['hora_sin'] = np.sin(2 * np.pi * df['hora'] / 24)
        df['hora_cos'] = np.cos(2 * np.pi * df['hora'] / 24)
        df['dia_sin'] = np.sin(2 * np.pi * df['dia_semana'] / 7)
        df['dia_cos'] = np.cos(2 * np.pi * df['dia_semana'] / 7)
        df['mes_sin'] = np.sin(2 * np.pi * df['mes'] / 12)
        df['mes_cos'] = np.cos(2 * np.pi * df['mes'] / 12)

        # Calendario
        df['es_laborable'] = (~df['es_fin_semana']) & (~df['es_festivo'])
        df['es_horario_laboral'] = ((df['hora'] >= 7) & (df['hora'] <= 18)).astype(int)
        df['es_horario_comedor'] = ((df['hora'] >= 11) & (df['hora'] <= 14)).astype(int)
        df['es_noche'] = ((df['hora'] >= 22) | (df['hora'] <= 5)).astype(int)
        df['es_madrugada'] = ((df['hora'] >= 0) & (df['hora'] <= 6)).astype(int)

        # Interacciones
        df['laborable_x_hora'] = df['es_laborable'] * df['hora']
        df['ocupacion_x_temperatura'] = df['ocupacion_pct'] * df['temperatura_exterior_c']
        df['ocupacion_x_laborable'] = df['ocupacion_pct'] * df['es_laborable']

        df = df.sort_values(['sede', 'timestamp'])

        # Lags con shift para evitar leakage
        for lag in [1, 2, 3, 6, 12, 24, 48, 168]:
            df[f'energia_lag_{lag}'] = df.groupby('sede')['energia_total_kwh'].shift(lag)

        # Rolling means con shift(1)
        for window in [3, 6, 12, 24, 168]:
            df[f'energia_roll_mean_{window}'] = df.groupby('sede')['energia_total_kwh'].transform(
                lambda x: x.shift(1).rolling(window=window, min_periods=1).mean()
            )
            df[f'energia_roll_std_{window}'] = df.groupby('sede')['energia_total_kwh'].transform(
                lambda x: x.shift(1).rolling(window=window, min_periods=1).std()
            )

        # Diferencias
        df['energia_diff_1'] = df.groupby('sede')['energia_total_kwh'].diff(1)
        df['energia_diff_24'] = df.groupby('sede')['energia_total_kwh'].diff(24)

        return df

    def preparar_features(self, df_features):
        """
        Prepara features para el modelo
        """
        # Excluir columnas con leakage
        exclude_cols = [
            'reading_id', 'timestamp', 'energia_total_kwh',
            'energia_comedor_kwh', 'energia_salones_kwh',
            'energia_laboratorios_kwh', 'energia_auditorios_kwh',
            'energia_oficinas_kwh', 'potencia_total_kw', 'co2_kg',
            'sede', 'dia_nombre',
        ]

        feature_cols = [col for col in df_features.columns if col not in exclude_cols]

        # Codificar categóricas
        for col in ['sede_id', 'periodo_academico']:
            if col in df_features.columns and col in feature_cols:
                if col not in self.label_encoders:
                    self.label_encoders[col] = LabelEncoder()
                    df_features[col] = self.label_encoders[col].fit_transform(df_features[col])
                else:
                    df_features[col] = self.label_encoders[col].transform(df_features[col])

        return df_features, feature_cols

    def entrenar(self, fecha_inicio):
        """
        Entrena el modelo con datos hasta fecha_inicio - 1 día

        Args:
            fecha_inicio: Fecha de inicio de predicción (datetime, date o string)

        Returns:
            dict con estadísticas de entrenamiento
        """
        if isinstance(fecha_inicio, str):
            fecha_inicio = pd.to_datetime(fecha_inicio)
        elif not isinstance(fecha_inicio, datetime):
            # Convertir date a datetime
            fecha_inicio = pd.to_datetime(fecha_inicio)

        fecha_fin_train = fecha_inicio - timedelta(days=1)
        
        # Verificar que hay datos históricos disponibles hasta 1 día antes
        ultima_fecha_datos = self.df['timestamp'].max()
        if fecha_fin_train > ultima_fecha_datos:
            raise ValueError(
                f"No hay datos históricos suficientes para entrenar. "
                f"Se requieren datos hasta {fecha_fin_train.date()}, "
                f"pero solo hay datos hasta {ultima_fecha_datos.date()}. "
                f"La fecha de inicio máxima para predecir es {(ultima_fecha_datos + timedelta(days=1)).date()}"
            )

        # Verificar datos suficientes
        datos_train = self.df[self.df['timestamp'] <= fecha_fin_train]
        if len(datos_train) < 168:
            raise ValueError("Datos insuficientes para entrenamiento (mínimo 168 horas)")

        # Crear features
        df_features = self.crear_features(self.df)
        df_model = df_features.dropna()

        # Preparar features
        df_model, self.feature_cols = self.preparar_features(df_model)

        # Dividir datos
        train_mask = df_model['timestamp'] <= fecha_fin_train
        X_train = df_model[train_mask][self.feature_cols]
        y_train = df_model[train_mask]['energia_total_kwh']

        # Entrenar XGBoost
        self.modelo = XGBRegressor(
            n_estimators=200,
            learning_rate=0.05,
            max_depth=6,
            subsample=0.8,
            colsample_bytree=0.8,
            random_state=42,
            n_jobs=-1
        )

        self.modelo.fit(X_train, y_train, verbose=False)

        # Calcular métricas de entrenamiento
        y_train_pred = self.modelo.predict(X_train)
        train_r2 = r2_score(y_train, y_train_pred)
        train_mae = mean_absolute_error(y_train, y_train_pred)

        return {
            'registros_train': len(X_train),
            'r2_train': train_r2,
            'mae_train': train_mae,
            'fecha_fin_train': fecha_fin_train
        }

    def predecir(self, fecha_inicio, dias=6):
        """
        Predice consumo para los próximos N días

        Args:
            fecha_inicio: Fecha de inicio de predicción (datetime, date o string)
            dias: Número de días a predecir (default 6)

        Returns:
            DataFrame con predicciones y datos reales (si existen)
        """
        if isinstance(fecha_inicio, str):
            fecha_inicio = pd.to_datetime(fecha_inicio)
        elif not isinstance(fecha_inicio, datetime):
            # Convertir date a datetime
            fecha_inicio = pd.to_datetime(fecha_inicio)

        if self.modelo is None:
            raise ValueError("Debe entrenar el modelo primero con .entrenar()")

        fecha_fin = fecha_inicio + timedelta(days=dias-1)
        
        # Verificar rango de predicción
        ultima_fecha_datos = self.df['timestamp'].max()
        fecha_fin_prediccion = fecha_fin + timedelta(hours=23)
        
        # PASO 1: Extender el DataFrame con fechas futuras si es necesario
        # Ahora siempre generamos las fechas futuras si no existen en el dataset
        if fecha_fin_prediccion > ultima_fecha_datos:
            # Necesitamos generar filas para fechas futuras
            sedes = self.df['sede'].unique()

            # Crear timestamps cada hora desde fecha_inicio o última fecha + 1 hora
            inicio_generacion = max(fecha_inicio, ultima_fecha_datos + timedelta(hours=1))
            
            timestamps_futuros = pd.date_range(
                start=inicio_generacion,
                end=fecha_fin_prediccion,
                freq='H'
            )

            # Crear todas las combinaciones de sedes y timestamps
            filas_futuras = []
            for sede in sedes:
                # Obtener valores de contexto de las últimas filas de esa sede para patrones
                ultimas_filas_sede = self.df[self.df['sede'] == sede].tail(24*7)  # Última semana
                
                for ts in timestamps_futuros:
                    # Buscar una fila similar (mismo día de semana y hora) para inferir contexto
                    filas_similares = ultimas_filas_sede[
                        (ultimas_filas_sede['hora'] == ts.hour) &
                        (ultimas_filas_sede['dia_semana'] == ts.dayofweek)
                    ]
                    
                    if len(filas_similares) > 0:
                        # Usar valores promedio de filas similares
                        fila_base = filas_similares.iloc[-1].to_dict()
                    else:
                        # Usar la última fila disponible
                        fila_base = ultimas_filas_sede.iloc[-1].to_dict()

                    # Actualizar valores temporales
                    fila_base['timestamp'] = ts
                    fila_base['hora'] = ts.hour
                    fila_base['dia_semana'] = ts.dayofweek
                    fila_base['mes'] = ts.month
                    fila_base['trimestre'] = (ts.month - 1) // 3 + 1
                    fila_base['año'] = ts.year
                    fila_base['dia_nombre'] = ts.day_name()
                    fila_base['es_fin_semana'] = bool(ts.dayofweek >= 5)
                    
                    # Mantener es_festivo de la fila base si existe, sino asumir False
                    if 'es_festivo' not in fila_base:
                        fila_base['es_festivo'] = False
                    
                    # Inferir periodo académico basado en mes
                    if ts.month in [1, 2, 3, 4, 5]:
                        fila_base['periodo_academico'] = 'semestre_1'
                    elif ts.month in [7, 8, 9, 10, 11]:
                        fila_base['periodo_academico'] = 'semestre_2'
                    else:
                        fila_base['periodo_academico'] = 'vacaciones'
                    
                    # Estimación de ocupación basada en horario y día
                    if ts.dayofweek >= 5:  # Fin de semana
                        fila_base['ocupacion_pct'] = 10 if 8 <= ts.hour <= 16 else 0
                    elif 7 <= ts.hour <= 18:  # Horario laboral entre semana
                        fila_base['ocupacion_pct'] = 70
                    elif 19 <= ts.hour <= 21:  # Tarde
                        fila_base['ocupacion_pct'] = 30
                    else:  # Noche/madrugada
                        fila_base['ocupacion_pct'] = 0
                    
                    # Temperatura: usar promedio o estimar por mes
                    if 'temperatura_exterior_c' not in fila_base or pd.isna(fila_base['temperatura_exterior_c']):
                        # Temperatura estimada por mes para Tunja (promedio)
                        temp_por_mes = {1: 14, 2: 14, 3: 14, 4: 14, 5: 14, 6: 13,
                                       7: 13, 8: 13, 9: 13, 10: 14, 11: 14, 12: 14}
                        fila_base['temperatura_exterior_c'] = temp_por_mes.get(ts.month, 14)
                    
                    # Marcar energía como desconocida (a predecir)
                    fila_base['energia_total_kwh'] = np.nan
                    fila_base['energia_comedor_kwh'] = np.nan
                    fila_base['energia_salones_kwh'] = np.nan
                    fila_base['energia_laboratorios_kwh'] = np.nan
                    fila_base['energia_auditorios_kwh'] = np.nan
                    fila_base['energia_oficinas_kwh'] = np.nan

                    filas_futuras.append(fila_base)

            df_futuro = pd.DataFrame(filas_futuras)

            # Combinar datos históricos con futuro
            df_extendido = pd.concat([self.df, df_futuro], ignore_index=True)
            df_extendido = df_extendido.sort_values(['sede', 'timestamp']).reset_index(drop=True)
        else:
            df_extendido = self.df.copy()

        # PASO 2: Crear features con el DataFrame extendido
        df_features = self.crear_features(df_extendido)

        # PASO 3: Preparar solo para predicción (dropna solo en features, no en target)
        # Primero guardamos el target
        energia_real = df_features['energia_total_kwh'].copy()

        # Preparar features
        df_model, _ = self.preparar_features(df_features)

        # Restaurar target
        df_model['energia_total_kwh'] = energia_real

        # Eliminar filas donde las FEATURES tienen NaN (pero mantener donde solo el target es NaN)
        features_cols_check = [col for col in self.feature_cols if col in df_model.columns]
        df_model = df_model.dropna(subset=features_cols_check)

        # PASO 4: Filtrar periodo de predicción
        test_mask = (df_model['timestamp'] >= fecha_inicio) & \
                   (df_model['timestamp'] <= fecha_fin + timedelta(hours=23))

        if test_mask.sum() == 0:
            raise ValueError(f"No hay datos para predecir en el rango {fecha_inicio.date()} a {fecha_fin.date()}")

        X_test = df_model[test_mask][self.feature_cols]

        # PASO 5: Predecir
        y_pred = self.modelo.predict(X_test)

        # PASO 6: Crear DataFrame de resultados
        resultados = df_model[test_mask][['timestamp', 'sede', 'hora', 'energia_total_kwh']].copy()
        resultados['prediccion_kwh'] = y_pred

        # Verificar si hay datos reales
        datos_reales_disponibles = resultados['energia_total_kwh'].notna().sum() > 0

        if datos_reales_disponibles:
            # Solo calcular error para filas con datos reales
            mask_real = resultados['energia_total_kwh'].notna()
            resultados.loc[mask_real, 'error'] = resultados.loc[mask_real, 'energia_total_kwh'] - resultados.loc[mask_real, 'prediccion_kwh']
            resultados.loc[mask_real, 'error_abs'] = np.abs(resultados.loc[mask_real, 'error'])
            resultados.loc[mask_real, 'error_pct'] = (resultados.loc[mask_real, 'error_abs'] / (resultados.loc[mask_real, 'energia_total_kwh'] + 0.01)) * 100

        return resultados, datos_reales_disponibles

    def calcular_metricas(self, resultados):
        """
        Calcula métricas de precisión

        Args:
            resultados: DataFrame con predicciones y datos reales

        Returns:
            dict con métricas globales, por día y por sede
        """
        if 'energia_total_kwh' not in resultados.columns or \
           resultados['energia_total_kwh'].isna().all():
            return None

        y_real = resultados['energia_total_kwh'].values
        y_pred = resultados['prediccion_kwh'].values

        def calc_mape(y_real, y_pred, eps=0.01):
            mask = np.abs(y_real) > eps
            return np.mean(np.abs((y_real[mask] - y_pred[mask]) / y_real[mask])) * 100 \
                   if mask.sum() > 0 else np.nan

        # Métricas globales
        metricas_globales = {
            'rmse': np.sqrt(mean_squared_error(y_real, y_pred)),
            'mae': mean_absolute_error(y_real, y_pred),
            'r2': r2_score(y_real, y_pred),
            'mape': calc_mape(y_real, y_pred)
        }

        # Métricas por día
        resultados['fecha'] = resultados['timestamp'].dt.date
        metricas_dia = []

        for fecha in sorted(resultados['fecha'].unique()):
            datos = resultados[resultados['fecha'] == fecha]
            metricas_dia.append({
                'fecha': fecha,
                'rmse': np.sqrt(mean_squared_error(datos['energia_total_kwh'], datos['prediccion_kwh'])),
                'mae': mean_absolute_error(datos['energia_total_kwh'], datos['prediccion_kwh']),
                'r2': r2_score(datos['energia_total_kwh'], datos['prediccion_kwh']),
                'mape': calc_mape(datos['energia_total_kwh'].values, datos['prediccion_kwh'].values),
                'consumo_real': datos['energia_total_kwh'].sum(),
                'consumo_pred': datos['prediccion_kwh'].sum()
            })

        df_metricas_dia = pd.DataFrame(metricas_dia)

        # Métricas por sede
        metricas_sede = []

        for sede in sorted(resultados['sede'].unique()):
            datos = resultados[resultados['sede'] == sede]
            if len(datos) > 0:
                metricas_sede.append({
                    'sede': sede,
                    'rmse': np.sqrt(mean_squared_error(datos['energia_total_kwh'], datos['prediccion_kwh'])),
                    'mae': mean_absolute_error(datos['energia_total_kwh'], datos['prediccion_kwh']),
                    'r2': r2_score(datos['energia_total_kwh'], datos['prediccion_kwh']),
                    'mape': calc_mape(datos['energia_total_kwh'].values, datos['prediccion_kwh'].values)
                })

        df_metricas_sede = pd.DataFrame(metricas_sede)

        return {
            'globales': metricas_globales,
            'por_dia': df_metricas_dia,
            'por_sede': df_metricas_sede
        }

    def obtener_rango_fechas_disponibles(self):
        """
        Obtiene el rango de fechas disponibles en los datos

        Returns:
            tuple (fecha_min, fecha_max)
        """
        return (
            self.df['timestamp'].min().date(),
            self.df['timestamp'].max().date()
        )


def predecir_semana(fecha_inicio, df_path='consumos_uptc_hackday/consumos_uptc_imputados.csv', dias=6):
    """
    Función helper para predecir una semana completa

    Args:
        fecha_inicio: Fecha de inicio (string o datetime)
        df_path: Ruta al archivo de datos
        dias: Número de días a predecir

    Returns:
        tuple (resultados_df, metricas_dict, tiene_datos_reales, info_entrenamiento)
    """
    predictor = PredictorSemanal(df_path)

    # Entrenar
    info_train = predictor.entrenar(fecha_inicio)

    # Predecir
    resultados, tiene_datos_reales = predictor.predecir(fecha_inicio, dias)

    # Calcular métricas si hay datos reales
    metricas = predictor.calcular_metricas(resultados) if tiene_datos_reales else None

    return resultados, metricas, tiene_datos_reales, info_train
