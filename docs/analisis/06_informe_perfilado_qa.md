# 06 · Informe de perfilado de la vista en QA (datos medidos)

**Fecha de medición:** 2026-11-28 · **Instancia:** QA, PostgreSQL 18.6 (Ubuntu) vía túnel `127.0.0.1:5436`, BD `dbcsiexp` (38 GB) · **Objeto:** `csiexp.matvw_expedientes_todos` · **Modo:** sesiones `READ ONLY` (ninguna sentencia de escritura; ver [bitácora](../BITACORA.md) E‑012…E‑020).
**Evidencia:** `outputs/perfilado_qa/` (batería A‑H, 42 consultas), `outputs/perfilado_qa_complementario/` (K‑N, 23 consultas), `outputs/perfilado_qa/22_cobertura_potencial.txt`, `outputs/perfilado_qa/definicion_vista_qa.sql` (definición real de la vista). Cada hallazgo cita el id de consulta.

> **Veredicto.** La vista de QA **no es utilizable hoy para estadísticas de estado procesal, resoluciones, duración confiable ni actividad procesal**: está enlazada a las tablas `*_backup_anterior` y combina generaciones distintas de datos. **Sí es utilizable** para estadísticas de **ingreso** (volumen por tiempo, sala/región, ley/materia, vía, cuantía con reservas) y para el análisis de calidad. La causa raíz y la corrección (a cargo del dueño de la vista) están en §2.

## 1. Estructura y volumen

| Medida | Valor | Consulta |
|---|---:|---|
| Filas | **3,175,417** = 3,117,270 `SICJ_FISICO` + 58,147 `SJL_LINEA` (coincide con lo documentado el 25‑nov) | A1 |
| Columnas | **37** (no 38): falta `numero_oficio`; no coincide con el SQL del repositorio | A3 |
| Vista poblada / tamaño | sí / 6,021 MB (12 índices, ninguno único) | A2, A4 |
| Unicidad de clave `(origen, región, sala, num_expediente, ejercicio)` | 3,175,415 claves distintas → **solo 2 filas sobrantes** (2 expedientes con dos registros de actor casi idéntico) | B1, B3, K6 |
| Filas duplicadas exactas | 0 | B4 |
| Colisiones de `num_expediente` | 11,953 cadenas en 48,567 filas (1.5 %); **11,948 entre salas distintas**, 5 dentro de la misma | B2, K5 |
| Fecha máxima de ingreso | SICJ 2026‑11‑24; SJL 2026‑11‑05 (SJL con 19 días de rezago) | C1, H1 |

**Lectura.** R‑01 queda **acotado**: no hay multiplicación de filas por los JOIN en el contenido actual y la clave natural es prácticamente única. Las colisiones de `num_expediente` son homónimos reales entre salas (no duplicados): cualquier unión por `num_expediente` solo sería incorrecta; la clave de entidad debe incluir región y sala.

## 2. Causa raíz: la vista está enlazada a tablas de respaldo (**R‑18, crítico**)

La definición real (`pg_matviews.definition`) lee de **`genm_expedientes_backup_anterior`, `genm_exp_vivos_backup_anterior`, `genm_exp_tramites_backup_anterior`, `cprm_sentencias_backup_anterior`, `cprm_acuerdos_backup_anterior` y `genm_exp_acumulado_backup_anterior`**, no de las tablas vigentes. Es el efecto previsto de renombrar tablas en el *swap* (la vista sigue ligada por OID a la tabla renombrada) que habíamos marcado como inferencia en R‑04: **queda confirmado**.

| Tabla | Vigente (25‑nov) | Respaldo (lo que lee la vista) |
|---|---:|---:|
| `genm_expedientes` | 3,117,612 | 3,117,270 (= SICJ de la vista) |
| `genm_exp_vivos` | 3,172,498 | 3,167,426 |
| `genm_exp_tramites` | 5,497,833 | 5,483,611 |
| `cprm_sentencias` | 4,153,896 | **174,045** (solo Sala 5) |
| `cprm_acuerdos` | 27,985,169 | **992,188** (solo Sala 5) |
| `genm_exp_acumulado` | 20,409 | **221** (solo Sala 5) |

