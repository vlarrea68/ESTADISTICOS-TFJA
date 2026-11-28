# Plan de trabajo — ESTADISTICOS-TFJA

**Versión:** 1.1 · **Fecha:** 2026-11-28 · **Estado:** F0 y F1 ejecutadas sobre QA; el perfilado reveló que la vista de QA está enlazada a tablas de respaldo (R‑18). Se puede avanzar ya con la capa de datos y los indicadores de ingreso, calidad, cuantía y ley/materia (Entrega 1); los demás indicadores esperan la reconstrucción de la vista (D‑09). Pendiente de aprobación del usuario.

**Objetivo.** Obtener y presentar estadísticos del TFJA a partir **exclusivamente** de la vista materializada `csiexp.matvw_expedientes_todos`, con trazabilidad completa, calidad verificable y sin modificar CSI‑TFJA ni la BD de origen.

**Insumos:** [Resumen ejecutivo](analisis/01_resumen_ejecutivo.md) · [Diccionario](analisis/03_diccionario_vista_matvw.md) · [Riesgos](analisis/04_calidad_y_riesgos.md) · [**Informe de perfilado QA**](analisis/06_informe_perfilado_qa.md) · [Catálogo de estadísticos](catalogo_estadisticos.md).

## 1. Principios

1. **Solo lectura** sobre CSI‑TFJA y la BD (sesiones `READ ONLY`, rol `usrcsireportes` recomendado).
2. **Vista como fuente única**; no se unen tablas base (si se necesitara otra fuente, decisión explícita y registrada).
3. **Reproducibilidad:** cada resultado procede de un *snapshot* con fecha de corte, conteo, huella y versión de definiciones.
4. **Calidad visible:** la cobertura y las advertencias viajan con cada indicador.
5. **Privacidad:** solo agregados; supresión de celdas pequeñas.
6. **Trazabilidad:** bitácora, README y decisiones (D‑xx) siempre actualizados.

## 2. Arquitectura objetivo

```
 PostgreSQL (vista matvw_expedientes_todos)           ← solo lectura, fuera de horario 22:00‑05:00
        │  extracción por bloques (psycopg, READ ONLY, statement_timeout)
        ▼
 Snapshot crudo  data/snapshots/AAAA-MM-DD/  (Parquet + manifiesto.json: filas, columnas, huella, corte)
        │  validación de esquema (¿v2/38 col?) + reconciliación de conteos
        ▼
 Capa limpia (DuckDB/Parquet)  tipos correctos · estado_base · vía/sala normalizadas · clave de entidad
        │  banderas de calidad (duplicado, fecha inválida, cobertura) + tabla de rechazos
        ▼
 Motor de estadísticos (SQL/DuckDB + pandas)  → resultados tidy versionados (Parquet/CSV) + metadatos
        ▼
 Presentación: tablero interactivo + reportes exportables (Excel/PDF) + tablero de calidad
```

**Opciones consideradas para la capa de cálculo**

| Opción | Ventajas | Inconvenientes | Decisión |
|---|---|---|---|
| **A. Consultar la vista en vivo** | Sin copias | Carga sobre BD operativa; vista sin índices por sala/año/estado; refresh bloquea; resultados no reproducibles | Solo para el perfilado |
| **B. Snapshot Parquet + DuckDB** | Reproducible, rápido, sin carga en BD, auditable por corte | Requiere almacenamiento local (~1‑2 GB sin texto largo) y proceso de extracción | **Recomendada** |
| **C. Tablas de agregados en la BD** | Servir directo a otras apps | Requiere escribir en la BD (hoy **no autorizado**) | Opción futura (D‑07) |

**Stack propuesto:** Python 3.12/3.13 LTS fijado (el equipo hoy tiene 3.15.2, versión muy reciente; verificar compatibilidad de librerías), `psycopg` 3, DuckDB + PyArrow/Parquet, pandas o polars, `lifelines` (supervivencia, F4), `pytest`, `ruff`; presentación a decidir (D‑04): Streamlit/Dash/Panel o HTML estático generado + Excel (`openpyxl`).

## 3. Fases, entregables y criterios de aceptación

