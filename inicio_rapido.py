"""
═══════════════════════════════════════════════════════════════════════════
🚀 INICIO RÁPIDO - Sistema de Retroalimentación de Anomalías UPTC
═══════════════════════════════════════════════════════════════════════════

Script simplificado para empezar a usar el sistema inmediatamente.

Uso:
    python inicio_rapido.py
"""

import pandas as pd
import os
import sys
from datetime import datetime


def verificar_requisitos():
    """Verifica que todo esté listo para ejecutar"""

    print("🔍 Verificando requisitos...")

    # 1. Verificar archivos necesarios
    archivos_necesarios = [
        'deteccion_anomalias_mejorado_v2.py',
        'clasificacion_retroalimentacion.py',
        'consumos_uptc_hackday/consumos_uptc_imputados.csv'
    ]

    faltantes = []
    for archivo in archivos_necesarios:
        if not os.path.exists(archivo):
            faltantes.append(archivo)

    if faltantes:
        print("\n❌ Faltan archivos necesarios:")
        for archivo in faltantes:
            print(f"   • {archivo}")
        return False

    # 2. Verificar librerías
    try:
        import pandas
        import numpy
        import sklearn
        import matplotlib
        import seaborn
    except ImportError as e:
        print(f"\n❌ Falta instalar librerías: {e}")
        print("   Ejecuta: pip install pandas numpy scikit-learn matplotlib seaborn")
        return False

    print("✅ Todos los requisitos están listos\n")
    return True


def clasificar_mes_especifico():
    """Flujo guiado para clasificar anomalías de un mes"""

    print("="*70)
    print("🎯 CLASIFICACIÓN DE ANOMALÍAS POR MES")
    print("="*70)

    # Importar módulos
    from deteccion_anomalias_mejorado_v2 import DetectorAnomaliasMejorado
    from clasificacion_retroalimentacion import SistemaRetroalimentacion

    # Cargar datos
    print("\n📂 Cargando datos...")
    df = pd.read_csv('consumos_uptc_hackday/consumos_uptc_imputados.csv')
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    print(f"✅ {len(df):,} registros cargados")

    # Mostrar rango de fechas disponible
    fecha_min = df['timestamp'].min()
    fecha_max = df['timestamp'].max()
    print(f"\n📅 Rango de datos disponible:")
    print(f"   Desde: {fecha_min.strftime('%Y-%m-%d')}")
    print(f"   Hasta: {fecha_max.strftime('%Y-%m-%d')}")

    # Ejecutar detección
    print("\n🔄 Ejecutando detección de anomalías (esto puede tomar unos minutos)...")
    detector = DetectorAnomaliasMejorado(df, contamination=0.03)
    detector.preparar_features_contextuales()
    detector.detectar_anomalias_ml_contextual()
    print(f"✅ Detección completada: {len(detector.anomalias_ml):,} anomalías encontradas")

    # Crear sistema de retroalimentación
    sistema = SistemaRetroalimentacion(detector)

    # Solicitar mes
    print("\n" + "="*70)
    while True:
        try:
            año = int(input("Ingresa el año (ej: 2024): ").strip())
            mes = int(input("Ingresa el mes (1-12): ").strip())

            if 1 <= mes <= 12:
                break
            else:
                print("⚠️ El mes debe estar entre 1 y 12")
        except ValueError:
            print("⚠️ Por favor ingresa números válidos")

    # Filtrar anomalías
    anomalias_mes = sistema.filtrar_anomalias_por_mes(año, mes)

    if anomalias_mes is None or len(anomalias_mes) == 0:
        print(f"\n⚠️ No se encontraron anomalías en {año}/{mes:02d}")
        print("   Intenta con otro mes")
        return

    # Preguntar cuántas clasificar
    print(f"\n📊 Se encontraron {len(anomalias_mes)} anomalías en {año}/{mes:02d}")

    while True:
        try:
            limite = input(f"\n¿Cuántas anomalías deseas clasificar? (1-{min(len(anomalias_mes), 50)}): ").strip()
            limite = int(limite) if limite else 10

            if 1 <= limite <= min(len(anomalias_mes), 50):
                break
            else:
                print(f"⚠️ Ingresa un número entre 1 y {min(len(anomalias_mes), 50)}")
        except ValueError:
            print("⚠️ Por favor ingresa un número válido")

    # Iniciar clasificación interactiva
    print("\n" + "="*70)
    print("📝 INSTRUCCIONES:")
    print("   • Para cada anomalía, responde 's' si es real, 'n' si es falso positivo")
    print("   • Puedes escribir 'salir' en cualquier momento para terminar")
    print("   • Tus clasificaciones se guardan automáticamente")
    print("="*70)

    input("\n▶ Presiona ENTER para comenzar...")

    sistema.clasificar_anomalias_interactivo(anomalias_mes, limite=limite)

    # Resumen final
    print("\n" + "="*70)
    print("📊 RESUMEN DE LA SESIÓN")
    print("="*70)
    print(f"Total clasificaciones históricas: {len(sistema.clasificaciones)}")

    n_reales = sum(1 for v in sistema.clasificaciones.values() if v['es_anomalia_real'])
    n_falsos = len(sistema.clasificaciones) - n_reales

    print(f"   Anomalías reales:    {n_reales} ({n_reales/len(sistema.clasificaciones)*100:.1f}%)")
    print(f"   Falsos positivos:    {n_falsos} ({n_falsos/len(sistema.clasificaciones)*100:.1f}%)")

    # Sugerencia para entrenar
    if len(sistema.clasificaciones) >= 30:
        print("\n✨ ¡Tienes suficientes clasificaciones!")
        print("   Puedes entrenar el modelo supervisado para mejorar la detección.")

        entrenar = input("\n¿Deseas entrenar el modelo ahora? (s/n): ").strip().lower()
        if entrenar == 's':
            entrenar_y_aplicar_modelo(sistema)
    else:
        faltantes = 30 - len(sistema.clasificaciones)
        print(f"\n📌 Necesitas {faltantes} clasificaciones más para entrenar el modelo supervisado")
        print("   Continúa clasificando anomalías en futuras sesiones")


