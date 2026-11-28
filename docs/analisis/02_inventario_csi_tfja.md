# 02 · Inventario de CSI-TFJA (documentación, programas, orquestación y ambientes)

Fuente: lectura directa de `CSI-TFJA/` (commit `90c94e0`) y dos lecturas delegadas de solo lectura (documentación y código). Tipo de evidencia: **[DOC]** dicho en documentos, **[COD]** verificado en código, **[INF]** inferencia por verificar.

## 1. Estructura del repositorio (150 archivos)

| Carpeta | Contenido | Relevancia para estadísticas |
|---|---|---|
| `etl/` | 15+ scripts Python de carga/refresh/replicación, SQL de la vista y DDL de tablas, `.bat/.sh`, reportes JSON | **Alta**: define cómo y cuándo se construye y refresca la vista |
| `archivos/archivos/` | App Flask del buscador (`app.py`, `motor.py`, `algoritmo.py`, `static/index.html`) | Media: muestra cómo se interpreta cada columna |
| `docs/` | ~60 documentos .md (arquitectura, informes de ejecución, auditorías, RCA, manuales, bitácora) | **Alta** |
| `tests/` | Pruebas unitarias y E2E del buscador | Baja (semántica de campos) |
| raíz | `.bat/.py` de arranque DEV/QA, `README.md`, `CONTINUIDAD_CSI_TFJA.md` | Baja |

## 2. Documentos de `CSI-TFJA/docs` agrupados por tema

| Tema | Documentos clave |
|---|---|
| **Vista materializada** | `arquitectura_vista_materializada_unificada.md`, `auditoria_indices_vista_materializada.md`, `homologacion_total_dev_qa_y_consumo_vista_enriquecida.md` |
| **Cargas y cifras de control** | `informe_ejecucion_carga_masiva_genm_expedientes.md` (18‑nov, 3,116,050), `informe_ejecucion_carga_masiva_blue_green_swap_dev.md` (24/25‑nov, 47.05 M de registros en 8 tablas), `informe_ejecucion_replicacion_dev_a_qa_multitabla.md`, `informe_ejecucion_extraccion_admr_usuarios_salas.md`, `replicacion_dev_a_qa_*.md` |
| **Arquitectura ETL** | `arquitectura_etl_sqlserver_postgres.md`, `arquitectura_etl_mongo_sjl_postgres.md`, `analisis_arquitectura_carga_masiva_*.md`, `analisis_actualizacion_nocturna_retrospectiva_multitabla.md` (propuesta, no implementada), `manual_extraccion_nocturna.md` |
| **Auditorías de datos** | `auditoria_informacion_sqlserver_postgres.md`, `auditoria_comparativa_tablas_dev_qa.md`, `verificacion_existencia_tablas_catalogos.md`, `reporte_introspeccion_mongo_sjl.md` |
| **Incidentes** | `analisis_causa_raiz_incidente_sjl_upsert.md` |
| **Buscador/alertas** | `analisis_*busqueda_oficio*.md`, `analisis_alerta_posible_duplicidad_acto_impugnado.md`, `evaluacion_tecnica_observaciones_dg.md`, `analisis_motor_busqueda_indices_cluster_elastic.md` |
| **Entornos/capacidad** | `arquitectura_multientorno_dev_qa.md`, `configuracion_ambiente_dev_*.md`, `optimizacion_postgres_qa_1m.md`, `analisis_capacidad_dimensionamiento_optimo.md` |
| **Pruebas / gobierno** | `diseno_pruebas_*`, `informe_ejecucion_pruebas_*`, `matriz_procesos_y_estandares_ingenieria.md`, `inventario_tecnico_integral.md`, `BITACORA.md` |

## 3. Programas relevantes

### 3.1 ETL (`etl/`)

