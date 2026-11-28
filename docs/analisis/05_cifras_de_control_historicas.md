# 05 · Cifras de control históricas y discrepancias documentales

Las cifras de las secciones 1‑4 son **[DOC]** de `CSI-TFJA/docs`. La sección 5 contiene la **medición propia sobre QA (2026‑11‑28)**. Úsese siempre con fecha y fuente.

## 1. Cronología de volúmenes

| Fecha | `genm_expedientes` | Vista `matvw_expedientes_todos` | Columnas | Fuente |
|---|---:|---:|:-:|---|
| 5/6‑nov‑2026 | 3,081,284 | 3,153,195 (≈3.095 M SICJ + 58.1 K SJL; 5,373 MB datos, 5,728 MB con índices) | 28 | `BITACORA.md`, `auditoria_indices_vista_materializada.md` |
| 12/13‑nov | 3,081,284 | 3,153,195 (QA llegó con 25 col) | 28 / 25 | `replicacion_dev_a_qa_postgres.md` |
| 18‑nov | **3,116,050** (52/52 BDs) | — | — | `informe_ejecucion_carga_masiva_genm_expedientes.md` |
| 19/20‑nov | 3,116,050 | **3,174,197** (= 3,116,050 + 58,147) | 37 | `BITACORA.md` Hitos 44‑47, `homologacion_*` |
| 24‑nov (antes de recarga) | 3,117,950 | 3,176,097 | — | `analisis_actualizacion_nocturna_retrospectiva_multitabla.md`, `informe_…blue_green_swap_dev.md` |
| 25‑nov **DEV** | 3,117,612 | **3,189,587** (7.3 GB) | 37 (38 en el SQL actual) | `informe_ejecucion_carga_masiva_blue_green_swap_dev.md` |
| 25‑nov **QA** | 3,117,612 | **3,175,417** (3,117,270 SICJ + 58,147 SJL; 6,021 MB) | 37 | `informe_ejecucion_replicacion_dev_a_qa_multitabla.md` |

## 2. Tablas base tras la recarga completa del 25‑nov (DEV = QA según el informe)

| Tabla | Filas | Notas |
|---|---:|---|
| `genm_expedientes` | 3,117,612 | |
| `genm_exp_vivos` | 3,172,498 | **> filas que expedientes** (no 1:1) |
| `gend_exp_vivos` | 3,026,953 | |
| `genm_exp_tramites` | 5,497,833 | |
| `genm_exp_acumulado` | 20,409 | antes 221 (solo Sala 5) |
| `admr_usuarios_salas` | 79,923 | antes 8,758 (deduplicada); no alimenta la vista |
| `cprm_sentencias` | 4,153,896 | antes 174,045 (solo Sala 5) |
| `cprm_acuerdos` | 27,985,169 | antes 992,188 (solo Sala 5) |
| **Total 8 tablas** | **47,054,293** | |
| `genm_expedientes_sjl` | 58,221 docs (5‑nov), 58,220 insertados | 58,147 expedientes distintos en la vista |

Mayores BDs (18‑nov): BDSICJ (CDMX) 772,144 · EM10401 232,262 · JC03901 203,878 · NL01901 196,590 · CO03501 147,019.

Rango temporal documentado: los 200 K más recientes cubren 2025‑03‑11 → 2026‑11‑05; **máximo `fec_ingreso` conocido 2026‑11‑05** (corte de SJL). Mínimo y distribución por año **no están documentados** (se medirá con C1/C2).

## 3. Catálogos (filas)

`clac_salas` 56 · `clac_regiones` 36 · `cat_regiones_csi` 54 (53 activas) · `clac_magistrados` 126 · `clac_secretarios` 18 · `clac_autsuperiores` 170 · `clac_autemisoras` **1** · `clac_leyes` 97 · `clac_materias` 32 · `clac_tipos_materia` 87 · `admm_tramites` 101 · `clac_sentidos` 39 · `clar_sentencias_sentidos` 198 · `clac_tipos_sentencia` 41 · `clac_tipos_acuerdo` 1,382 · `clar_acuerdos_promociones` 4,143 · `clac_municipios` 2,445 · `clac_cp` 55,891.

## 4. Discrepancias detectadas (no citar sin aclararlas)