| Fase | Objetivo | Entregables | Criterio de aceptación | Esfuerzo* | Dependencias |
|---|---|---|---|---|---|
| **F0 · Arranque y acceso** ✅ | Resolver acceso a una instancia con la vista y definir el corte | Túnel a QA `:5436` operativo (2026‑11‑28); `00_sondeo.py` exitoso. **Pendiente:** credencial de solo lectura dedicada (`usrcsireportes`: la contraseña de ejemplo falló; el perfilado usó `usrcsiexp` solo en sesión `READ ONLY`) | Sondeo con la vista y filas > 0 (cumplido) | hecho | D‑01 |
| **F1 · Perfilado y validación** ✅ (QA) | Medir la calidad real y cerrar R‑01…R‑09 | 42 + 23 consultas ejecutadas; diagnóstico de enlaces y cobertura potencial; informe [`06_informe_perfilado_qa.md`](analisis/06_informe_perfilado_qa.md); riesgos R‑18…R‑22 añadidos | Cada riesgo con cifra y decisión (cumplido para QA) | hecho | F0 |
| **F1b · Reconstrucción de la vista y re‑perfilado** | Obtener una vista sobre las tablas vigentes y repetir la medición | Recomendación formal al equipo CSI‑TFJA (§9); tras la reconstrucción: ejecutar `10_`, `11_`, `22_` y actualizar el informe 06 (v2) y el semáforo del catálogo | Vista sin referencias a `*_backup*`; cobertura de `sentido_sentencia` ≥ umbral D‑05; estado coherente con `cve_MB` | 0.5 d + espera de terceros | **D‑09** |
| **F2 · Definiciones y glosario** | Acordar significados con el área jurídica | Glosario operativo (en trámite/concluido/sentencia/duración/suspensión/cuantía), tablas de homologación (`referencias/`: salas, vía, estado, ley/materia, autoridades), umbrales (cobertura, k), versión 1.0 firmada | Decisiones D‑02, D‑03, D‑05, D‑06 resueltas y registradas | 3‑5 d (depende de revisión externa) | F1 |
| **F3 · Capa de datos** | Snapshot reproducible y capa limpia | `src/extraccion` (snapshot + manifiesto), `src/limpieza` (tipos, banderas, rechazos), pruebas de esquema y conteos, comando único `make snapshot` | Reconciliación: filas del snapshot = `count(*)` de la vista en el corte; 0 columnas perdidas; rechazos cuantificados | 4‑6 d | F1, F2 |
| **F4 · Motor de estadísticos** | **Entrega 1 (ya viable):** familias A (ingreso), G (cuantía con tratamiento), H2 (ley/materia), J (calidad). **Entrega 2 (tras F1b):** B, C, D, E, F2 | `src/estadisticos/*.py` + SQL, resultados tidy con metadatos (universo, corte, cobertura, versión de definiciones y de la vista); pruebas unitarias con dataset sintético y valores esperados calculados a mano | Pruebas verdes; reproducción de ≥3 cifras con consulta independiente en la vista; documentación de fórmula por indicador | Entrega 1: 4‑6 d; Entrega 2: 4‑6 d | F3 (E1), F1b (E2) |
| **F5 · Presentación** | Tablero y reportes | Tablero (resumen ejecutivo, ingreso, inventario, productividad, duración, sentencias, cuantía, calidad), exportación Excel/PDF, guía de estilo y accesibilidad (aplicar skill `dataviz`) | Revisión de usabilidad con 2‑3 usuarios; todo gráfico muestra corte y cobertura; contraste y etiquetas verificados | 5‑8 d | F4, D‑04 |
| **F6 · Validación y UAT** | Conciliar con el área usuaria | Casos de prueba de aceptación, conciliación con cifras oficiales conocidas, ajustes, manual de usuario y de mantenimiento | Aprobación escrita de los indicadores P1; lista de diferencias explicadas | 3‑5 d | F5 |
| **F7 · Operación** | Refresco y gobierno | Calendario de cortes, tabla de control de snapshots, monitoreo de esquema (alerta si la vista vuelve a v1), control de cambios, respaldo, revisión de seguridad/datos personales | Corte periódico automatizado y ejecutado 2 veces sin intervención | 2‑4 d | F6, D‑01 |
| **F8 · P2/P3 (opcional)** | Familias restantes (D2 supervivencia, F, G, H1/H3, I) | Indicadores y tablero ampliado | Igual criterio que F4/F6 | 6‑10 d | F7 |

