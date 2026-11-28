# 04 · Registro de calidad de datos y riesgos

Cada riesgo indica evidencia (**[DOC]** documento, **[COD]** código revisado, **[INF]** inferencia), impacto en los estadísticos, **cómo verificarlo** (id de consulta del script `scripts/analisis/10_perfilado_vista.py`, ver [README](../../README.md)) y mitigación. **Actualización 2026‑11‑28 (v2):** medido contra QA (ver [06](06_informe_perfilado_qa.md)); la columna *Estado* refleja el resultado medido. Las secciones de cada riesgo conservan la evidencia documental original y añaden **Medición QA**.

Severidad: 🔴 crítico (invalida cifras) · 🟠 alto (sesga o rompe indicadores) · 🟡 medio · ⚪ bajo.

| ID | Sev. | Riesgo | Estado |
|---|:-:|---|---|
| R‑01 | 🟡 (antes 🔴) | Sin clave única; JOIN solo por `num_expediente`; posibles duplicados y métricas cruzadas | **Medido: acotado** (2 filas sobrantes; 11,948 grupos de homónimos entre salas) |
| R‑02 | 🔴 | Cobertura parcial de columnas enriquecidas (sentencias/acuerdos/acumulados) | **Confirmado: solo Región 5** (causa: R‑18) |
| R‑03 | 🟠 | La vista v2 puede ser sobrescrita por v1 o quedar sin poblar | Confirmado en código; **QA tiene 37 col, sin `numero_oficio`** |
| R‑04 | 🟠 | Sin fecha de refresco/corte; frescura desigual; swap de tablas | **Confirmado y medido** (vista ligada a respaldos, R‑18) |
| R‑05 | 🟠 | Rama SJL con campos constantes/vacíos/por defecto | Confirmado en código |
| R‑06 | 🟠 | Taxonomías incompatibles entre SICJ y SJL | Confirmado en código |
| R‑07 | 🟡 | Fechas como texto, sin validación; riesgo 1970 en SJL | Confirmado en código |
| R‑08 | 🟡 | Semántica ambigua (sentencia, suspensión, estado, cuantía 0) | Confirmado / por validar con área jurídica |
| R‑09 | 🟡 | Cobertura y catálogo de salas sin conciliar (52/54/55/56) | **Medido:** 53 regiones, 134 salas por clave / 151 por nombre; 17 regiones y 78 salas sin nombre |
| R‑10 | 🟡 | ETL incremental SQL Server roto/obsoleto ⇒ cambios antiguos no se reflejan | Confirmado en código |
| R‑11 | 🟡 | `numero_oficio` heurístico y sin fuente | Confirmado en código |
| R‑12 | 🟠 | Datos personales (actor, rep. legal, síntesis) | Gobierno |
| R‑13 | 🟡 | Cuantía: 0/NULL sin significado; parseo SJL frágil | Confirmado en código |
| R‑14 | 🟡 | SJL: selección no determinista (`DISTINCT ON`), posible solape con `BDSICJ-SJL` | Por verificar |
| R‑15 | 🟠 | Credenciales por defecto en código/documentos; rol superusuario | Confirmado |
| R‑16 | ⚪ | Inconsistencias en cifras y versiones de la documentación | Confirmado |
| R‑17 | ✅ | No había instancia con la vista en la BD local (`:5432`) | **Resuelto 2026‑11‑28:** túnel a QA `:5436` |
| R‑18 | 🔴 | La vista de QA está enlazada a tablas `*_backup_anterior` de generaciones incompatibles | **Medido y verificado** |
| R‑19 | 🟠 | `ejercicio` inválido en 177,905 filas | **Medido** |
| R‑20 | 🔴 | `estado_tramite` no confiable (97.6 % "En trámite"; SJL 100 % "Concluido") | **Medido** |
| R‑21 | 🟠 | Catálogos incompletos/ruidosos: nombres de región/sala, códigos numéricos, relleno de espacios, autoridad vacía | **Medido** |
| R‑22 | 🟡 | Medios de impugnación prácticamente inexistentes en origen; condena con valores 0‑3 | **Medido** |

---

## R‑01 🔴 Sin clave única; JOIN solo por `num_expediente`