Además las generaciones **no son compatibles entre sí**: de 2,614,513 expedientes distintos en `genm_exp_tramites_backup_anterior` solo **20,041** existen en `genm_expedientes_backup_anterior`; de `genm_exp_vivos_backup_anterior` solo **24,103** enlazan. Por eso `total_acuerdos > 0` aparece únicamente en 20,041 filas SICJ (F4, comprobado: coincide exactamente). Las tablas vigentes sí enlazan con normalidad (por sala, entre ≈ 89 % y 100 % de las filas de vivos, trámites y sentencias encuentran su expediente por `num_expediente`; p. ej. `idgenmexp` 16: 89 % en vivos y trámites, 99 % en sentencias).

**Cobertura potencial** si la vista se reconstruyera con las tablas vigentes (expedientes distintos de `genm_expedientes`, n = 3,080,997): con `vivos` 97.2 %, con `trámites` 80.3 %, con `sentencia` 82.5 %, con `acuerdos` 97.4 %, con `acumulado` 0.5 %. Aun así los contadores de amparo/revisión/queja son casi nulos en origen: **324 / 186 / 300 expedientes** (22_cobertura_potencial).

**Corrección (fuera de nuestro alcance de escritura):** `DROP`/`CREATE` de la vista apuntando a las tablas vigentes con el SQL v2 del repositorio, uniendo por clave completa (región/sala o `idgenmexp`) y agregando `UNIQUE INDEX`; eliminar el patrón de *swap* que deja vistas ligadas a respaldos. Se redactará como recomendación formal al equipo de CSI‑TFJA (decisión D‑09).

## 3. Resultados por tema

### 3.1 Estado procesal — **no confiable** (R‑20)

- SICJ: **97.6 % "En trámite"** (3,041,725 de 3,117,270), de ellos 2,920,921 "En trámite (Validado)"; solo 75,545 "Concluido" (E1, E2).
- **Ningún expediente de 2008 o anterior figura concluido** y solo 0.1‑10 % en 2009‑2014 (L1). La región 17 tiene 19,668 concluidos (2.6 %), la 32 el 100 %, el resto 0 % (L2).
- 147,697 expedientes "En trámite" **ya tienen** sentido o número de sentencia (L3), y 117,774 tienen `sentido_sentencia` (E6): contradicción interna.
- En las tablas vigentes, `genm_exp_vivos.cve_MB` (baja) está presente en el 98.3 % de los registros: 2.30 M "Sentencia de Fondo", 276 K "Sobreseimiento", 235 K "Desechamiento", 89 K "Expediente remitido por apertura de nueva sala", 78 K "Incompetencia"… Es decir, **tras la reconstrucción la proporción "Concluido" cambiaría radicalmente** (de 2.4 % a ≈ 98 %). Cualquier cifra de inventario/rezago de la vista actual es inválida.
- SJL: **100 % "Concluido"** (58,147) con `sentencia` = `sentido_sentencia` = descripción de baja ("Sentencia simple de fondo" 31,001; "Sin registro" 17,099; acuerdos de desechamiento…) (E1, E3, E4): la fuente SJL (`vw_T1`) parece contener solo bajas, o el mapeo de estado no distingue.
- Región 32 (51,697 filas, ingreso 2011‑08 → 2023‑05, BDSICJ‑SJL / JL v1): `Concluido (0)`, `ley = '0'`, `materia` numérica, sala "Sala 1" (M4, M2).

### 3.2 Sentencias, acuerdos y acumulados — **cobertura solo Región 5** (R‑02/R‑18)

Del total de 175,921 filas con `sentido_sentencia`, 58,147 son SJL y **112,556 son de la Región 5** (76.5 % de sus expedientes); `tuvo_condena = 1` ocurre **solo en la Región 5** (63,579) y los 191 acumulados también; el resto de regiones tiene 0‑1,445 filas (G3). Para comparación, en las tablas vigentes la Región 6 tiene 162,777 expedientes con sentencia y la vista muestra 1,445 (≈ 0.9 %); la Región 17, 643,203 vs 45.

