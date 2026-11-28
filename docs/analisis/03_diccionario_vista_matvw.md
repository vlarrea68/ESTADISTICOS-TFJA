# 03 · Diccionario de datos de `csiexp.matvw_expedientes_todos`

**Versión de referencia:** definición vigente en `CSI-TFJA/etl/sql/recrear_vista_materializada_enriquecida.sql` — **38 columnas** (conteo propio del DDL; los documentos hablan de 26/28/37, ver [05](05_cifras_de_control_historicas.md)). **Verificado contra QA el 2026‑11‑28: la vista real tiene 37 columnas** (ver §4).

**Granularidad esperada:** una fila por expediente. Dos ramas unidas con `UNION ALL`: `SICJ_FISICO` (genm_expedientes + joins) y `SJL_LINEA` (genm_expedientes_sjl con `DISTINCT ON (num_expediente)`).

**Clave natural propuesta** (no impuesta por la BD): `(origen_sistema, cve_region, cve_sala, num_expediente, ejercicio)` — ver R‑01. El índice único recomendado por CSI‑TFJA **no se creó**.

Leyenda de **rol estadístico**: `ID` identificador · `DIM` dimensión · `MED` medida · `FEC` fecha · `TXT` texto libre · `FLAG` indicador 0/1 · `DER` derivable. **Apto**: ✅ usable tal cual · ⚠️ usable con reglas · ❌ no usar para estadística sin tratamiento.

## 1. Columnas