- **Evidencia.** [COD] `recrear_vista_materializada_enriquecida.sql`: los LEFT JOIN a `genm_exp_vivos` (l. 86), agregados de trámites (l. 97), sentencias (l. 110), acuerdos (l. 123) y acumulados (l. 134) usan solo `num_expediente`; los catálogos de salas/magistrados sí usan región+sala. [DOC] `auditoria_indices_vista_materializada.md`: 49,421 colisiones de `num_expediente` y recomendación de índice único `(origen_sistema, cve_region, cve_sala, num_expediente, ejercicio)` (no creado, [COD] `CONTINUIDAD`/SQL sin `UNIQUE`). El mismo número 49,421 se usa en `analisis_causa_raiz_incidente_sjl_upsert.md` para otro concepto (expedientes SJL con varias actuaciones): **una de las dos lecturas es errónea**.
- **Indicios numéricos.** Vista 3,153,195 (6‑nov) vs `genm_expedientes` 3,081,284 + ~58.1 K SJL ⇒ ~13.7 K filas de más; 3,174,197 (20‑nov) = 3,116,050 + 58,147 exacto; DEV 25‑nov 3,189,587 vs QA 3,175,417 (**+14,170 sin explicar**) con tablas base "idénticas"; QA: 3,117,270 SICJ vs 3,117,612 en `genm_expedientes` (**‑342** pese a LEFT JOIN). `genm_exp_vivos` tiene más filas que `genm_expedientes` (3,172,498 vs 3,117,612) ⇒ no es 1:1.
- **Impacto.** Expedientes contados 2+ veces; `total_acuerdos`, `tuvo_suspension`, `amparos`, `estado_tramite`, `sentido_sentencia` y acumulados pueden pertenecer a otro expediente homónimo de otra sala.
- **Verificar.** B1, B2, B3, B4, B5 (unicidad con y sin `ejercicio`, duplicados exactos), A1 (filas), D3.
- **Medición QA.** 3,175,417 filas; 3,175,415 claves distintas (**2 sobrantes**, K6: mismo expediente con dos grafías de actor y estado "En trámite" vs "En trámite (Validado)"); 0 filas duplicadas exactas; 11,953 `num_expediente` repetidos en 48,567 filas, **11,948 grupos entre salas distintas** (homónimos reales) y 5 dentro de la misma sala. No hubo multiplicación de filas por JOIN en el contenido actual; el riesgo de cruce entre homónimos sigue vigente para una reconstrucción (los JOIN siguen siendo por `num_expediente`). DEV vs QA no pudo compararse (DEV vacío).
- **Mitigación.** Clave de entidad explícita en la capa limpia; banderas `es_duplicado` y `clave_ambigua`; reportar cada indicador **con y sin** filas ambiguas durante la validación; recomendar al dueño de la vista (fuera de alcance de escritura) unir por `idgenmexp`/sala y crear índice único.

## R‑02 🔴 Cobertura parcial de columnas enriquecidas

- **Evidencia.** [DOC] `BITACORA.md` Hito 44 y `etl/logs/reporte_multitablas_20261119_14*.json`: el 19‑nov se cargaron solo la **Sala 5 (CO03501)** `gend_exp_vivos` 136,020, `cprm_sentencias` 174,045, `cprm_acuerdos` 992,188, `genm_exp_acumulado` 221; esas cifras reaparecen como "consolidado" en `homologacion_*` y `replicacion_*`. [DOC] `informe_ejecucion_carga_masiva_blue_green_swap_dev.md` (24/25‑nov): `cprm_sentencias` 4,153,896 y `cprm_acuerdos` 27,985,169, 52/52 salas, y vista de 3,189,587 filas en DEV. **No hay evidencia de que la vista actual se haya reconstruido después de la carga completa en todos los ambientes.**
- **Impacto.** Si la vista es la del 19/20‑nov, `sentido_sentencia`, `tuvo_condena`, `tipo_ultimo_acuerdo`, `es_acumulado` solo describen Coahuila (+ datos propios de SJL). Cualquier tasa nacional de nulidad/validez/condena estaría sesgada.
- **Verificar.** G3 (cobertura por sala), E3, E5, E7, F5.
- **Medición QA.** Confirmado: de 117,774 filas SICJ con `sentido_sentencia`, **112,556 son de la Región 5**; `tuvo_condena=1` (63,579) y los 191 acumulados solo en la Región 5; Regiones 6/12/17 muestran 1,445/1,045/45 filas frente a 162,777/127,169/643,203 expedientes con sentencia en las tablas vigentes. Causa raíz: **R‑18**.
- **Mitigación.** Cada indicador dependiente publica su **cobertura** (% de expedientes concluidos con `num_sentencia`) y se bloquea si está bajo el umbral acordado (D‑05).