def entrenar_y_aplicar_modelo(sistema):
    """Entrena el modelo y aplica el híbrido"""

    print("\n" + "="*70)
    print("🤖 ENTRENAMIENTO Y APLICACIÓN DE MODELO HÍBRIDO")
    print("="*70)

    # Entrenar
    modelo = sistema.entrenar_modelo_supervisado(min_muestras=30)

    if modelo is None:
        return

    # Aplicar híbrido
    print("\n🔄 Aplicando modelo híbrido...")
    anomalias_refinadas = sistema.aplicar_modelo_hibrido()

    if anomalias_refinadas is not None:
        # Generar reporte
        sistema.generar_reporte_mejorado(anomalias_refinadas)

        # Visualizaciones
        print("\n📊 Generando visualizaciones...")
        sistema.visualizar_mejoras()
        sistema.detector.visualizar_anomalias_contextuales()

        print("\n✅ Proceso completado")
        print("   Archivos generados:")
        print("      • anomalias_refinadas.csv")
        print("      • mejoras_modelo.png")
        print("      • anomalias_contextuales.png")


def ver_estadisticas():
    """Muestra estadísticas de clasificaciones existentes"""

    print("="*70)
    print("📊 ESTADÍSTICAS DE CLASIFICACIONES")
    print("="*70)

    import json

    if not os.path.exists('clasificaciones_usuario.json'):
        print("\n⚠️ No hay clasificaciones guardadas aún")
        print("   Primero clasifica algunas anomalías")
        return

    with open('clasificaciones_usuario.json', 'r') as f:
        clasificaciones = json.load(f)

    if len(clasificaciones) == 0:
        print("\n⚠️ El archivo de clasificaciones está vacío")
        return

    # Estadísticas generales
    n_total = len(clasificaciones)
    n_reales = sum(1 for v in clasificaciones.values() if v['es_anomalia_real'])
    n_falsos = n_total - n_reales

    print(f"\n📈 Resumen general:")
    print(f"   Total clasificaciones:  {n_total}")
    print(f"   Anomalías reales:       {n_reales} ({n_reales/n_total*100:.1f}%)")
    print(f"   Falsos positivos:       {n_falsos} ({n_falsos/n_total*100:.1f}%)")

    # Por sede
    print(f"\n🏢 Por sede:")
    sedes = {}
    for v in clasificaciones.values():
        sede = v['sede']
        if sede not in sedes:
            sedes[sede] = {'real': 0, 'falso': 0}

        if v['es_anomalia_real']:
            sedes[sede]['real'] += 1
        else:
            sedes[sede]['falso'] += 1

    for sede, counts in sorted(sedes.items(), key=lambda x: x[1]['real'] + x[1]['falso'], reverse=True):
        total = counts['real'] + counts['falso']
        print(f"   {sede:30s}: {total:3d} clasificaciones")

    # Estado del modelo
    print(f"\n🤖 Estado del modelo:")
    if n_total >= 30:
        print(f"   ✅ Listo para entrenar ({n_total} clasificaciones)")
    else:
        print(f"   ⏳ Necesitas {30-n_total} clasificaciones más")