\* Estimación de orden de magnitud en jornadas de un analista/ingeniero de datos, **sin** contar tiempos de espera de terceros; se reafirmará al cerrar F1.

## 4. Resultado de F1 y lista de re‑verificación

Resultado completo en el [informe 06](analisis/06_informe_perfilado_qa.md). Resumen: R‑01 acotado; **R‑02, R‑18 y R‑20 críticos**; R‑19, R‑21 medidos; R‑11 no medible (no existe `numero_oficio`).

Lista de re‑verificación tras F1b (mismos scripts):

1. `00_sondeo.py` y `21_definicion_vista.py`: la definición no debe contener `_backup`.
2. A1/A3: filas ≈ `genm_expedientes` vigente (3,117,612) + SJL; columnas = SQL v2 (38).
3. G3, E3, E5: cobertura de sentencias/acuerdos por región (esperado ≈ 82 % / 97 %).
4. E1, E2, L1‑L3: estado concluido ≈ 98 %; sin contradicciones con sentencia.
5. B1‑B5, K4, K5: unicidad y contaminación por homónimos tras los JOIN por `num_expediente`.
6. F3, F4, L5: contadores y duración (la duración dejará de tener sesgo solo si `fecha_sentencia` se puebla).

## 5. Decisiones pendientes

| ID | Decisión | Opciones / recomendación | Responsable | Necesaria en |
|---|---|---|---|---|
| D‑01 | **Credencial de acceso** | Crear/entregar contraseña de **solo lectura** para `usrcsireportes` (la de ejemplo no funciona) y rotar las credenciales expuestas. El perfilado actual usó `usrcsiexp` (superusuario) en sesiones `READ ONLY` | Usuario / DBA | F0 (parcial) |
| D‑02 | Audiencia y prioridades del catálogo | Confirmar familias P1 y usuarios (Dirección General, Pleno, salas, transparencia) | Usuario / áreas | F2 |
| D‑03 | Glosario jurídico | definiciones de concluido, sentencia, suspensión, cuantía indeterminada, mapeo de `FINALIZADO` en SJL | Área jurídica | F2 |
| D‑04 | Formato de presentación | tablero web (Streamlit/Dash) vs reportes estáticos Excel/PDF vs ambos. Recomendado: **tablero + Excel** | Usuario | F5 |
| D‑05 | Umbral de cobertura para publicar indicadores dependientes de sentencias/acuerdos | propuesta ≥ 90 % de concluidos con `num_sentencia`, o publicar por sala con aviso | Usuario / jurídico | F2 |
| D‑06 | Privacidad | k mínimo de celda (propuesta 5); política sobre ranking de litigantes y ponencias | Transparencia / datos personales | F2 |
| D‑07 | ¿Se permitirá, en el futuro, crear objetos propios en la BD (tablas de agregados, índices, esquema `estadisticos`)? | Hoy **no**. Recomendado mantener el snapshot local | Usuario / DBA | F7 |
| D‑08 | Versión de Python y entorno de despliegue | fijar 3.12/3.13 LTS | Usuario | F3 |
| D‑09 | **Reconstrucción de la vista** | (a) solicitar al equipo CSI‑TFJA recrear la vista sobre las tablas vigentes (borrador en §9); (b) indicar otra instancia ya reconstruida (DEV/PROD); (c) autorizar, de forma excepcional y documentada, leer tablas base como fuente interina. Recomendado: **(a)** y avanzar con la Entrega 1 | Usuario / equipo CSI‑TFJA | **F1b** |

## 6. Riesgos del proyecto

