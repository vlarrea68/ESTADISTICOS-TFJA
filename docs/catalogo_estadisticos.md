# Catálogo propuesto de estadísticos

Estadísticos candidatos sobre `csiexp.matvw_expedientes_todos`, con definición operativa, columnas, cortes y advertencias. **Es una propuesta para validar con el área usuaria** (decisión D‑02): la priorización final depende de las necesidades del Tribunal y de los resultados del perfilado (F1).

## Viabilidad medida con la vista actual de QA (2026‑11‑28)

Resultado de [06 · Informe de perfilado QA](analisis/06_informe_perfilado_qa.md) §4. Semáforo: 🟢 viable · 🟡 viable con tratamiento · 🔴 no viable hasta reconstruir la vista (R‑18) o por falta de dato en origen.

| Familia | Semáforo | Motivo principal |
|---|:-:|---|
| A Ingreso y carga | 🟢 | `fec_ingreso` íntegra; usar año de `fec_ingreso` (no `ejercicio`, R‑19); sala/región con tabla maestra (R‑21) |
| B Inventario y rezago | 🔴 | `estado_tramite` inválido (R‑20) |
| C Conclusión y productividad | 🔴 | estado y fecha de baja casi ausentes (2 % con fecha) |
| D Duración | 🔴 | sesgo de selección (solo 2 % con fecha de sentencia) |
| E Sentido de resoluciones | 🔴 | solo Región 5 + SJL no comparable (R‑02/R‑18) |
| F Medios de impugnación | 🔴 | 0 en todas las filas; en origen 0.01 % (R‑22). F2 suspensión: 🟡 subestimada en SICJ |
| G Cuantía | 🟡 | 36 % nula, 3.8 % ceros, outliers hasta 1.4 billones (R‑13) |
| H2 Ley/materia | 🟡 | relleno de espacios, códigos numéricos sin catálogo (R‑21) |
| H1/H3/I Autoridades, litigantes, ponencias | 🔴 | autoridad vacía 86 %, magistrado con relleno y 17 % vacío; privacidad (R‑12) |
| J Calidad | 🟢 | prioritaria, ya cuenta con datos reales |

Convenciones: `estado_base` = prefijo de `estado_tramite` antes de ` (`; `f_resol` = `NULLIF(fecha_sentencia,'')::date`; `f_corte` = fecha de corte del snapshot. Prioridad: **P1** primera entrega · **P2** segunda · **P3** exploratorio. *Comparable SICJ/SJL*: ✅ sí · ⚠️ con reservas · ❌ solo SICJ. Riesgos (R‑xx) en [04](analisis/04_calidad_y_riesgos.md).

## Familia A — Ingreso y carga de trabajo

| ID | Indicador | Definición / fórmula | Cortes | Comp. | Prior. | Depende de |
|---|---|---|---|:-:|:-:|---|
| A1 | Expedientes ingresados | `count(entidades)` por periodo de `fec_ingreso` | año, mes, trimestre, región, sala, origen, vía, ley, materia | ✅ | P1 | R‑01, R‑07 |
| A2 | Variación interanual y tendencia | `(A1_t − A1_t‑1) / A1_t‑1`; media móvil 12 m; descomposición estacional | sala, materia | ✅ | P1 | R‑01 |
| A3 | Participación de Juicio en Línea | `ingresos SJL / ingresos totales` por periodo | año, mes | ⚠️ (SJL parcial desde 5‑nov) | P1 | R‑04, R‑14 |
| A4 | Estacionalidad | índice estacional mensual | sala/materia | ✅ | P3 | — |

## Familia B — Inventario y rezago

| ID | Indicador | Definición / fórmula | Cortes | Comp. | Prior. | Depende de |
|---|---|---|---|:-:|:-:|---|
| B1 | Expedientes en trámite a `f_corte` | `estado_base = 'En trámite'` | sala, región, materia, vía | ⚠️ (R‑08 SJL) | P1 | R‑08 |
| B2 | Antigüedad del inventario (*aging*) | buckets de `f_corte − fec_ingreso`: ≤6 m, 6‑12, 1‑2 a, 2‑3 a, >3 a | sala, materia | ⚠️ | P1 | R‑07, R‑08 |
| B3 | Índice de rezago | `en trámite / concluidos del último año` (años de inventario) | sala | ⚠️ | P2 | R‑08 |
| B4 | Inactividad procesal | en trámite con `f_corte − fecha_ultimo_tramite > N` días | sala | ❌ SICJ | P2 | R‑05, R‑07 |

## Familia C — Conclusión y productividad

| ID | Indicador | Definición / fórmula | Cortes | Comp. | Prior. | Depende de |
|---|---|---|---|:-:|:-:|---|
| C1 | Expedientes concluidos | `estado_base='Concluido'` y `f_resol` en el periodo | mes, año, sala, tipo de baja (`sentencia`) | ⚠️ | P1 | R‑07, R‑08 |
| C2 | Tasa de resolución (*clearance rate*) | `concluidos_t / ingresados_t` | sala, año | ⚠️ | P1 | R‑08 |
| C3 | Tasa de conclusión por cohorte | de los ingresados en el año *a*, % concluidos a 12/24/36 m | sala, materia, vía | ⚠️ | P2 | R‑07 |
| C4 | Distribución del tipo de baja | `sentencia` agrupada (fondo, desechamiento, sobreseimiento, …) | sala, materia | ❌ (tipo de baja, no sentido) | P2 | R‑08 |

## Familia D — Duración

