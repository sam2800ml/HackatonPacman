# 🎯 Sistema de Retroalimentación para Detección de Anomalías - UPTC

## Descripción

Sistema interactivo que permite al usuario clasificar manualmente anomalías detectadas y retroalimentar el modelo de detección para mejorar su precisión con el tiempo.

## Características Principales

### 1. **Filtrado por Mes**
- Visualiza anomalías de un mes específico
- Estadísticas detalladas por sede
- Ordenamiento por severidad

### 2. **Clasificación Manual Interactiva**
- Interfaz de consola amigable
- Muestra detalles completos de cada anomalía
- El usuario decide si es una anomalía real o falso positivo
- Almacenamiento persistente de clasificaciones

### 3. **Aprendizaje Supervisado**
- Entrena un modelo RandomForest con las clasificaciones del usuario
- Requiere mínimo 30 clasificaciones para entrenar
- Muestra importancia de features

### 4. **Modelo Híbrido**
- Combina Isolation Forest (detección no supervisada) con clasificador supervisado
- Filtra falsos positivos automáticamente
- Mejora la precisión con cada clasificación del usuario

## Instalación

### Requisitos

```bash
pip install pandas numpy matplotlib seaborn scikit-learn
```

### Archivos Necesarios

1. `02_deteccion_anomalias_MEJORADO_V2.py` - Sistema base de detección
2. `03_clasificacion_retroalimentacion.py` - Sistema de retroalimentación (este archivo)
3. `consumos_uptc_hackday/consumos_uptc_imputados.csv` - Datos de consumo

## Uso

### Ejecución

```bash
python 03_clasificacion_retroalimentacion.py
```

### Flujo de Trabajo Recomendado

#### Primera Sesión (Clasificación Inicial)

1. **Ejecutar el script**
   ```bash
   python 03_clasificacion_retroalimentacion.py
   ```

2. **Seleccionar Opción 1: Filtrar y clasificar anomalías por mes**
   - Ingresa el año (ej: 2024)
   - Ingresa el mes (1-12)
   - El sistema mostrará cuántas anomalías hay en ese mes

3. **Clasificar anomalías**
   - Para cada anomalía, el sistema muestra:
     - Fecha y hora
     - Sede
     - Consumo actual vs esperado
     - Desviación porcentual
     - Contexto (fin de semana, vacaciones, etc.)
     - Temperatura y ocupación

   - Responde `s` (sí) o `n` (no) para indicar si es una anomalía real

4. **Recomendación**: Clasifica al menos 30-50 anomalías en la primera sesión

#### Sesiones Subsecuentes (Entrenamiento del Modelo)

5. **Opción 3: Entrenar modelo supervisado**
   - Requiere mínimo 30 clasificaciones
   - Entrena un RandomForest con tus clasificaciones
   - Muestra accuracy y features importantes

6. **Opción 4: Aplicar modelo híbrido**
   - Combina Isolation Forest con tu modelo entrenado
   - Filtra automáticamente falsos positivos
   - Genera reporte refinado de anomalías

7. **Opción 5: Generar visualizaciones**
   - Crea gráficos de:
     - Distribución de clasificaciones
     - Timeline de actividad
     - Scores por tipo de clasificación
     - Estadísticas generales

## Estructura del Menú

```
═══════════════════════════════════════════════════════════════════
🎯 MENÚ PRINCIPAL
═══════════════════════════════════════════════════════════════════
1. Filtrar y clasificar anomalías por mes
2. Ver estadísticas de clasificaciones
3. Entrenar modelo supervisado
4. Aplicar modelo híbrido (IF + Supervisado)
5. Generar visualizaciones
6. Salir
═══════════════════════════════════════════════════════════════════
```

## Archivos Generados

### `clasificaciones_usuario.json`
Almacena todas las clasificaciones del usuario. Formato:

```json
{
  "2024-01-15_Sede Central": {
    "timestamp": "2024-01-15 14:00:00",
    "sede": "Sede Central",
    "energia_kwh": 450.5,
    "consumo_esperado": 320.2,
    "anomalia_score": 0.752,
    "es_anomalia_real": true,
    "fecha_clasificacion": "2026-01-31 10:30:00",
    "contexto": "Lunes 14:00h | Ocup: 75%"
  }
}
```

### `anomalias_refinadas.csv`
Reporte de anomalías confirmadas por el modelo híbrido:

| Columna | Descripción |
|---------|-------------|
| timestamp | Fecha y hora |
| sede | Nombre de la sede |
| energia_total_kwh | Consumo registrado |
| consumo_esperado | Consumo baseline esperado |
| desviacion_baseline | % de desviación |
| anomalia_score | Score del Isolation Forest |
| prob_anomalia | Probabilidad del modelo supervisado |
| ocupacion_pct | Porcentaje de ocupación |
| temperatura_exterior_c | Temperatura exterior |
| contexto | Descripción contextual |