| # | Columna | Tipo (DDL) | Rol | SICJ_FISICO (origen y regla) | SJL_LINEA (origen y regla) | Apto | Notas / advertencias estadísticas |
|--:|---|---|---|---|---|:-:|---|
| 1 | `origen_sistema` | text | DIM | `'SICJ_FISICO'` | `'SJL_LINEA'` | ✅ | Los 51,697 expedientes de la BD SQL Server `BDSICJ-SJL` (JL v1) entran como `SICJ_FISICO` **[DOC]**; "en línea" está repartido en dos orígenes |
| 2 | `num_expediente` | varchar(100) | ID | `genm_expedientes.num_expediente` (`NNNN/AA-RR-SS-X`) | `numExp` de Mongo (`0001-2020-02-C-08-01-01-02-L`) | ❌ solo | **No es clave** (49,421 colisiones reportadas); formatos distintos por rama |
| 3 | `ejercicio` | smallint | FEC/DIM | `e.ejercicio` | año de `fec_ingreso` (`extractor_mongo:313-316`) | ⚠️ | Verificar coherencia con año de `fec_ingreso` (C3) |
| 4 | `fec_ingreso` | timestamp | FEC | fecha de radicación | `fechaIngresoExp`; si es numérico se usa `fromtimestamp` → riesgo **1970** (`extractor_mongo:292-296`) | ✅/⚠️ | Única fecha con tipo correcto. Último valor máximo documentado: 2026‑11‑05 (corte de SJL) |
| 5 | `cve_region` | numeric | DIM | `e.cve_region` | **constante 99** (`extractor_mongo:368`) | ⚠️ | SJL no tiene región real |
| 6 | `nombre_region` | text | DIM | `clac_regiones.descripcion`; si falta `'Región N'` | `'SALA ESPECIALIZADA EN JUICIO EN LÍNEA'` | ⚠️ | 36 regiones en `clac_regiones`, 54 en `cat_regiones_csi` |
| 7 | `cve_sala` | numeric | DIM | `e.cve_sala` | **constante 1** | ⚠️ | La clave de sala solo es única junto con `cve_region`; 52 BDs físicas ≠ 54/56 salas |
| 8 | `nombre_sala` | text | DIM | `clac_salas.descripcion`; si falta `'Sala N'` | `datos_crudos_sjl->>'sala'` (ej. "Sala Regional en Chihuahua") | ⚠️ | Taxonomías distintas; construir catálogo canónico de salas |
| 9 | `actor` | text | TXT | `e.actor` | `actor` (prefijos tipo "Persona Moral - ") | ⚠️ | **Datos personales** (R‑12). Para concentración de litigantes requiere normalización |
| 10 | `rep_legal` | text | TXT | `e.rep_legal` | **siempre vacío** (`vw_T1` no lo trae) | ❌ | Solo SICJ |
| 11 | `autemisora` | text | TXT/DIM | texto libre (`clac_autemisoras` tiene 1 fila) | `parteDemandada` | ⚠️ | Alta cardinalidad; requiere normalización |
| 12 | `autoridad_superior` | text | DIM | `clac_autsuperiores.descripcion` (170) | `parteDemandada` (≈ autoridad emisora, no cabeza de sector) | ⚠️ | **No equivalentes** entre ramas |
| 13 | `resolucion_imp` | text | TXT | acto impugnado | ídem | ❌ | Texto libre; útil solo para clasificación |
| 14 | `cuantia` | numeric | MED | `e.cuantia` sin tratamiento | texto → `regexp_replace('[^0-9.]','')` → numeric (`:153`) | ⚠️ | 0/NULL sin significado documentado (¿indeterminada?). En SJL, más de un `.` rompe el REFRESH; se pierde signo/coma decimal |
| 15 | `via_tramitacion` | text | DIM | `est_suma=1` → 'Vía Sumaria', todo lo demás (incl. NULL) → 'Vía Ordinaria' | `viaSubstanciacion` crudo ("Ordinaria") | ⚠️ | Categorías no coinciden entre ramas; el NULL se vuelve "Ordinaria" |
| 16 | `magistrado` | text | DIM | nombre+paterno+materno de `clac_magistrados` | `ponencia` ("Ponencia 01 - Nombre") | ⚠️ | Formatos distintos; 126 magistrados en catálogo; sensibilidad institucional |
| 17 | `ley` | text | DIM | `clac_leyes.descripcion` (97) o **código en texto** si falta | texto libre | ⚠️ | Mezcla de códigos y descripciones |
| 18 | `materia` | text | DIM | `clac_materias.descripcion` (32) o código | `materia - submateria` | ⚠️ | Vocabularios distintos entre ramas |
| 19 | `boletin` | text | TXT | `num_DocMB`, si no `observaciones` | `observaciones` o `num_doc` (puede ser hash interno `163E8E…-618F…`) | ❌ | Semántica distinta por rama; no usar como oficio |
| 20 | `estado_tramite` | text | DIM (compuesta) | CASE: `Concluido (desc. baja)` → `Concluido (terminacion)` → `En trámite (desc. alta)` → `En trámite (Validado)` → `En trámite` | `Concluido (terminacion)` si hay; si no `En trámite (estadoProcesal)`; default `En trámite` | ⚠️ | **Derivar `estado_base`** = prefijo antes de ` (`. En SJL `FINALIZADO` sin `terminacion` ⇒ "En trámite (FINALIZADO)" (R‑08). Depende de `cve_MB` (¿valores por defecto?) |
| 21 | `sentencia` | text | DIM | `desc_movto` del movimiento de baja o `terminacion` | `terminacion` (`subtipoBajaExp`/`rubroBaja`) | ⚠️ | **Es el tipo de baja** ("Sentencia de Fondo", "Desechamiento"…), **no el sentido del fallo** |
| 22 | `fecha_sentencia` | **text** `YYYY-MM-DD` / `''` | FEC | `to_char(vivos.fec_MB)` | `to_char(fec_sentencia)` | ⚠️ | Es *fecha de baja*. Usar `NULLIF(col,'')::date`; validar rango |
| 23 | `amparos` | integer | MED | `vivos.cant_Amp` | **siempre 0** | ⚠️ | Solo SICJ; en SJL el 0 no es dato real |
| 24 | `revisiones` | integer | MED | `vivos.cant_Rev` | **siempre 0** | ⚠️ | ídem |
| 25 | `quejas` | integer | MED | `vivos.cant_Que` | **siempre 0** | ⚠️ | ídem |
| 26 | `total_acuerdos` | integer | MED | `COUNT(*)` de `genm_exp_tramites` por `num_expediente` (movimientos, no solo acuerdos) | filas del expediente en `genm_expedientes_sjl` (default 1) | ❌ SJL / ⚠️ SICJ | **No comparable** entre ramas; riesgo de suma cruzada entre homónimos (R‑01) |
| 27 | `fecha_ultimo_tramite` | **text** / `''` | FEC | `MAX(COALESCE(fec_mb, fec_ma))` de trámites | `MAX(COALESCE(fec_sentencia, fec_ingreso))` | ⚠️/❌ | En SJL no es un trámite real |
| 28 | `tuvo_suspension` | integer 0/1 | FLAG | 1 si `cve_ma` o `cve_mb` ∈ {44, 144} (códigos fijos) | `suspensionMedidasCautelares` ∈ {si, sí, 1, true} | ⚠️ | No distingue solicitada/otorgada; códigos sin validar (R‑08) |
| 29 | `sentido_sentencia` | text | DIM | `clac_sentidos.descripcion` de la **última** fila de `cprm_sentencias` (orden `fec_sentencia DESC NULLS LAST, no_entrada DESC`) | `= sentencia` (copia) | ⚠️ | **Cobertura por verificar** (R‑02). Sin filtro de estado/tipo de sentencia (podría ser interlocutoria o dada de baja) |
| 30 | `sintesis_sentencia` | text | TXT | síntesis o descripción | `''` | ❌ | Texto; PII potencial |
| 31 | `num_sentencia` | text | ID | `cprm_sentencias.num_sentencia` | `''` | ⚠️ | Útil para cobertura (¿tiene sentencia registrada?) |
| 32 | `tuvo_condena` | smallint 0/1 | FLAG | `est_condena` de la última sentencia | **siempre 0** | ⚠️ | Documentado como TRUE/FALSE en algún doc y 1/0 en otros |
| 33 | `tipo_ultimo_acuerdo` | text | DIM | `clac_acuerdos.descripcion` del último acuerdo (`cprm_acuerdos`) | `''` | ⚠️ | 1,382 tipos de acuerdo; cobertura por verificar |
| 34 | `sintesis_ultimo_acuerdo` | text | TXT | — | `''` | ❌ | Texto |
| 35 | `oficio_ultimo_acuerdo` | text | TXT | `cprm_acuerdos.num_oficio` | `''` | ⚠️ | — |
| 36 | `numero_oficio` | text | DER | 1ª subcadena que cumple la regex en `resolucion_imp`; si no, `oficio_ultimo_acuerdo`; si no `num_DocMB` | ídem con `observaciones` y `num_doc` | ❌ | **Heurístico** (R‑11): puede devolver fechas, siglas ("S.A."), URLs o hashes; no indica la fuente |
| 37 | `es_acumulado` | integer 0/1 | FLAG | 1 si existe en `genm_exp_acumulado` | **siempre 0** | ⚠️ | Solo SICJ; cobertura por verificar |
| 38 | `expedientes_acumulados` | text | TXT | `string_agg` de expedientes acumulados | `''` | ❌ | Texto |