| ID | Indicador | Definición / fórmula | Cortes | Comp. | Prior. | Depende de |
|---|---|---|---|:-:|:-:|---|
| D1 | Duración a la conclusión | `f_resol − fec_ingreso` en días: mediana, p75, p90 (solo concluidos con fechas válidas) | sala, materia, vía, año de ingreso | ⚠️ | P1 | R‑07 |
| D2 | Curva de supervivencia (Kaplan‑Meier) | tiempo hasta conclusión con **censura** de en‑trámite a `f_corte` (evita el sesgo de ver solo concluidos) | sala, materia, vía | ⚠️ | P2 | R‑07, R‑08 |
| D3 | Duración por etapa | no disponible en la vista (solo ingreso, último trámite y baja) | — | — | — | requeriría `genm_exp_tramites` (fuera de alcance) |

## Familia E — Sentido de las resoluciones

| ID | Indicador | Definición / fórmula | Cortes | Comp. | Prior. | Depende de |
|---|---|---|---|:-:|:-:|---|
| E1 | Distribución del sentido de sentencia | `% por sentido_sentencia` entre concluidos **con** `num_sentencia` | sala, materia, ley, autoridad superior, año | ❌ | P1 (**condicionado a cobertura**) | **R‑02**, R‑08 |
| E2 | Tasa de nulidad / validez | `nulidades / sentencias de fondo` (agrupación de sentidos definida con el área jurídica) | autoridad, ley, materia | ❌ | P1 | R‑02 |
| E3 | Tasa de condena | `tuvo_condena=1 / sentencias con registro` | sala, materia | ❌ | P2 | R‑02 |
| E4 | Cobertura de sentencias | `con num_sentencia / concluidos` (indicador de calidad que acompaña a E1‑E3) | sala | ❌ | P1 | R‑02 |

## Familia F — Medios de impugnación y medidas

| ID | Indicador | Definición / fórmula | Cortes | Comp. | Prior. | Depende de |
|---|---|---|---|:-:|:-:|---|
| F1 | Tasa de amparo, revisión y queja | `exp. con amparos>0 / concluidos` y totales por 100 expedientes | sala, materia, sentido | ❌ | P2 | R‑05 |
| F2 | Tasa de suspensión | `tuvo_suspension=1 / expedientes` | materia, ley, autoridad | ⚠️ | P2 | R‑08 |
| F3 | Tasa de acumulación | `es_acumulado=1 / expedientes` | sala | ❌ | P3 | R‑02 |

## Familia G — Cuantía

| ID | Indicador | Definición / fórmula | Cortes | Comp. | Prior. | Depende de |
|---|---|---|---|:-:|:-:|---|
| G1 | Monto total y mediana demandada | sobre `cuantia > 0`, con winsorización documentada | año, ley, materia, autoridad | ⚠️ | P2 | R‑13 |
| G2 | Proporción con cuantía | `cuantia > 0 / total` | materia, vía | ⚠️ | P2 | R‑13 |
| G3 | Concentración | participación del top 1 % / 10 % de los montos; Gini | año | ⚠️ | P3 | R‑13 |

## Familia H — Partes y autoridades

| ID | Indicador | Definición / fórmula | Cortes | Comp. | Prior. | Depende de |
|---|---|---|---|:-:|:-:|---|
| H1 | Ranking de autoridades demandadas | expedientes por `autoridad_superior` normalizada | año, materia | ❌ | P2 | R‑06 |
| H2 | Distribución por ley y materia | `% por ley` y `% por materia` (top‑N + "otras") | año, sala | ⚠️ | P1 | R‑06 |
| H3 | Litigantes recurrentes (**solo agregado**) | número de expedientes por actor normalizado; solo distribución (p. ej. % de expedientes en actores con ≥10 asuntos), **sin nombres** de personas físicas | año | ⚠️ | P3 | **R‑12** |

## Familia I — Ponencias y actividad procesal

| ID | Indicador | Definición / fórmula | Cortes | Comp. | Prior. | Depende de |
|---|---|---|---|:-:|:-:|---|
| I1 | Carga por ponencia | expedientes en trámite y concluidos por `magistrado` | sala | ❌ | P3 (sensibilidad institucional, requiere aprobación) | R‑06, R‑12 |
| I2 | Actividad procesal | distribución de `total_acuerdos` (movimientos) | sala, vía | ❌ | P3 | R‑01, R‑05 |

## Familia J — Calidad y representatividad (siempre visible)

| ID | Indicador | Definición | Prior. |
|---|---|---|:-:|
| J1 | Completitud por columna y origen | % de nulos/vacíos | P1 |
| J2 | Validez de fechas | % con formato/rango inválido, fechas futuras, orden lógico (sentencia < ingreso) | P1 |
| J3 | Unicidad | duplicados por clave de entidad; colisiones de `num_expediente` | P1 |
| J4 | Cobertura por sala y frescura | último ingreso por sala; salas sin datos recientes | P1 |
| J5 | Reconciliación con la fuente | conteo del snapshot vs `count(*)` de la vista vs cifras documentadas | P1 |
| J6 | Cobertura de columnas enriquecidas | ver E4 y G3 del perfilado | P1 |

## Reglas transversales

1. Todo indicador declara **universo, periodo, fecha de corte, origen incluido y cobertura**.
2. Indicadores no comparables se publican **por origen**; el total consolidado solo si es comparable.
3. Se suprimen celdas con menos de k casos (propuesta k = 5, D‑06).
4. Los cambios de definición se versionan; los resultados guardan la versión de definiciones usada.
5. Estadística inferencial (intervalos, pruebas) solo donde el universo sea muestra; con universos censales se reportan valores exactos y no p‑values.