| Programa | Qué hace | Lee → escribe | Efecto sobre la vista |
|---|---|---|---|
| `carga_masiva_genm_expedientes.py` | Recarga completa de `genm_expedientes` (55 col + `idgenmexp`) con tabla sombra, `COPY` y `RENAME` atómico | 52 BDs SQL Server → Postgres | `--refrescar-vista` hace `REFRESH` plano. **[INF]** Tras el swap la vista sigue ligada por OID a la tabla renombrada; un REFRESH puede leer la tabla vieja y un `DROP … CASCADE` posterior la elimina |
| `carga_masiva_multitablas.py` | Lo mismo para 8 tablas (`genm_expedientes`, `genm_exp_vivos`, `gend_exp_vivos`, `genm_exp_tramites`, `genm_exp_acumulado`, `admr_usuarios_salas`, `cprm_sentencias`, `cprm_acuerdos`) | SQL Server → Postgres; aplica `sql/crear_tablas_multitablas_csiexp.sql` | Con `--refrescar-vista` ejecuta el SQL **v2 vigente** (única vía que produce la vista de 38 col) |
| `extractor_mongo_nocturno.py` | Carga SJL (`SJL.vw_T1`) a `genm_expedientes_sjl` con upsert por `id_mongo` | Mongo → Postgres | **Hace `DROP … CASCADE` y recrea la vista v1 (28 col) `WITH NO DATA`, luego `REFRESH`**: pierde columnas enriquecidas e índices (R‑03). Fija `cve_region=99`, `cve_sala=1` y convierte fechas numéricas con `fromtimestamp` |
| `extractor_nocturno.py` | Incremental SQL Server (ventana móvil 7 días por `fec_ingreso`) | SQL Server → `public.expedientes` por defecto | **[COD]** roto/obsoleto (ver R‑10): tabla destino distinta, 9 vs 13 columnas, `INSERT` sin `ON CONFLICT` |
| `orquestador_nocturno.py` | Encadena etapa 1 (SQL Server) y etapa 2 (Mongo) | — | Un fallo de etapa solo se registra como advertencia |
| `carga_diaria.py` | Cron 02:00: `REFRESH` (intenta `CONCURRENTLY`, cae a plano) y reconstruye caché del buscador | Postgres → joblib | No hay índice único ⇒ `CONCURRENTLY` siempre falla |
| `actualizar_vista_materializada.py` | `DROP/CREATE` de la vista v1 `WITH NO DATA` + `REFRESH` | Postgres | Obsoleto; revierte a v1 |
| `replicar_dev_a_qa_multitabla.py` | Copia DEV→QA con `COPY BINARY` + swap; recrea la vista y otorga permisos a `usrcsireportes` | DEV `:5432` → QA `:5436` | No copia `genm_expedientes_sjl` ni catálogos (`TABLAS_ORDEN`, líneas 55‑64) |
| `refrescar_matvw_qa.py`, `auditar_indices_matvw.py`, `verificar_cifras_control_dev_vs_qa.py` | Utilidades de refresh/auditoría/cifras de control | Solo lectura (excepto refresh) | Buenos puntos de partida para cifras de control |
| `extraer_admr_usuarios_salas.py` | Consolida usuarios por sala | SQL Server → `admr_usuarios_salas` | No alimenta la vista |
| `descubrir_*.py`, `contar_mongo.py`, `probar_conexion_qa.py` | Diagnóstico | — | — |
| `sql/recrear_vista_materializada_enriquecida.sql` | **Definición vigente** (v2, 38 col, 14 índices, ninguno único) | — | Ver [03](03_diccionario_vista_matvw.md) |

### 3.2 Aplicación (`archivos/archivos/`)

| Programa | Qué hace | Aporte para estadísticas |
|---|---|---|
| `motor.py` | Lee la vista completa a memoria (castea todo a texto, `COALESCE` a `''`/`'0'`), indexa TF‑IDF, deduplica resultados **por `num_expediente`** | Muestra cómo la app "limpia" columnas; la caché `.joblib` puede pesar ~7 GB — **no es patrón para analítica** |
| `algoritmo.py` | Normalización fonética, identificadores y scoring de similitud; copia literal de un notebook que no está en el repo | Lógica de oficios/identificadores más estricta que la regex de la vista |
| `app.py` | Flask: `/api/buscar`, `/api/exportar` (CSV), `/api/exportar_excel` | Referencia de campos exportados |

## 4. Orquestación real (según el código)

1. **Nocturno (A):** `orquestador_nocturno.py` → etapa SQL Server (incremental, 7 días) → etapa Mongo (recrea y refresca la vista).
2. **Cron (B):** `carga_diaria.py --env prod` → `REFRESH` + caché del buscador (no encadenado con A).
3. **Manual (C):** `carga_masiva_multitablas.py --refrescar-vista` → única vía que genera la vista v2 completa.
4. **Replicación DEV→QA:** manual.

No hay evidencia documentada de una tarea programada efectivamente activa en producción **[DOC]**.

## 5. Ambientes

| Ambiente | Datos | Fuente |
|---|---|---|
| **DEV** | PostgreSQL local Windows `127.0.0.1:5432`, BD `dbcsiexp`, esquema `csiexp`; web `:8050`; datos en `C:/VLP/PostgreSQL/18/data` | `homologacion_*`, `replicacion_dev_a_qa_postgres.md` |
| **QA** | VM GCP `postgres-csi-qa` (n2‑standard‑2, 8 GB), PostgreSQL 18.6, túnel IAP a `127.0.0.1:5436`, rol de lectura `usrcsireportes`; web `:8060` | `informe_ejecucion_replicacion_dev_a_qa_multitabla.md` |
| **PROD** | VM GCP con la app web; **BD/puerto/usuario de PostgreSQL PROD no documentados** | `CONTINUIDAD_CSI_TFJA.md` |
| **QA (medido 2026‑11‑28)** | Accesible por túnel `127.0.0.1:5436`; PostgreSQL 18.6 (Ubuntu), BD `dbcsiexp` de 38 GB; la vista tiene 3,175,417 filas y 37 columnas, y está **enlazada a tablas `*_backup_anterior`** (R‑18) | sondeo y perfilado propios (E‑012…E‑020) |
| **DEV local (esta máquina)** | PostgreSQL 18.6 en `127.0.0.1:5432` con `dbcsiexp` **vacía** (E‑005); no sirve para medir | sondeo propio |

## 6. Patrones reutilizables y a evitar

**Reutilizar:** sustitución `${VAR:-default}` en YAML por ambiente; `connect_timeout` y `keepalives`; `SET work_mem` por sesión; lectura por bloques con `fetchmany`; verificación de columnas vía `pg_attribute` para tolerar versiones de la vista; scripts de cifras de control.

**No copiar:** contraseñas por defecto en código/documentos; castear todo a texto y rellenar `''`/`'0'`; confiar en `num_expediente` como identificador; `DROP … CASCADE` como mecanismo de refresco; cargar 3.17 M de filas completas a memoria para analizar; cuatro parsers distintos de `${VAR:-default}`.