## 2. Reglas de lectura recomendadas (aplicar en la capa limpia)

| Necesidad | Regla |
|---|---|
| Fechas de texto | `NULLIF(col,'')::date` con validación (`>= 1990-01-01` y `<= fecha de corte`); registrar rechazos |
| Estado procesal | `estado_base = split_part(estado_tramite,' (',1)` ∈ {`En trámite`, `Concluido`}; mapear SJL `FINALIZADO` a `Concluido` solo tras confirmación (decisión D‑03) |
| Sala canónica | Tabla maestra `(origen_sistema, cve_region, cve_sala) → sala_canonica, region_canonica` conciliada con `cat_regiones_csi` |
| Clave de entidad | `(origen_sistema, cve_region, cve_sala, num_expediente)` y `ejercicio` como desempate; filas duplicadas se marcan (`es_duplicado`) en vez de borrarse |
| Vía | Normalizar a {`Sumaria`, `Ordinaria`, `Otra/ND`} |
| Medidas SJL no disponibles | Tratar `amparos`, `revisiones`, `quejas`, `rep_legal`, `total_acuerdos` y `tuvo_condena` de SJL como **NULL (no disponible)**, no como 0 |
| Cobertura | Agregar banderas `tiene_sentencia_registrada` (`num_sentencia <> ''`), `tiene_tramites` (`total_acuerdos > 0`) para medir representatividad |

## 3. Índices existentes (14, ninguno único)

B‑tree: `num_expediente`, `fec_ingreso`, `magistrado`, `cuantia`, `total_acuerdos`, `tuvo_suspension`, `boletin`, `sentido_sentencia`, `es_acumulado`, `numero_oficio`. GIN: `to_tsvector('spanish', actor)`, `actor` trigramas, `resolucion_imp` trigramas, `numero_oficio` trigramas. Faltan índices por `(cve_region, cve_sala)`, `ejercicio`, `estado_tramite`, `materia` y `ley`, que serían útiles para agregaciones; **no se crearán** (BD de solo lectura): las agregaciones se harán sobre el snapshot local.

## 4. Verificación contra QA (2026‑11‑28)

La vista real de QA (consulta A3, `outputs/perfilado_qa/perfilado_vista.json`) tiene **37 columnas**: coincide con el §1 salvo que **no existe `numero_oficio`** (columna 36 del §1), por lo que `es_acumulado` y `expedientes_acumulados` son las columnas 36 y 37 reales. Su definición real referencia tablas `*_backup_anterior` (ver [R‑18](04_calidad_y_riesgos.md) y [06](06_informe_perfilado_qa.md)): **el §1 describe la intención del SQL del repositorio; los datos de QA solo la cumplen parcialmente**.