- `tuvo_condena` **no es booleano**: valores 0 (3,110,722), 1 (63,579), 2 (1,103) y 3 (13) (L6); requiere catálogo `est_condena`.
- `tipo_ultimo_acuerdo` vacío en 2,997,901 filas (94.4 %); `sintesis_sentencia` vacía 97.2 %; `num_sentencia` vacío 95.3 % (G1).

### 3.3 Fechas

- `fec_ingreso`: sin nulos ni futuras; mínimo 1900‑01‑01 (2 filas), 54 filas < 1990 (C1, C6); el volumen es plausible desde 1996 (9,068) con picos de 135‑157 mil/año en 2005 y 2015‑2018 (C2).
- **`ejercicio` inválido en 177,905 filas SICJ (5.6 %)**: valores con prefijo + año (7012, 4011, 16618…), mínimo 1 y máximo 16,618 (K1, K3); afecta las Regiones 11, 17, 12, 89, 5, 3, 22, 23, 13, 1. Entre los plausibles, 99.2 % coincide con el año de `fec_ingreso` (K2). **R‑19:** derivar el año de `fec_ingreso`.
- `fecha_sentencia` presente en **64,897 filas (2.0 %)**: 41,048 SJL y 23,849 SICJ; `fecha_ultimo_tramite` en 78,188 (2.5 %) (C4, L3). Formato siempre ISO, sin fechas futuras; solo 2 sentencias antes del ingreso y 1 trámite antes del ingreso (C5).
- Duración ingreso→sentencia (solo con fecha válida): SICJ n = 23,848, mediana **183 días** (p10 34, p90 407); SJL n = 41,047, mediana **271 días** (p10 85, p90 715) (L5). **No representativa** de la población (sesgo de selección: solo expedientes con fecha de baja cargada).
- Concluidos por año de fecha de sentencia: SJL 5.4 K (2022) → 10.4 K (2026 parcial); SICJ ≈ 250‑370 por año (artefacto de la carga, no producción real) (L4).

### 3.4 Dimensiones y catálogos

- Regiones: 53 en la vista; **17 sin nombre en el catálogo** (151,486 filas, fallback "Región N") y **78 salas sin nombre** (310,605 filas, fallback "Sala N") (M3, D2). Salas por clave 134, por nombre 151 (D1).
- Texto con **relleno de espacios heredado (CHAR)**: `ley` con espacios en 3,006,935 filas (2,528 valores distintos; 2,493 tras `trim`); `magistrado` con espacios internos múltiples en 2,574,311 filas (el nombre completo viene con relleno: "TRINIDAD …… CUELLAR …… CARRERA") (M1, D8). Requiere normalización.
- `ley`/`materia` como **código numérico** (catálogo faltante): Región 32 (51,238 / 51,271), Región 7 (12,148 leyes), 13, 8, 90, 12 (36,952 materias)… (M2, D5: "0" 51,541 y "911" 32,535 filas).
- `autoridad_superior` vacía en 2,740,165 filas (86 % del total; 88 % de SICJ); 12,440 valores distintos con variantes ("Procuraduría Federal del Consumidor.-México, D.F."); `autemisora` 1,067,219 valores distintos (texto libre) (D1, D7, G1). `magistrado` vacío en 542,959 (17 %); 295 distintos.
- Vía: SICJ "Vía Ordinaria" 74.2 % / "Vía Sumaria" 25.8 %; SJL "Ordinaria"/"Sumaria" (etiquetas distintas) (D4). Regiones/salas **cerradas o fusionadas** (último ingreso anterior a 2026‑06): 17 regiones, p. ej. 22 (2024‑11), 93/94/92 (2024‑03/04), 32 (2023‑05) (N1).
- Concentración geográfica: Región 17 Metropolitanas 772,534 (24.3 %), 11 Hidalgo‑México 232,294, 7 Occidente 203,967, 6 Noreste 196,628 (D2).