## R‑03 🟠 La vista v2 puede revertirse a v1 o quedar sin poblar

- **Evidencia.** [COD] `extractor_mongo_nocturno.py:142‑258` hace `DROP MATERIALIZED VIEW … CASCADE` y recrea la **v1 de 28 columnas `WITH NO DATA`**, confirma el DDL y solo después extrae; `:506‑509` refresca; `:512‑514` solo hace rollback si falla. Es la etapa 2 de `orquestador_nocturno.py`. Igual `actualizar_vista_materializada.py`. Se pierden 10 columnas, varios índices y los `GRANT` a `usrcsireportes`.
- **Impacto.** Tras una corrida nocturna normal las columnas enriquecidas desaparecen (o la vista queda sin datos).
- **Verificar.** A3 (columnas), A2 (`ispopulated`), A4 (índices).
- **Medición QA.** La vista está poblada y tiene **37 columnas** y 12 índices (falta `numero_oficio` y 2 índices del SQL vigente), es decir, no corresponde al SQL v2 actual del repositorio.
- **Mitigación.** El pipeline de este proyecto **valida el esquema esperado** antes de tomar el snapshot y aborta con mensaje claro si faltan columnas; tolerar v1 con degradación explícita (indicadores no disponibles).

## R‑04 🟠 Sin marca de refresco; frescura desigual; swap de tablas

- **Evidencia.** [COD] No existe columna/tabla con la fecha del último `REFRESH`. `REFRESH` plano (sin índice único `CONCURRENTLY` falla) bloquea lecturas (37 min medidos el 5‑nov con v1, [DOC] RCA). `fec_sincronizacion` de SJL se sobrescribe en cada corrida ([COD] `extractor_mongo:471`). **[INF]** Tras `RENAME` de tablas por swap, la vista sigue ligada por OID a la tabla renombrada (`carga_masiva_genm_expedientes.py:365‑400`).
- **Impacto.** No se puede afirmar a qué fecha corresponden las cifras; riesgo de leer datos viejos tras un swap; lecturas bloqueadas durante refresco.
- **Verificar.** H1 (máximos de actividad), A2; comparar conteos con la fuente cuando exista.
- **Medición QA.** Último `autoanalyze` de la vista: 2026‑11‑25 11:45. Máximo ingreso SICJ 2026‑11‑24 y SJL 2026‑11‑05; máxima fecha de sentencia SICJ 2026‑10‑30. La vista lee de tablas de respaldo (**R‑18**): el *swap* sí dejó la vista ligada a tablas renombradas, tal como se había inferido.
- **Mitigación.** Definir **fecha de corte** por snapshot (momento de extracción + `max(fec_ingreso)` + conteos) y publicarla en cada reporte; extraer en horario fuera de la ventana nocturna (22:00‑05:00 [DOC]); timeouts y reintentos.

## R‑05 🟠 Rama SJL con campos constantes, vacíos o por defecto

- **Evidencia.** [COD] `cve_region=99`, `cve_sala=1` fijos (`extractor_mongo:368`); `rep_legal` vacío; `cant_amp/rev/que` = 0 (`:359‑361`); `total_acuerdos` default 1; `tuvo_condena`=0, `es_acumulado`=0, síntesis vacías (SQL l. 170‑187); `sentido_sentencia = sentencia`; `fecha_ultimo_tramite` cae a `fec_ingreso`.
- **Impacto.** Promedios/tasas que mezclen ramas se sesgan hacia cero; SJL parece "sin amparos ni condenas".
- **Mitigación.** En la capa limpia, estos campos de SJL son **NULL (no disponible)**; los indicadores se calculan **por origen** y el total solo cuando la métrica es comparable.

## R‑06 🟠 Taxonomías incompatibles entre ramas

- **Evidencia.** [COD]/[DOC] `via_tramitacion` ("Vía Ordinaria" vs "Ordinaria"), `magistrado` (nombre vs "Ponencia 01 - …"), `nombre_sala`, `autoridad_superior` (cabeza de sector vs parte demandada), `ley`/`materia` (descripción de catálogo/códigos vs texto libre; `materia - submateria`), `boletin`, `estado_tramite`.
- **Mitigación.** Diccionarios de homologación versionados en `referencias/` (a crear en F2) con revisión del área jurídica; rutas "sin mapear" visibles en el tablero de calidad.

## R‑07 🟡 Fechas como texto y sin validación

