"""
═══════════════════════════════════════════════════════════════════════════
📖 EJEMPLO DE USO - Sistema de Retroalimentación
═══════════════════════════════════════════════════════════════════════════

Este script muestra cómo usar el sistema de retroalimentación de forma
programática (sin el menú interactivo).

Útil para:
- Automatizaciones
- Procesamiento por lotes
- Integración con otros sistemas
"""

import pandas as pd
from deteccion_anomalias_mejorado_v2 import DetectorAnomaliasMejorado
from clasificacion_retroalimentacion import SistemaRetroalimentacion


def ejemplo_basico():
    """Ejemplo básico de uso del sistema"""

    print("="*70)
    print("📖 EJEMPLO 1: USO BÁSICO")
    print("="*70)

    # 1. Cargar datos
    print("\n1️⃣ Cargando datos...")
    df = pd.read_csv('consumos_uptc_hackday/consumos_uptc_imputados.csv')
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    print(f"   ✅ Cargados {len(df):,} registros")

    # 2. Crear detector base
    print("\n2️⃣ Ejecutando detección base...")
    detector = DetectorAnomaliasMejorado(df, contamination=0.03)
    detector.preparar_features_contextuales()
    detector.detectar_anomalias_ml_contextual()
    print(f"   ✅ Anomalías detectadas: {len(detector.anomalias_ml):,}")

    # 3. Crear sistema de retroalimentación
    print("\n3️⃣ Inicializando sistema de retroalimentación...")
    sistema = SistemaRetroalimentacion(detector)
    print(f"   ✅ Clasificaciones previas: {len(sistema.clasificaciones)}")

    # 4. Filtrar anomalías por mes
    print("\n4️⃣ Filtrando anomalías de Junio 2024...")
    anomalias_junio = sistema.filtrar_anomalias_por_mes(2024, 6)

    if anomalias_junio is not None:
        print(f"   ✅ Anomalías encontradas: {len(anomalias_junio)}")

        # Mostrar top 5
        print("\n   Top 5 anomalías más severas:")
        for idx, row in anomalias_junio.nlargest(5, 'anomalia_score').iterrows():
            print(f"      • {row['timestamp']} | {row['sede']} | {row['energia_total_kwh']:.1f} kWh")

    return detector, sistema


def ejemplo_filtrado_multiple_meses():
    """Ejemplo de filtrado de múltiples meses"""

    print("\n\n" + "="*70)
    print("📖 EJEMPLO 2: ANÁLISIS DE MÚLTIPLES MESES")
    print("="*70)

    # Cargar datos
    df = pd.read_csv('consumos_uptc_hackday/consumos_uptc_imputados.csv')
    df['timestamp'] = pd.to_datetime(df['timestamp'])

    detector = DetectorAnomaliasMejorado(df, contamination=0.03)
    detector.preparar_features_contextuales()
    detector.detectar_anomalias_ml_contextual()

    sistema = SistemaRetroalimentacion(detector)

    # Analizar varios meses
    meses_analizar = [(2024, 1), (2024, 2), (2024, 3), (2024, 4), (2024, 5), (2024, 6)]

    resumen = []

    for año, mes in meses_analizar:
        anomalias = sistema.filtrar_anomalias_por_mes(año, mes)

        if anomalias is not None and len(anomalias) > 0:
            resumen.append({
                'año': año,
                'mes': mes,
                'n_anomalias': len(anomalias),
                'consumo_promedio': anomalias['energia_total_kwh'].mean(),
                'score_promedio': anomalias['anomalia_score'].mean(),
                'sede_mas_anomalias': anomalias['sede'].value_counts().index[0]
            })

    # Mostrar resumen
    print("\n📊 Resumen de anomalías por mes:")
    print("-" * 70)

    df_resumen = pd.DataFrame(resumen)
    for _, row in df_resumen.iterrows():
        print(f"   {row['año']}/{row['mes']:02d}: {row['n_anomalias']:3d} anomalías | "
              f"Sede crítica: {row['sede_mas_anomalias']:20s} | "
              f"Consumo prom: {row['consumo_promedio']:6.1f} kWh")