### 3.5 Cuantía (R‑13)

- SICJ: nulos 36.5 % (1,137,684), ceros 3.8 %, positivos 59.7 %; mediana 30,566; p90 ≈ 993 K; p99 ≈ 39.5 M; máximo **1.41 billones** (exp. 1432/96, ¡probable error de captura!) (F1, F2). 999 expedientes ≥ 1 mil millones, 64 ≥ 10 mil millones, 2 ≥ 100 mil millones; 2,489 con monto entre 0 y 100 (M5).
- SJL: ceros 30 % (17,481), mediana 56,920, máximo 44.96 mil millones.
- Suma de montos (SICJ 9.36 billones) está dominada por outliers: **no usar sumas sin tratamiento**.

### 3.6 Suspensión y medios de impugnación

- `amparos`, `revisiones`, `quejas`: **0 en todas las filas** de ambos orígenes (F3) (en origen solo 324/186/300 expedientes). Indicador **inviable**.
- `tuvo_suspension`: SICJ 4,909 (casi todos en las Regiones 17, 90 y 3, que son las que tienen trámites enlazados); SJL 23,165 (39.8 %) (F5, M6): no comparables y subestimado en SICJ.

### 3.7 SJL

58,147 expedientes de 2020 (109) a 2026 (13,203), 56 nombres de sala distintos (la sala sí viene informada: "Primera Sala Regional en Veracruz", "Sala Regional en Chihuahua", …), sin ponencia vacía, 17,481 con cuantía 0, 41,048 con fecha de sentencia (M7, M8, C2). `cve_region = 99` / `cve_sala = 1` son constantes (D2/D3). Mapear `nombre_sala` a un catálogo canónico permitiría estadísticas por sala también para SJL.

### 3.8 `numero_oficio`

La vista de QA **no tiene** la columna (G2/G4/G5 fallaron por ese motivo, esperado). R‑11 queda sin medir (no es necesaria para el catálogo propuesto).

## 4. Qué se puede y qué no se puede calcular hoy

| Familia (ver [catálogo](../catalogo_estadisticos.md)) | Estado con la vista actual de QA | Motivo |
|---|---|---|
| A Ingreso y carga | ✅ **Viable** (SICJ + SJL) | `fec_ingreso` íntegra; usar año de `fec_ingreso`, no `ejercicio`; sala/región con tabla maestra de nombres |
| H2 Ley/materia | ⚠️ Con normalización | `trim`, códigos numéricos sin catálogo, región 32 |
| G Cuantía | ⚠️ Con tratamiento de outliers | R‑13 |
| J Calidad | ✅ Viable (y prioritario) | — |
| B Inventario/rezago | ❌ **No viable** | estado inválido (R‑20) |
| C Conclusión/productividad | ❌ No viable | estado y fecha de baja casi ausentes |
| D Duración | ❌ No viable (sesgo) | solo 2 % con fecha |
| E Sentido de sentencias | ❌ No viable (solo Región 5 + SJL no comparable) | R‑02/R‑18 |
| F Medios de impugnación | ❌ No viable | todo 0 |
| H1/H3, I | ❌ Autoridad vacía 88 % / ponencia con relleno y 17 % vacía | calidad de catálogo |

## 5. Consecuencia para el proyecto

1. **No iniciar el desarrollo de indicadores B‑F** hasta que se reconstruya la vista con las tablas vigentes (D‑09) y se repita este perfilado (se reutilizan los mismos scripts).
2. Mientras tanto, es viable avanzar con la **capa de datos limpia**, la **familia A (ingreso)**, **H2**, **J (calidad)** y el prototipo de tablero con datos reales de QA, dejando los indicadores restantes preparados con pruebas sobre datos sintéticos.
3. La reconstrucción cambiará cifras de forma drástica; los tableros deben mostrar la **fecha de corte** y la **versión de la vista** (columnas y tablas fuente).