- **Evidencia.** [COD] `fecha_sentencia` y `fecha_ultimo_tramite` = `to_char(...)` o `''`; `''::date` falla. `fromtimestamp` sobre enteros tipo `20201016` ⇒ 1970 (`extractor_mongo:292‑296`), con efecto en `ejercicio` de SJL. Sin validación de rangos en SICJ (fechas heredadas de FoxPro/Access, p. ej. Sala 5 [DOC]).
- **Verificar.** C1, C3, C4, C5, C6.
- **Medición QA.** Formato ISO en el 100 % de las fechas de texto no vacías; sin fechas futuras; 2 sentencias y 1 trámite anteriores al ingreso; `fec_ingreso` mínima 1900 (2 filas), 54 < 1990; **no se observaron fechas 1970 en SJL** (SJL desde 2020). `fecha_sentencia` solo en el 2.0 % de las filas y `fecha_ultimo_tramite` en 2.5 %. El problema grave de fecha es `ejercicio` (**R‑19**).
- **Mitigación.** Conversión segura con `NULLIF`, rango válido y tabla de rechazos con conteo por motivo.

## R‑08 🟡 Semántica ambigua de campos

- `sentencia` = tipo de baja, no sentido del fallo; `fecha_sentencia` = fecha de baja (`fec_MB`).
- `tuvo_suspension`: códigos 44/144 fijos, sin validar contra `admm_tramites` ni cita normativa; no distingue solicitada/otorgada aunque la UI diga "otorgada".
- `estado_tramite`: depende de que `cve_MB` sea nulo cuando el expediente está vivo (no verificado); en SJL `FINALIZADO` se etiqueta "En trámite".
- `cuantia` 0/NULL: ¿indeterminada, no capturada o cero real? (no documentado; SICJ no conserva `est_cuantia`).
- `est_suma`/`est_validado`/`terminacion`: significado solo inferido; `terminacion` y `observaciones` casi vacías en `genm_expedientes` [DOC Hito 10].
- **Verificar.** E1‑E7, F1.
- **Medición QA.** Ver **R‑20** (estado), **R‑22** (condena) y [06 §3.1](06_informe_perfilado_qa.md).
- **Mitigación.** Glosario operativo firmado por el área jurídica (D‑03) antes de publicar; las definiciones viajan con cada indicador.

## R‑09 🟡 Cobertura y catálogo de salas

- **Evidencia.** [DOC] 52 BDs físicas, 54 salas en `cat_regiones_csi` (53 activas), 56 en `clac_salas`, 36 regiones; id 46 ausente en el listado de BDs; varias salas comparten BD (p. ej. `BDSICJ`, 772,144 expedientes) y `AX01001` tiene dos filas de catálogo hacia la misma BD; "52 salas" en títulos son 52 BDs. En BDs compartidas la sala no se infiere de la BD.
- **Verificar.** D2, D3 (primer/último ingreso por sala ⇒ salas sin datos recientes).
- **Medición QA.** 53 regiones y 134 pares región‑sala (151 nombres de sala); 17 regiones y 78 salas sin nombre en catálogo (151,486 y 310,605 filas); 17 regiones sin ingresos desde antes de 2026‑06 (cierre o fusión de salas; N1).
- **Mitigación.** Tabla maestra de salas conciliada; indicadores por sala solo con la clave `(cve_region, cve_sala)` de la vista.

## R‑10 🟡 ETL incremental de SQL Server roto/obsoleto

- **Evidencia.** [COD] `extractor_nocturno.py`: destino `public.expedientes` por defecto; 9 columnas leídas vs 13 configuradas; `INSERT` sin `ON CONFLICT` si no hay restricción (duplica cada noche); `ejercicio` = año actual si falta; sala constante por BD; tabla origen por defecto `dbo.expedientes` (no existe).
- **Impacto.** Los cambios en expedientes existentes solo llegan por carga masiva manual; la frescura depende de cuándo se corrió por última vez. [DOC] `analisis_actualizacion_nocturna_retrospectiva_multitabla.md` es solo propuesta.
- **Mitigación.** Declarar la fecha de corte por **última carga masiva completa conocida**, no por el refresco.

## R‑11 🟡 `numero_oficio` heurístico