def menu_principal():
    """Menú principal simplificado"""

    print("\n" + "╔" + "═"*68 + "╗")
    print("║" + " "*15 + "🚀 INICIO RÁPIDO - SISTEMA UPTC" + " "*22 + "║")
    print("╚" + "═"*68 + "╝")

    print("\n¿Qué deseas hacer?\n")
    print("1. 📝 Clasificar anomalías de un mes específico")
    print("2. 📊 Ver estadísticas de mis clasificaciones")
    print("3. 🤖 Entrenar modelo y generar reporte")
    print("4. 📖 Ver documentación completa")
    print("0. 🚪 Salir\n")

    opcion = input("Selecciona una opción (0-4): ").strip()

    if opcion == '1':
        clasificar_mes_especifico()

    elif opcion == '2':
        ver_estadisticas()

    elif opcion == '3':
        # Cargar sistema existente
        from deteccion_anomalias_mejorado_v2 import DetectorAnomaliasMejorado
        from clasificacion_retroalimentacion import SistemaRetroalimentacion

        print("\n📂 Cargando datos...")
        df = pd.read_csv('consumos_uptc_hackday/consumos_uptc_imputados.csv')
        df['timestamp'] = pd.to_datetime(df['timestamp'])

        detector = DetectorAnomaliasMejorado(df, contamination=0.03)
        detector.preparar_features_contextuales()
        detector.detectar_anomalias_ml_contextual()

        sistema = SistemaRetroalimentacion(detector)
        entrenar_y_aplicar_modelo(sistema)

    elif opcion == '4':
        print("\n📖 La documentación completa está en:")
        print("   • README_RETROALIMENTACION.md")
        print("\n   También puedes ejecutar ejemplos con:")
        print("   • python ejemplo_uso_retroalimentacion.py")

    elif opcion == '0':
        print("\n👋 ¡Hasta pronto!")
        sys.exit(0)

    else:
        print("\n⚠️ Opción inválida")


if __name__ == "__main__":
    # Verificar requisitos
    if not verificar_requisitos():
        sys.exit(1)

    # Mostrar menú
    while True:
        try:
            menu_principal()

            # Preguntar si continuar
            continuar = input("\n¿Deseas hacer algo más? (s/n): ").strip().lower()
            if continuar != 's':
                print("\n👋 ¡Hasta pronto!")
                break

        except KeyboardInterrupt:
            print("\n\n🛑 Interrumpido por el usuario")
            print("👋 ¡Hasta pronto!")
            sys.exit(0)
        except Exception as e:
            print(f"\n❌ Error: {e}")
            import traceback
            traceback.print_exc()

            continuar = input("\n¿Deseas continuar a pesar del error? (s/n): ").strip().lower()
            if continuar != 's':
                break