### 4.1 Tipos reales y completitud medida (n = 3,175,417; consulta G1)

| # | Columna | Tipo real | Nulos | Vacíos (`''`) | % sin dato |
|--:|---|---|--:|--:|--:|
| 1 | `origen_sistema` | text | 0 | 0 | 0.0 % |
| 2 | `num_expediente` | character varying | 0 | 0 | 0.0 % |
| 3 | `ejercicio` | smallint | 0 | 0 | 0.0 % |
| 4 | `fec_ingreso` | timestamp without time zone | 0 | 0 | 0.0 % |
| 5 | `cve_region` | numeric | 0 | 0 | 0.0 % |
| 6 | `nombre_region` | text | 0 | 0 | 0.0 % |
| 7 | `cve_sala` | numeric | 0 | 0 | 0.0 % |
| 8 | `nombre_sala` | text | 0 | 0 | 0.0 % |
| 9 | `actor` | character varying | 0 | 114 | 0.0 % |
| 10 | `rep_legal` | character varying | 1,007,767 | 224,022 | 38.8 % |
| 11 | `autemisora` | character varying | 57,478 | 15,100 | 2.3 % |
| 12 | `autoridad_superior` | text | 0 | 2,740,165 | 86.3 % |
| 13 | `resolucion_imp` | text | 0 | 4,171 | 0.1 % |
| 14 | `cuantia` | numeric | 1,137,684 | 0 | 35.8 % |
| 15 | `via_tramitacion` | text | 0 | 0 | 0.0 % |
| 16 | `magistrado` | text | 0 | 542,959 | 17.1 % |
| 17 | `ley` | character varying | 0 | 15,280 | 0.5 % |
| 18 | `materia` | character varying | 0 | 10,418 | 0.3 % |
| 19 | `boletin` | text | 0 | 3,093,421 | 97.4 % |
| 20 | `estado_tramite` | text | 0 | 0 | 0.0 % |
| 21 | `sentencia` | text | 0 | 3,041,725 | 95.8 % |
| 22 | `fecha_sentencia` | text | 0 | 3,110,520 | 98.0 % |
| 23 | `amparos` | integer | 0 | 0 | 0.0 % |
| 24 | `revisiones` | integer | 0 | 0 | 0.0 % |
| 25 | `quejas` | integer | 0 | 0 | 0.0 % |
| 26 | `total_acuerdos` | integer | 0 | 0 | 0.0 % |
| 27 | `fecha_ultimo_tramite` | text | 0 | 3,097,229 | 97.5 % |
| 28 | `tuvo_suspension` | integer | 0 | 0 | 0.0 % |
| 29 | `sentido_sentencia` | text | 0 | 2,999,496 | 94.5 % |
| 30 | `sintesis_sentencia` | text | 0 | 3,085,254 | 97.2 % |
| 31 | `num_sentencia` | text | 0 | 3,027,720 | 95.3 % |
| 32 | `tuvo_condena` | smallint | 0 | 0 | 0.0 % |
| 33 | `tipo_ultimo_acuerdo` | text | 0 | 2,997,901 | 94.4 % |
| 34 | `sintesis_ultimo_acuerdo` | text | 0 | 3,130,526 | 98.6 % |
| 35 | `oficio_ultimo_acuerdo` | text | 0 | 3,160,264 | 99.5 % |
| 36 | `es_acumulado` | integer | 0 | 0 | 0.0 % |
| 37 | `expedientes_acumulados` | text | 0 | 3,175,226 | 100.0 % |

Lectura rápida: las columnas de resolución, acuerdos y acumulados están vacías en > 94 % por R‑18; `autoridad_superior` (86 %), `boletin` (97 %), `rep_legal` (39 %) y `cuantia` (36 % nula) tienen huecos propios del origen; `magistrado` vacío en 17 %.

### 4.2 Particularidades de formato detectadas

- **Relleno de espacios (CHAR heredado):** `ley` con espacios en 3,006,935 filas y `magistrado` con espacios internos múltiples en 2,574,311 (M1). Normalizar con `trim` y colapso de espacios.
- **`ejercicio`** inválido en 177,905 filas (R‑19): no usar; derivar de `fec_ingreso`.
- **`tuvo_condena`** con valores 0/1/2/3 (L6); **`via_tramitacion`** con etiquetas distintas por origen ("Vía Ordinaria" vs "Ordinaria") (D4).
- **`cve_region`/`cve_sala`** son `numeric` (se leen como `Decimal`; convertir a entero).
- **`nombre_region`/`nombre_sala`**: fallback "Región N"/"Sala N" cuando el catálogo no tiene la clave (151,486 y 310,605 filas).