### `mejoras_modelo.png`
Visualización con 4 gráficos:
1. Distribución de clasificaciones (Anomalía Real vs Falso Positivo)
2. Timeline de actividad de clasificación
3. Distribución de scores por tipo de clasificación
4. Estadísticas generales del sistema

## Ejemplo de Uso

### Clasificación de una Anomalía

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

## Flujo de Aprendizaje

```
┌─────────────────────────────────────┐
│  1. Isolation Forest detecta        │
│     anomalías iniciales             │
└───────────────┬─────────────────────┘
                │
                ▼
┌─────────────────────────────────────┐
│  2. Usuario clasifica manualmente   │
│     (Anomalía Real / Falso Positivo)│
└───────────────┬─────────────────────┘
                │
                ▼
┌─────────────────────────────────────┐
│  3. Sistema guarda clasificaciones  │
│     en clasificaciones_usuario.json │
└───────────────┬─────────────────────┘
                │
                ▼
┌─────────────────────────────────────┐
│  4. Entrena RandomForest con        │
│     clasificaciones (≥30 muestras)  │
└───────────────┬─────────────────────┘
                │
                ▼
┌─────────────────────────────────────┐
│  5. Modelo Híbrido filtra           │
│     automáticamente falsos          │
│     positivos futuros               │
└─────────────────────────────────────┘
```

## Ventajas del Sistema

### 🎯 Precisión Mejorada
- El modelo aprende de tus decisiones específicas
- Reduce falsos positivos con el tiempo
- Se adapta al contexto específico de la UPTC

### 🔄 Aprendizaje Continuo
- Cada clasificación mejora el modelo
- No requiere reentrenar desde cero
- Las clasificaciones se acumulan históricamente

### 📊 Transparencia
- Muestra importancia de features
- Probabilidades interpretables
- Contexto completo de cada anomalía

### 💾 Persistencia
- Las clasificaciones se guardan automáticamente
- Puedes continuar en múltiples sesiones
- Historial completo de decisiones

## Tips de Uso

1. **Primera sesión**: Clasifica anomalías de diferentes meses para tener variedad
2. **Balance**: Intenta tener un balance entre anomalías reales y falsos positivos
3. **Contexto**: Presta atención al contexto (vacaciones, fines de semana, etc.)
4. **Consistencia**: Sé consistente en tus criterios de clasificación
5. **Cantidad**: Más clasificaciones = mejor modelo (objetivo: 50-100)

## Criterios Sugeridos para Clasificación

### ✅ Marcar como ANOMALÍA REAL si:
- Consumo muy alto sin justificación contextual
- Desviación > 40% en horario laboral normal
- Consumo nocturno excesivo en días laborales
- Consumo alto en vacaciones sin eventos especiales

### ❌ Marcar como FALSO POSITIVO si:
- El consumo es justificable por el contexto (parciales, finales, eventos)
- Desviación moderada (< 30%) en condiciones especiales
- Variación explicable por temperatura extrema
- Ocupación inusualmente alta que justifica el consumo

## Solución de Problemas

### Error: "Insuficientes clasificaciones"
- **Solución**: Clasifica más anomalías (mínimo 30)
- Usa la Opción 1 para clasificar más datos

### Error: "Modelo supervisado no entrenado"
- **Solución**: Ejecuta la Opción 3 primero antes de usar la Opción 4

### El archivo JSON no se encuentra
- **Solución**: Se creará automáticamente la primera vez que clasifiques una anomalía

### No aparecen anomalías en un mes específico
- **Solución**: Verifica que ejecutaste primero el detector base
- Intenta con otros meses que tengan más datos

## Arquitectura Técnica

### Componentes Principales

#### `SistemaRetroalimentacion`
Clase principal que gestiona:
- Carga/guardado de clasificaciones
- Interfaz de clasificación interactiva
- Entrenamiento del modelo supervisado
- Aplicación del modelo híbrido

#### Features para el Modelo Supervisado
- Features temporales cíclicas (hora, día, mes)
- Temperatura y ocupación
- Flags de contexto (laborable, vacaciones, etc.)
- Ratio consumo/ocupación
- Desviación del baseline
- Score del Isolation Forest
- Consumo absoluto

#### Modelo Híbrido
1. **Isolation Forest** (no supervisado): Detecta candidatos a anomalías
2. **RandomForest** (supervisado): Filtra falsos positivos usando clasificaciones del usuario
3. **Resultado**: Solo anomalías confirmadas por ambos modelos

## Próximos Pasos

- [ ] Agregar interfaz web para clasificación más intuitiva
- [ ] Implementar validación cruzada del modelo
- [ ] Agregar explicabilidad (SHAP values)
- [ ] Sistema de alertas automáticas para anomalías confirmadas
- [ ] Dashboard interactivo con Streamlit/Dash

## Soporte

Para preguntas o problemas, contacta al equipo de Gestión Energética UPTC.

---

**Versión**: 1.0
**Fecha**: Enero 2026
**Autor**: Sistema de Gestión Energética UPTC