- **Evidencia.** [COD] Regex `([A-Za-z0-9]+(?:[-/.][A-Za-z0-9\-/.]{2,})+|\d{5,})` sobre `resolucion_imp`, con fallback a `oficio_ultimo_acuerdo`, `num_DocMB`/`observaciones`/`num_doc`. Más laxa que `algoritmo._PATRON_ID` (≥6 caracteres, ≥3 dígitos). Puede devolver fechas, "S.A.", URLs, hashes de Mongo o tokens con punto final. [DOC] `CONTINUIDAD_CSI_TFJA.md` cita una función `fn_extraer_oficio_principal` que **no existe** en el SQL.
- **Verificar.** G2, G4, G5.
- **Mitigación.** No usar como llave; para estadísticas de oficios, recalcular con reglas estrictas y registrar la fuente.

## R‑12 🟠 Datos personales

- `actor`, `rep_legal`, `autemisora`, `sintesis_*` y `expedientes_acumulados` pueden contener personas físicas. Principio del proyecto: **publicar solo agregados**, umbral mínimo de celda (propuesta k ≥ 5, D‑06), sin listados nominales de personas físicas; revisar con la unidad de transparencia/datos personales del Tribunal antes de publicar rankings de litigantes o ponencias.

## R‑13 🟡 Cuantía

- SICJ sin tratamiento; SJL `regexp_replace('[^0-9.]','')` (descarta signo y coma decimal; `1.2.3` rompe la conversión a numeric y aborta todo el `REFRESH`). Montos extremos probables (errores de captura).
- **Medición QA.** SICJ: 36.5 % nulos, 3.8 % ceros, 59.7 % positivos, mediana 30,566, p99 ≈ 39.5 M, máximo 1.41 billones (exp. 1432/96); 999 ≥ 1e9, 64 ≥ 1e10, 2 ≥ 1e11; 2,489 entre 0 y 100. SJL: 30 % ceros, máximo 44.96 mil millones.
- **Verificar.** F1, F2. **Mitigación.** Percentiles/medianas y winsorización documentada; separar "con cuantía" (>0) de "sin cuantía".

## R‑14 🟡 SJL: no determinismo y solape

- `DISTINCT ON (num_expediente) ORDER BY num_expediente, fec_ingreso DESC` elige arbitrariamente cuando los documentos comparten fecha. Posible solape entre `BDSICJ-SJL` (en `SICJ_FISICO`) y Mongo `SJL` (`SJL_LINEA`). 58,221 documentos vs 58,147 expedientes ⇒ ≤74 con más de una actuación, lo que contradice la lectura del RCA (R‑01).
- **Verificar.** B2 (colisiones entre orígenes), D3.
- **Medición QA.** 58,147 expedientes SJL (2020‑2026), 0 duplicados exactos; la Región 32 (51,697 filas de BDSICJ‑SJL, JL v1, 2011‑2023) está en `SICJ_FISICO` y es 100 % "Concluido (0)"; el solape con SJL no se pudo evaluar por clave (formatos de `num_expediente` distintos).

## R‑15 🟠 Seguridad

- Contraseñas por defecto en `motor.py`, `carga_diaria.py`, `actualizar_vista_materializada.py`, `auditar_indices_matvw.py`, `refrescar_matvw_qa.py`, `replicar_dev_a_qa_multitabla.py`, `verificar_cifras…`, `extractor_mongo_nocturno.py`, `carga_masiva_*`, `extraer_admr…`, ejemplos de configuración y varios `.md`; `web_config.yaml` local con contraseña en claro. `usrcsiexp` es **superusuario** en la instancia local. **Recomendación:** rotar credenciales, usar `usrcsireportes` (solo SELECT) para este proyecto, variables de entorno/gestor de secretos. En este repositorio nunca se versionan credenciales (`.gitignore`, `scripts/db.py`).

## R‑16 ⚪ Inconsistencias documentales

Ver [05](05_cifras_de_control_historicas.md).

## R‑17 ✅ Sin instancia con la vista (resuelto)

- **Resolución (2026‑11‑28).** El usuario levantó el túnel a QA (`:5436`); la vista existe y se perfiló (ver [06](06_informe_perfilado_qa.md)). DEV local sigue vacío.
- **Evidencia original (E‑005 de la bitácora).** `127.0.0.1:5432` PostgreSQL 18.6: `dbcsiexp` ≈ 8 MB, esquemas `public`/`csiexp` sin objetos; puertos 5433‑5436 sin respuesta.
- **Acción original.** Decisión del usuario para ejecutar F1 (cumplida).

## R‑18 🔴 La vista de QA está enlazada a tablas `*_backup_anterior`

