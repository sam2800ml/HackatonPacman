# 🎯 Sistema de Retroalimentación para Detección de Anomalías - Resumen Ejecutivo

## ¿Qué se implementó?

Se ha creado un **sistema inteligente de detección de anomalías con retroalimentación del usuario** que permite:

1. ✅ **Filtrar anomalías por mes específico**
2. ✅ **Clasificar manualmente si cada anomalía es real o falsa**
3. ✅ **Aprender automáticamente de las clasificaciones del usuario**
4. ✅ **Mejorar la precisión con el tiempo mediante un modelo híbrido**

---

## Archivos Creados

### Scripts Principales

| Archivo | Descripción |
|---------|-------------|
| [`03_clasificacion_retroalimentacion.py`](03_clasificacion_retroalimentacion.py) | Sistema completo de retroalimentación y aprendizaje |
| [`inicio_rapido.py`](inicio_rapido.py) | Script simplificado para empezar a usar inmediatamente |
| [`ejemplo_uso_retroalimentacion.py`](ejemplo_uso_retroalimentacion.py) | 5 ejemplos de uso programático del sistema |

### Documentación

| Archivo | Descripción |
|---------|-------------|
| [`README_RETROALIMENTACION.md`](README_RETROALIMENTACION.md) | Documentación completa del sistema |
| `RESUMEN_SISTEMA_RETROALIMENTACION.md` | Este archivo - resumen ejecutivo |

---

## Inicio Rápido - 3 Pasos

### 1️⃣ Ejecutar el sistema

```bash
python inicio_rapido.py
```

### 2️⃣ Seleccionar opción 1: "Clasificar anomalías de un mes específico"

- Ingresa año y mes (ej: 2024, 6)
- El sistema te mostrará las anomalías detectadas
- Decide cuántas clasificar (recomendado: 10-20 por sesión)

### 3️⃣ Clasificar cada anomalía

Para cada anomalía mostrada, responde:
- **`s`** = Es una anomalía REAL
- **`n`** = Es un FALSO POSITIVO
- **`salir`** = Terminar la sesión

---

## Funcionamiento del Sistema

### Fase 1: Detección Base (Isolation Forest)

```
Datos de consumo → Isolation Forest → Anomalías candidatas
```

El sistema base detecta aproximadamente 3% de los registros como posibles anomalías usando aprendizaje no supervisado.

### Fase 2: Clasificación Manual del Usuario

```
Anomalías candidatas → Usuario clasifica → Almacenamiento JSON
```

El usuario revisa las anomalías y las etiqueta como **reales** o **falsas positivas**. Todas las clasificaciones se guardan en `clasificaciones_usuario.json`.

### Fase 3: Entrenamiento del Modelo Supervisado

```
Clasificaciones del usuario → Random Forest → Modelo entrenado
```

Cuando se tienen ≥30 clasificaciones, se entrena un Random Forest que aprende los patrones de las decisiones del usuario.

### Fase 4: Modelo Híbrido (Mejora Continua)

```
Isolation Forest + Random Forest → Anomalías Refinadas
```

El sistema combina ambos modelos:
- **Isolation Forest** detecta candidatos
- **Random Forest** filtra falsos positivos usando el conocimiento aprendido del usuario

**Resultado**: Mayor precisión con cada clasificación adicional.

---

## Ejemplo de Uso Visual

### Interfaz de Clasificación

```
═══════════════════════════════════════════════════════════════════
📍 ANOMALÍA #1
═══════════════════════════════════════════════════════════════════
🕐 Fecha/Hora:    2024-06-15 14:00:00
🏢 Sede:          Sede Central
⚡ Consumo:       582.45 kWh
📊 Esperado:      385.20 kWh
📈 Desviación:    +51.2%
🎯 Score:         0.823
👥 Ocupación:     82.0%
🌡️  Temperatura:   28.5°C
📅 Contexto:      Sábado 14:00h | Ocup: 82%
🚩 Banderas:      Fin de semana

¿Es una anomalía REAL? (s/n/salir): s
   ✅ Marcada como ANOMALÍA REAL
```

---

## Ventajas del Sistema

### 🎯 Alta Precisión
- Reduce falsos positivos automáticamente
- Aprende de las decisiones específicas del usuario
- Se adapta al contexto de la UPTC

### 🔄 Mejora Continua
- Cada clasificación mejora el modelo
- No requiere reentrenamiento desde cero
- Acumulación histórica de conocimiento

### 📊 Transparencia
- Muestra todos los detalles de cada anomalía
- Explica las decisiones del modelo
- Visualizaciones claras y comprensibles

### 💾 Persistencia
- Las clasificaciones se guardan automáticamente
- Puedes continuar en múltiples sesiones
- Historial completo consultable

---

## Flujo de Trabajo Recomendado

### Semana 1: Clasificación Inicial
- [ ] Ejecutar `inicio_rapido.py`
- [ ] Clasificar 30-50 anomalías de diferentes meses
- [ ] Intentar balancear anomalías reales y falsos positivos

### Semana 2: Entrenamiento
- [ ] Entrenar el modelo supervisado (opción 3 del menú)
- [ ] Revisar las features más importantes
- [ ] Aplicar modelo híbrido para refinar detecciones

### Semana 3+: Refinamiento
- [ ] Clasificar 10-20 anomalías adicionales por semana
- [ ] Reentrenar el modelo periódicamente
- [ ] Generar reportes refinados para análisis

---

## Archivos Generados por el Sistema

### Durante el Uso

| Archivo | Descripción |
|---------|-------------|
| `clasificaciones_usuario.json` | Todas las clasificaciones del usuario (se actualiza automáticamente) |
| `anomalias_refinadas.csv` | Reporte de anomalías confirmadas por el modelo híbrido |
| `mejoras_modelo.png` | Visualización de estadísticas de clasificación |
| `anomalias_contextuales.png` | Visualización de todas las anomalías detectadas |