def ejemplo_con_clasificaciones_simuladas():
    """
    Ejemplo simulando clasificaciones del usuario
    (para testing o demo)
    """

    print("\n\n" + "="*70)
    print("📖 EJEMPLO 3: SIMULACIÓN DE CLASIFICACIONES")
    print("="*70)
    print("⚠️  Este ejemplo simula clasificaciones para demostración")

    # Cargar datos
    df = pd.read_csv('consumos_uptc_hackday/consumos_uptc_imputados.csv')
    df['timestamp'] = pd.to_datetime(df['timestamp'])

    detector = DetectorAnomaliasMejorado(df, contamination=0.03)
    detector.preparar_features_contextuales()
    detector.detectar_anomalias_ml_contextual()

    sistema = SistemaRetroalimentacion(detector, archivo_clasificaciones='clasificaciones_simuladas.json')

    # Simular clasificaciones (solo para demo - NO hacer esto en producción)
    print("\n🔄 Simulando 40 clasificaciones...")

    anomalias = detector.anomalias_ml.nlargest(40, 'anomalia_score')

    for idx, row in anomalias.iterrows():
        key = f"{row['timestamp']}_{row['sede']}"

        # Criterio de simulación simple:
        # Si desviación > 50% → probablemente anomalía real
        # Si desviación < 30% → probablemente falso positivo
        desviacion = row['desviacion_baseline']

        if desviacion > 0.5:
            es_anomalia = True
        elif desviacion < 0.3:
            es_anomalia = False
        else:
            # Zona gris: random pero con bias hacia anomalía si score alto
            es_anomalia = (row['anomalia_score'] > 0.7)

        sistema.clasificaciones[key] = {
            'timestamp': str(row['timestamp']),
            'sede': row['sede'],
            'energia_kwh': float(row['energia_total_kwh']),
            'consumo_esperado': float(row['consumo_esperado']),
            'anomalia_score': float(row['anomalia_score']),
            'es_anomalia_real': es_anomalia,
            'fecha_clasificacion': str(pd.Timestamp.now()),
            'contexto': detector._describir_contexto(row)
        }

    sistema._guardar_clasificaciones()

    print(f"   ✅ 40 clasificaciones simuladas")

    # Entrenar modelo
    print("\n🤖 Entrenando modelo supervisado...")
    modelo = sistema.entrenar_modelo_supervisado(min_muestras=30)

    if modelo is not None:
        print("   ✅ Modelo entrenado exitosamente")

        # Aplicar modelo híbrido
        print("\n🔄 Aplicando modelo híbrido...")
        anomalias_refinadas = sistema.aplicar_modelo_hibrido()

        if anomalias_refinadas is not None:
            print(f"   ✅ Anomalías refinadas: {len(anomalias_refinadas)}")

            # Generar reporte
            sistema.generar_reporte_mejorado(anomalias_refinadas, 'anomalias_refinadas_ejemplo.csv')

            # Visualizaciones
            print("\n📊 Generando visualizaciones...")
            sistema.visualizar_mejoras('mejoras_modelo_ejemplo.png')
            detector.visualizar_anomalias_contextuales('anomalias_ejemplo.png')


def ejemplo_estadisticas():
    """Ejemplo de análisis de estadísticas de clasificaciones"""

    print("\n\n" + "="*70)
    print("📖 EJEMPLO 4: ANÁLISIS DE ESTADÍSTICAS")
    print("="*70)

    # Cargar datos
    df = pd.read_csv('consumos_uptc_hackday/consumos_uptc_imputados.csv')
    df['timestamp'] = pd.to_datetime(df['timestamp'])

    detector = DetectorAnomaliasMejorado(df, contamination=0.03)
    detector.preparar_features_contextuales()
    detector.detectar_anomalias_ml_contextual()

    sistema = SistemaRetroalimentacion(detector)

    if len(sistema.clasificaciones) > 0:
        print(f"\n📊 Estadísticas de clasificaciones:")
        print("-" * 70)

        # Contadores
        n_total = len(sistema.clasificaciones)
        n_reales = sum(1 for v in sistema.clasificaciones.values() if v['es_anomalia_real'])
        n_falsos = n_total - n_reales

        print(f"   Total clasificaciones:  {n_total}")
        print(f"   Anomalías reales:       {n_reales} ({n_reales/n_total*100:.1f}%)")
        print(f"   Falsos positivos:       {n_falsos} ({n_falsos/n_total*100:.1f}%)")

        # Análisis por sede
        print(f"\n   Clasificaciones por sede:")
        sedes_count = {}
        for v in sistema.clasificaciones.values():
            sede = v['sede']
            if sede not in sedes_count:
                sedes_count[sede] = {'real': 0, 'falso': 0}

            if v['es_anomalia_real']:
                sedes_count[sede]['real'] += 1
            else:
                sedes_count[sede]['falso'] += 1

        for sede, counts in sorted(sedes_count.items(), key=lambda x: x[1]['real'] + x[1]['falso'], reverse=True):
            total = counts['real'] + counts['falso']
            print(f"      {sede:30s}: {total:3d} ({counts['real']:2d} reales, {counts['falso']:2d} falsos)")

        # Estadísticas de scores
        scores_reales = [v['anomalia_score'] for v in sistema.clasificaciones.values() if v['es_anomalia_real']]
        scores_falsos = [v['anomalia_score'] for v in sistema.clasificaciones.values() if not v['es_anomalia_real']]

        if scores_reales:
            print(f"\n   Score promedio anomalías reales: {np.mean(scores_reales):.3f}")
        if scores_falsos:
            print(f"   Score promedio falsos positivos: {np.mean(scores_falsos):.3f}")
    else:
        print("⚠️  No hay clasificaciones disponibles")
        print("   Primero clasifica algunas anomalías usando el sistema interactivo")