| Riesgo | Prob. | Impacto | Respuesta |
|---|:-:|:-:|---|
| Vista de QA enlazada a respaldos (R‑18) y estado inválido (R‑20) | **Materializado** | Alto | D‑09; Entrega 1 con indicadores válidos; semáforo del catálogo; validar la definición antes de cada snapshot |
| Reconstrucción cambia las cifras de forma drástica (p. ej. concluidos 2.4 % → ≈ 98 %) | Alta | Medio | Mostrar versión de la vista y fecha de corte; no publicar series mezcladas |
| Duplicados/ambigüedad de clave (R‑01) | Media | Alto | Perfilado temprano; banderas; reportar con/sin ambiguos; escalar al dueño de la vista |
| Cobertura parcial de enriquecidas (R‑02) | **Materializado** (solo Región 5) | Alto | Resuelve D‑09; mientras tanto, indicadores bloqueados; publicar cobertura por sala |
| Vista revertida a v1 por ETL nocturno (R‑03) | Media | Medio | Validación de esquema pre‑extracción; extraer tras la ventana nocturna |
| Cambio de definiciones durante el proyecto | Media | Medio | Versionado de glosario; pruebas con valores esperados |
| Fuga de datos personales | Baja | Alto | Solo agregados; k mínimo; revisión previa a publicar |
| Dependencia de credenciales compartidas (R‑15) | Alta | Medio | Rol de solo lectura, variables de entorno, sin secretos en el repo |

## 7. Estructura propuesta del repositorio

```
ESTADISTICOS-TFJA/
├── README.md                      índice y estado
├── docs/
│   ├── BITACORA.md                registro cronológico
│   ├── PLAN_DE_TRABAJO.md         este documento
│   ├── catalogo_estadisticos.md
│   └── analisis/01…05_*.md        análisis de CSI-TFJA
├── scripts/                       db.py (solo lectura) y análisis/ (sondeo y perfilado)
├── src/                           (F3+) extraccion/ limpieza/ estadisticos/ presentacion/
├── referencias/                   (F2) homologaciones versionadas
├── tests/                         (F3+) pruebas con dataset sintético
├── data/                          (F3+, ignorado por git) snapshots
└── outputs/                       resultados del perfilado y de los estadísticos
```

## 8. Próximos pasos inmediatos

1. Usuario: decidir **D‑09** (reconstrucción de la vista) y **D‑01** (credencial de solo lectura); confirmar D‑02/D‑04.
2. Iniciar **F2** (definiciones/glosario, tablas de homologación de salas, ley/materia, vía) y **F3** (snapshot y capa limpia) con los datos actuales de QA.
3. Entregar **Entrega 1** (A, G, H2, J) con tablero preliminar y pruebas.
4. Tras la reconstrucción: **F1b** y **Entrega 2**.

## 9. Recomendación formal para el equipo de CSI‑TFJA (borrador para D‑09)

*Este proyecto no modifica la BD; lo siguiente se entrega como recomendación.*

1. **Hallazgo:** `csiexp.matvw_expedientes_todos` (QA) se define sobre `genm_expedientes_backup_anterior`, `genm_exp_vivos_backup_anterior`, `genm_exp_tramites_backup_anterior`, `cprm_sentencias_backup_anterior`, `cprm_acuerdos_backup_anterior` y `genm_exp_acumulado_backup_anterior` (ver `outputs/perfilado_qa/definicion_vista_qa.sql`). Causa: el *swap* por `RENAME` deja la vista ligada a los objetos renombrados.
2. **Acción:** `DROP` y `CREATE` de la vista con `etl/sql/recrear_vista_materializada_enriquecida.sql` (nombres vigentes), seguido de `GRANT SELECT` al rol de lectura y `ANALYZE`.
3. **Prevención:** (a) recrear la vista siempre después de un swap o hacer el swap sobre tablas ya referenciadas por la vista con `TRUNCATE`/carga en lugar de `RENAME`; (b) agregar prueba automática que falle si `pg_matviews.definition ~ '_backup'`; (c) `UNIQUE INDEX` sobre `(origen_sistema, cve_region, cve_sala, num_expediente, ejercicio)` para permitir `REFRESH … CONCURRENTLY`; (d) unir por clave completa (región/sala o `idgenmexp`), no solo `num_expediente` (11,948 grupos de homónimos entre salas); (e) tabla de control con fecha/alcance de cada refresco; (f) evitar que `extractor_mongo_nocturno.py` recree la v1.
4. **Calidad de origen a corregir (independiente de la vista):** `ejercicio` inválido (177,905 filas), catálogos de región/sala/ley/materia incompletos, relleno de espacios CHAR, `genm_exp_vivos` con solo 324/186/300 expedientes con amparo/revisión/queja, `tuvo_condena` con valores 0‑3 sin catálogo, SJL sin estado de trámite.