---

## Métricas de Éxito

### Indicadores de que el sistema está funcionando bien:

1. **Tasa de Falsos Positivos < 30%**
   - Si más del 30% de las anomalías detectadas son falsas, el modelo necesita más clasificaciones

2. **Reducción de Anomalías Después del Modelo Híbrido**
   - El número de anomalías debe reducirse en 20-40% después de aplicar el modelo supervisado

3. **Accuracy del Modelo Supervisado > 70%**
   - El modelo entrenado debe tener al menos 70% de accuracy en los datos de entrenamiento

4. **Consistencia en las Clasificaciones**
   - Anomalías con características similares deben recibir clasificaciones similares

---

## Preguntas Frecuentes

### ¿Cuántas anomalías debo clasificar?

**Mínimo**: 30 clasificaciones para entrenar el modelo básico
**Recomendado**: 50-100 clasificaciones para un modelo robusto
**Óptimo**: 100+ clasificaciones con variedad de contextos

### ¿Qué criterios usar para clasificar?

**Marcar como ANOMALÍA REAL** si:
- Desviación > 40% sin justificación contextual
- Consumo nocturno excesivo en días laborales
- Consumo alto en vacaciones sin eventos especiales

**Marcar como FALSO POSITIVO** si:
- El contexto justifica el consumo (parciales, finales, eventos)
- Desviación < 30% en condiciones especiales
- Temperatura extrema que explica el consumo

### ¿Con qué frecuencia debo reentrenar el modelo?

- **Inicialmente**: Después de cada 20-30 nuevas clasificaciones
- **Posteriormente**: Semanalmente si continúas clasificando
- **Mantenimiento**: Mensualmente para mantener el modelo actualizado

### ¿Puedo modificar o eliminar clasificaciones anteriores?

Sí, puedes editar el archivo `clasificaciones_usuario.json` manualmente. Es un archivo JSON legible y editable.

---

## Próximos Pasos Sugeridos

### Corto Plazo (1-2 semanas)
- [ ] Clasificar las primeras 30 anomalías
- [ ] Entrenar el modelo supervisado inicial
- [ ] Generar el primer reporte refinado

### Medio Plazo (1-2 meses)
- [ ] Acumular 100+ clasificaciones
- [ ] Analizar patrones en las clasificaciones
- [ ] Ajustar umbrales del sistema si es necesario

### Largo Plazo (3+ meses)
- [ ] Implementar alertas automáticas para anomalías confirmadas
- [ ] Crear dashboard interactivo con Streamlit
- [ ] Integrar con sistemas de gestión energética existentes

---

## Soporte Técnico

### Archivos de Ayuda

- **Documentación completa**: [`README_RETROALIMENTACION.md`](README_RETROALIMENTACION.md)
- **Ejemplos de código**: [`ejemplo_uso_retroalimentacion.py`](ejemplo_uso_retroalimentacion.py)
- **Inicio rápido**: [`inicio_rapido.py`](inicio_rapido.py)

### Comandos Útiles

```bash
# Iniciar el sistema interactivo
python inicio_rapido.py

# Sistema completo con menú
python 03_clasificacion_retroalimentacion.py

# Ver ejemplos de uso programático
python ejemplo_uso_retroalimentacion.py
```

---

## Resumen Técnico

### Tecnologías Utilizadas
- **Python 3.x**
- **Scikit-learn** (Isolation Forest, Random Forest)
- **Pandas & NumPy** (Procesamiento de datos)
- **Matplotlib & Seaborn** (Visualizaciones)

### Arquitectura del Sistema

```
┌─────────────────────────────────────────────────────────────┐
│                    DATOS DE CONSUMO UPTC                    │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│          PREPROCESAMIENTO Y FEATURES CONTEXTUALES           │
│  (temporal, ocupación, temperatura, contexto académico)     │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│              ISOLATION FOREST (No Supervisado)              │
│           Detecta candidatos a anomalías (3%)               │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│             CLASIFICACIÓN MANUAL DEL USUARIO                │
│         (Anomalía Real / Falso Positivo)                    │
│              Guardado en JSON persistente                   │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│           RANDOM FOREST (Supervisado) ≥30 muestras          │
│      Aprende patrones de clasificaciones del usuario        │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│                    MODELO HÍBRIDO                           │
│         IF detecta → RF filtra → Anomalías refinadas        │
└────────────────────────┬────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────┐
│           REPORTES, VISUALIZACIONES Y ALERTAS               │
└─────────────────────────────────────────────────────────────┘
```

### Features del Modelo (17 variables)

1. **Temporales cíclicas**: hora_sin, hora_cos, dia_sin, dia_cos, mes_sin, mes_cos
2. **Ambientales**: temperatura_exterior_c, ocupacion_pct
3. **Contextuales**: es_laborable, es_horario_laboral, es_noche, es_vacaciones, es_parciales, es_finales
4. **Derivadas**: consumo_por_ocupacion, desviacion_baseline
5. **Score IF**: anomalia_score_if
6. **Consumo**: energia_total_kwh

---

## Conclusión

Este sistema implementa un **ciclo de mejora continua** donde:

1. El sistema detecta anomalías automáticamente
2. El usuario valida y corrige las detecciones
3. El modelo aprende de las correcciones
4. Futuras detecciones son más precisas
5. El ciclo se repite, mejorando constantemente

**Resultado**: Un sistema de detección de anomalías que se adapta específicamente a los patrones y necesidades de la UPTC.

---

**Versión**: 1.0
**Fecha**: Enero 2026
**Desarrollado para**: UPTC - Hackday Enero 2026
**Contacto**: Sistema de Gestión Energética UPTC