- **Evidencia (medida).** `pg_matviews.definition` (guardada en `outputs/perfilado_qa/definicion_vista_qa.sql`): `FROM csiexp.genm_expedientes_backup_anterior e … genm_exp_vivos_backup_anterior … genm_exp_tramites_backup_anterior … cprm_sentencias_backup_anterior … cprm_acuerdos_backup_anterior … genm_exp_acumulado_backup_anterior`. Filas de respaldo: expedientes 3,117,270 (= SICJ de la vista), sentencias 174,045, acuerdos 992,188, acumulados 221 (solo Sala 5). De 2,614,513 expedientes distintos en `genm_exp_tramites_backup_anterior` solo 20,041 coinciden con `genm_expedientes_backup_anterior`; en `genm_exp_vivos_backup_anterior`, 24,103 (scripts 20 y 22).
- **Mecanismo.** PostgreSQL liga la vista a los objetos por OID: el `RENAME` del swap (`carga_masiva_*`, `replicar_dev_a_qa_multitabla.py`) deja la vista leyendo la tabla ahora llamada `_backup_anterior`; un `REFRESH` posterior vuelve a leerla.
- **Impacto.** Estado procesal, sentencias, acuerdos, acumulados, trámites y contadores son inválidos o casi vacíos (R‑02, R‑20, R‑22); `total_acuerdos > 0` solo en 20,041 filas.
- **Cobertura potencial con tablas vigentes** (n = 3,080,997 expedientes distintos): vivos 97.2 %, trámites 80.3 %, sentencias 82.5 %, acuerdos 97.4 %, acumulado 0.5 % (`22_cobertura_potencial.txt`).
- **Mitigación.** Recomendación formal al equipo de CSI‑TFJA (D‑09): recrear la vista sobre las tablas vigentes con el SQL v2, unir por clave completa, índice único, verificar tras cada swap; este proyecto valida **antes de cada snapshot** que la definición no referencie tablas `*_backup*` (consulta sobre `pg_matviews`).

## R‑19 🟠 `ejercicio` inválido

- **Evidencia (medida).** 177,905 filas SICJ (5.6 %) con `ejercicio` < 1990 o > 2026 (mín. 1, máx. 16,618); patrones 7012, 4011, 16618…; presente en las Regiones 11, 17, 12, 89, 5, 3, 22, 23, 13, 1 (K1, K3). El 99.2 % de los plausibles coincide con el año de `fec_ingreso` (K2).
- **Impacto.** Cualquier agrupación por `ejercicio` es incorrecta. **Mitigación:** derivar el año de `fec_ingreso`; reservar `ejercicio` solo para diagnóstico.

## R‑20 🔴 `estado_tramite` no confiable

- **Evidencia (medida).** SICJ 97.6 % "En trámite" (2,920,921 "Validado"); 0 concluidos entre los expedientes de 2008 o anteriores; solo región 17 (2.6 %) y 32 (100 %) tienen concluidos; 147,697 expedientes "En trámite" tienen sentido o número de sentencia (E1, E2, L1‑L3). SJL: 100 % "Concluido". En las tablas vigentes `cve_MB` está presente en el 98.3 % de los vivos.
- **Impacto.** Inventario, rezago, productividad y duración inválidos. **Mitigación:** esperar la reconstrucción (R‑18), redefinir "concluido" con el área jurídica (D‑03) y recalcular.

## R‑21 🟠 Catálogos incompletos o ruidosos

- **Evidencia (medida).** 17 regiones y 78 salas sin nombre; `ley`/`materia` numéricos sin catálogo (Región 32: 51,238 leyes; Región 7: 12,148; Región 12: 36,952 materias); relleno de espacios CHAR (ley 3,006,935 filas; magistrado 2,574,311); `autoridad_superior` vacía en 86 %; 12,440 autoridades y 1.07 M emisoras distintas; `magistrado` vacío 17 % (M1‑M3, D1, D7, D8, G1).
- **Mitigación.** Normalización (`trim`, colapso de espacios, mayúsculas), tablas de homologación versionadas y partidas "sin mapear" visibles (F2).

## R‑22 🟡 Medios de impugnación y condena

- `amparos`/`revisiones`/`quejas` = 0 en todas las filas (F3); en origen 324/186/300 expedientes (0.01 %): indicador no viable aunque se reconstruya. `tuvo_condena` toma valores 0, 1, 2, 3 (3,110,722 / 63,579 / 1,103 / 13; L6): requiere catálogo `est_condena`.