def ejemplo_filtrado_avanzado():
    """Ejemplo de filtrado avanzado de anomalías"""

    print("\n\n" + "="*70)
    print("📖 EJEMPLO 5: FILTRADO AVANZADO")
    print("="*70)

    # Cargar datos
    df = pd.read_csv('consumos_uptc_hackday/consumos_uptc_imputados.csv')
    df['timestamp'] = pd.to_datetime(df['timestamp'])

    detector = DetectorAnomaliasMejorado(df, contamination=0.03)
    detector.preparar_features_contextuales()
    detector.detectar_anomalias_ml_contextual()

    # Filtros personalizados
    anomalias = detector.anomalias_ml.copy()

    # 1. Anomalías nocturnas (22:00 - 05:00)
    print("\n1️⃣ Anomalías nocturnas:")
    nocturnas = anomalias[anomalias['es_noche'] == 1]
    print(f"   Total: {len(nocturnas)}")
    if len(nocturnas) > 0:
        print(f"   Top 3 sedes:")
        top_sedes = nocturnas['sede'].value_counts().head(3)
        for sede, count in top_sedes.items():
            print(f"      • {sede}: {count} anomalías")

    # 2. Anomalías en días laborables
    print("\n2️⃣ Anomalías en días laborables:")
    laborables = anomalias[anomalias['es_laborable'] == 1]
    print(f"   Total: {len(laborables)}")
    if len(laborables) > 0:
        print(f"   Consumo promedio: {laborables['energia_total_kwh'].mean():.1f} kWh")

    # 3. Anomalías en vacaciones
    print("\n3️⃣ Anomalías en períodos de vacaciones:")
    vacaciones = anomalias[anomalias['es_vacaciones'] == True]
    print(f"   Total: {len(vacaciones)}")
    if len(vacaciones) > 0:
        ahorro_potencial = (vacaciones['energia_total_kwh'] - vacaciones['consumo_esperado']).sum()
        print(f"   Ahorro potencial: {ahorro_potencial:.1f} kWh")

    # 4. Anomalías con alta desviación (>50%)
    print("\n4️⃣ Anomalías con desviación > 50%:")
    alta_desviacion = anomalias[anomalias['desviacion_baseline'] > 0.5]
    print(f"   Total: {len(alta_desviacion)}")
    if len(alta_desviacion) > 0:
        print(f"   Desviación máxima: {alta_desviacion['desviacion_baseline'].max()*100:.1f}%")
        print(f"   Top anomalía:")
        top = alta_desviacion.nlargest(1, 'desviacion_baseline').iloc[0]
        print(f"      {top['timestamp']} | {top['sede']}")
        print(f"      Consumo: {top['energia_total_kwh']:.1f} kWh | Esperado: {top['consumo_esperado']:.1f} kWh")


if __name__ == "__main__":
    """Ejecutar todos los ejemplos"""

    import sys

    print("╔" + "═"*68 + "╗")
    print("║" + " "*20 + "EJEMPLOS DE USO" + " "*33 + "║")
    print("║" + " "*10 + "Sistema de Retroalimentación - UPTC" + " "*23 + "║")
    print("╚" + "═"*68 + "╝")

    # Menú de ejemplos
    print("\nSelecciona un ejemplo para ejecutar:\n")
    print("1. Ejemplo básico de uso")
    print("2. Análisis de múltiples meses")
    print("3. Simulación de clasificaciones (DEMO)")
    print("4. Análisis de estadísticas")
    print("5. Filtrado avanzado de anomalías")
    print("6. Ejecutar todos los ejemplos")
    print("0. Salir\n")

    opcion = input("Opción (0-6): ").strip()

    if opcion == '1':
        ejemplo_basico()
    elif opcion == '2':
        ejemplo_filtrado_multiple_meses()
    elif opcion == '3':
        ejemplo_con_clasificaciones_simuladas()
    elif opcion == '4':
        ejemplo_estadisticas()
    elif opcion == '5':
        ejemplo_filtrado_avanzado()
    elif opcion == '6':
        ejemplo_basico()
        ejemplo_filtrado_multiple_meses()
        ejemplo_estadisticas()
        ejemplo_filtrado_avanzado()

        # Preguntar si ejecutar simulación
        resp = input("\n¿Ejecutar también la simulación de clasificaciones? (s/n): ").strip().lower()
        if resp == 's':
            ejemplo_con_clasificaciones_simuladas()
    elif opcion == '0':
        print("\n👋 ¡Hasta pronto!")
        sys.exit(0)
    else:
        print("⚠️  Opción inválida")
        sys.exit(1)

    print("\n" + "="*70)
    print("✅ EJEMPLOS COMPLETADOS")
    print("="*70)