| # | Discrepancia | Fuentes | Resolución propuesta |
|---|---|---|---|
| 1 | Columnas de la vista: 26 (texto) vs 28 (tabla) vs 37 (docs v2) vs **38 (SQL vigente)** | `arquitectura_vista_materializada_unificada.md`, `homologacion_*`, SQL | A3 contra la BD |
| 2 | Vista DEV 3,189,587 vs QA 3,175,417 (+14,170) con 8 tablas "idénticas" | informes 25‑nov | B1/B4 en ambos ambientes |
| 3 | QA: 3,117,270 SICJ < 3,117,612 expedientes (‑342) con LEFT JOIN | ídem | A1/D3 |
| 4 | 3,153,195 − 3,081,284 = 71,911 vs ~58.1 K SJL (≈13.7 K de más) | auditoría de índices | B1 |
| 5 | "49,421" = colisiones de `num_expediente` **y** expedientes SJL con varias actuaciones | `auditoria_indices…`, RCA | B2, B4 |
| 6 | Cifras de tablas enriquecidas (136,020/174,045/992,188/221) presentadas como "consolidado 52 BDs" cuando eran solo Sala 5 | `homologacion_*`, `replicacion_*` vs `BITACORA` Hito 44 | G3 |
| 7 | 52 vs 54 vs 55 vs 56 salas | varios | D2/D3 + tabla maestra |
| 8 | PostgreSQL 16 vs 18 en DEV | `informe_…genm_expedientes` vs `replicacion_dev_a_qa_postgres` | irrelevante para estadística; sondeo local = 18.6 |
| 9 | `tuvo_condena` documentado como TRUE/FALSE y como 1/0 | varios | A3 |
| 10 | "Registros previos" del 25‑nov (106,703; 109,631; 179,933; 137,042; 856,690) no concuerdan con cifras del 24‑nov | blue‑green vs retrospectiva | informativo |
| 11 | README de `archivos/archivos` describe SQLite y rutas `buscador/` obsoletas; `fn_extraer_oficio_principal` inexistente | README, `CONTINUIDAD` | informativo |

## 5. Medición propia en QA (2026‑11‑28, solo lectura)

| Objeto | Filas medidas | Comentario |
|---|---:|---|
| `matvw_expedientes_todos` | **3,175,417** | = 3,117,270 SICJ + 58,147 SJL; coincide con el informe del 25‑nov; 37 columnas |
| `genm_expedientes` (vigente) | 3,117,612 | 342 más que la vista |
| `genm_expedientes_backup_anterior` | 3,117,270 | **= SICJ de la vista** (la vista lee de aquí) |
| `genm_exp_vivos` vigente / respaldo | 3,172,498 / 3,167,426 | |
| `genm_exp_tramites` vigente / respaldo | 5,497,833 / 5,483,611 | |
| `cprm_sentencias` vigente / respaldo | 4,153,896 / 174,045 | respaldo = solo Sala 5 |
| `cprm_acuerdos` vigente / respaldo | 27,985,169 / 992,188 | respaldo = solo Sala 5 |
| `genm_exp_acumulado` vigente / respaldo | 20,409 / 221 | respaldo = solo Sala 5 |
| `genm_expedientes_sjl` | 58,221 | 58,147 expedientes distintos en la vista |
| `admr_usuarios_salas` | 79,923 | |
| Tamaño de la BD | 38 GB | vista 6,021 MB (12 índices) |
| Expedientes de `genm_expedientes` no presentes en la vista (clave completa) | 1,554 | consecuencia de leer el respaldo |

Resuelven las discrepancias de la sección 4: **#1** (columnas) → 37 en QA; **#3** (‑342) → la vista lee el respaldo de 3,117,270 filas; **#6** (cifras de Sala 5 presentadas como consolidado) → la vista efectivamente solo contiene Sala 5 en esos campos. Siguen sin resolver **#2** (DEV vs QA: DEV local vacío), **#5** (la cifra 49,421 no se reprodujo: se midieron 11,953 cadenas repetidas / 48,567 filas, y 58,147 expedientes SJL sin duplicados exactos) y **#7** (salas: 53 regiones / 134 pares región‑sala en la vista).

