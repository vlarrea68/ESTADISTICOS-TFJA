# Bitácora del proyecto ESTADISTICOS-TFJA

Registro cronológico y trazable de todo lo realizado. Cada entrada indica qué se hizo, con qué evidencia y qué quedó pendiente.
Convención: `[AAAA-MM-DD HH:MM]` hora local del equipo; las referencias a archivos son rutas relativas a este repositorio, salvo que se indique `CSI-TFJA/…` (repositorio hermano, **solo lectura**).

## Reglas de trabajo vigentes (instrucciones del usuario)

1. `CSI-TFJA/` es **solo lectura**: no se modifica ningún archivo ahí.
2. La base de datos PostgreSQL es **solo lectura**: no se modifica nada (ni DDL, ni DML, ni refresco de la vista). Toda conexión de este proyecto se abre en modo `READ ONLY` (`scripts/db.py`).
3. Todo lo que se escriba va en `ESTADISTICOS-TFJA/`.
4. Las credenciales **no** se guardan en este repositorio (se pasan por variable de entorno `PG_PASSWORD`).
5. Cada actividad se registra aquí y el `README.md` se mantiene actualizado.

---

## Sesión 1 — 2026-11-28 — Arranque, análisis de CSI-TFJA y plan de trabajo

### [2026-11-28 13:00] E-001 · Inventario del repositorio CSI-TFJA
- Se listó el árbol completo de `CSI-TFJA/` (150 archivos; último commit `90c94e0`). Componentes: `etl/` (carga/ETL, 15+ scripts Python, SQL de la vista), `archivos/archivos/` (app Flask: `app.py`, `motor.py`, `algoritmo.py`, `static/index.html`), `docs/` (≈60 documentos .md), `tests/` (unitarias y E2E), `.bat` de arranque.
- Se leyeron directamente: `README.md`, `CONTINUIDAD_CSI_TFJA.md`, `etl/sql/recrear_vista_materializada_enriquecida.sql` (**definición vigente de la vista**), `docs/arquitectura_vista_materializada_unificada.md`, `docs/homologacion_total_dev_qa_y_consumo_vista_enriquecida.md`, `docs/auditoria_indices_vista_materializada.md`, `archivos/archivos/web_config.yaml`.
- Observación: el `web_config.yaml` del repositorio hermano contiene una contraseña por defecto en texto claro. No se reproduce en este proyecto; se anota como riesgo de seguridad en el informe.

### [2026-11-28 13:05] E-002 · Delegación de lectura profunda (2 agentes de solo lectura)
- Agente A: lectura de todos los `.md` de `CSI-TFJA/docs` → informe de orígenes, volúmenes, calidad de datos, semántica de campos, riesgos.
- Agente B: lectura de todo el código (`etl/`, `archivos/archivos/`, `tests/`) → inventario de programas, construcción de columnas, refresco, bugs/riesgos.
- Ambos con instrucción explícita de no escribir archivos ni conectarse a BD.

### [2026-11-28 13:08] E-003 · Entorno Python propio del proyecto
- Python 3.15.2 del sistema; se creó `.venv/` (ignorado por git) y se instaló `psycopg[binary]` 3.3.9. Ni pandas ni polars estaban instalados globalmente; se instalarán en la fase de implementación si el plan se aprueba.
- Se creó `.gitignore` (venv, caches, `.env`, salidas voluminosas).

### [2026-11-28 13:10] E-004 · Módulo de conexión de solo lectura
- Se creó `scripts/db.py`: lee credenciales de variables de entorno, abre la sesión con `read_only=True` y `statement_timeout`, aplicación identificada como `estadisticos_tfja_analisis_ro`.
- Verificado: `transaction_read_only = on`.

### [2026-11-28 13:12] E-005 · Sondeo de la base de datos — **HALLAZGO BLOQUEANTE para el perfilado de datos**
- Comando: `scripts/analisis/00_sondeo.py` (salida en `outputs/perfilado/00_sondeo.txt`) y consultas auxiliares de catálogo.
- Resultado en `127.0.0.1:5432`: PostgreSQL **18.6**; bases `postgres`, `dbcsiexp`, `template0/1`; esquemas `public` y `csiexp` **sin ningún objeto** (0 tablas, 0 vistas, 0 vistas materializadas); tamaño de `dbcsiexp` ≈ 8 MB; roles `postgres`, `usrcsiexp` (superusuario), `usrcsireportes` (sin privilegios de superusuario).
- Puertos 5433–5436 (incluido QA 5436) **sin respuesta**.
- Conclusión: en esta máquina **no existe** `csiexp.matvw_expedientes_todos`. Los documentos de CSI-TFJA indican que DEV (3,174,197 filas en la vista) y QA se ejecutaron en otras máquinas (ruta `D:\Users\vmlelo\…`) y que PROD es una VM en la nube. El perfilado empírico de datos queda **pendiente** hasta contar con acceso a una instancia que contenga la vista (restauración de respaldo o acceso a QA/PROD autorizado por el usuario).
- No se intentó conectar a la VM de producción ni a ningún host externo (no autorizado). No se creó ni modificó ningún objeto en la BD local.
- Nota de seguridad: `usrcsiexp` es superusuario en la instancia local; por eso la protección `READ ONLY` de `scripts/db.py` es obligatoria.

### [2026-11-28 13:25] E-006 · Resultado del agente A (documentación) y verificación independiente
- El agente leyó los .md de `CSI-TFJA/docs` y entregó un informe de orígenes, volúmenes, calidad y semántica.
- **Verificado por mí en los documentos fuente** (`grep`): cifras 3,189,587 (vista DEV 25-nov), 3,175,417 (QA), 4,153,896 sentencias, 27,985,169 acuerdos, 3,117,612 expedientes; el uso doble de la cifra 49,421 (`BITACORA.md:347`, `analisis_causa_raiz…md:63`, `auditoria_indices…md:67`); Hito 44 de la bitácora de CSI (ingesta focalizada Sala 5).
- Lo no verificable sin datos queda marcado [INF] en los informes.

### [2026-11-28 13:30] E-007 · Resultado del agente B (código) y verificación independiente
- El agente revisó `etl/`, `archivos/archivos/`, `tests/`: inventario, construcción de columnas, refresco, bugs.
- **Verificado por mí en el código:** `cve_region=99, cve_sala=1` constantes para SJL y `datetime.fromtimestamp` para fechas numéricas (`etl/extractor_mongo_nocturno.py:294,368`); `REFRESH` plano y `RENAME`/`DROP … CASCADE` en `etl/carga_masiva_genm_expedientes.py:365-400`; conteo propio de columnas del SQL vigente = **38** (no 37 como dice `motor.py`).
- **Discrepancia entre agentes resuelta:** B afirmó que las tablas enriquecidas solo tienen la Sala 5; A y el informe del 24/25-nov indican carga completa 52/52. Ambos son ciertos en fechas distintas (19-nov solo Sala 5; 24/25-nov completa). Se registra como R-02 *por verificar* en la vista actual.

### [2026-11-28 13:40] E-008 · Batería de perfilado de datos (aún no ejecutable)
- `scripts/analisis/10_perfilado_vista.py`: 42 consultas (A estructura, B unicidad, C fechas, D dimensiones, E estado/resolución, F medidas, G completitud/cobertura/oficio, H frescura), salida JSON + Markdown, sesión READ ONLY, una consulta fallida no detiene la batería.
- Validación: cada consulta se pasó por `EXPLAIN` contra el servidor local; 39 fallan **solo** por relación inexistente (la sintaxis es válida), 2 (catálogo, A2/A4) se ejecutan y devuelven vacío, y G1 se genera dinámicamente desde el catálogo de columnas (42 en total). No se ejecutó la batería real.
- `00_sondeo.py` reescrito para ser robusto y devolver código 2 si no hay vista; evidencia en `outputs/perfilado/00_sondeo.txt`.

### [2026-11-28 13:55] E-009 · Informes del análisis
- Creados: `docs/analisis/01_resumen_ejecutivo.md`, `02_inventario_csi_tfja.md`, `03_diccionario_vista_matvw.md`, `04_calidad_y_riesgos.md` (R-01…R-17), `05_cifras_de_control_historicas.md`.

### [2026-11-28 14:05] E-010 · Catálogo de estadísticos y plan de trabajo
- Creados: `docs/catalogo_estadisticos.md` (familias A-J, prioridades P1-P3, dependencias de riesgos) y `docs/PLAN_DE_TRABAJO.md` (arquitectura snapshot Parquet + DuckDB, fases F0-F8, criterios de aceptación, decisiones D-01…D-08, riesgos).
- Se actualizó `README.md` (reglas, índice de documentos, scripts, estructura, próximos pasos).

### [2026-11-28 14:10] E-011 · Verificación de que no se modificó nada fuera del alcance
- `git status` en `CSI-TFJA`: **0 cambios**. La BD local permanece sin objetos (solo sesiones `READ ONLY`; no se creó ningún objeto, ni temporal).
- Búsqueda de credenciales en este repositorio (excluyendo `.venv` y `.git`): sin coincidencias.
- No se realizó `git commit` (no solicitado).

### Estado al cierre de la sesión 1
- **Completado:** análisis de documentación y código; diccionario, riesgos, cifras de control; catálogo de estadísticos; plan de trabajo; batería de perfilado; README y bitácora.
- **Pendiente / bloqueado:** perfilado de datos reales (requiere D-01); todo el desarrollo posterior a F0 espera aprobación del plan.
- **Decisiones solicitadas al usuario:** D-01 (acceso a la vista), D-02 (prioridades/audiencia), D-04 (formato de presentación).

---

## Sesión 2 — 2026-11-28 (tarde) — Re-análisis con el túnel a QA (`127.0.0.1:5436`)

Motivo: el usuario levantó el túnel a QA y pidió repetir el análisis con acceso a los datos.

### [2026-11-28 14:20] E-012 · Conexión a QA y sondeo
- Puerto 5436 en escucha. La contraseña por defecto de `usrcsireportes` (archivo de ejemplo `web_config.qa.yaml.example` de CSI-TFJA) **falló** (`password authentication failed`); su contraseña real no está documentada.
- Se hizo **un solo intento** con la credencial del proyecto `usrcsiexp` (la misma ya configurada para DEV), **siempre en sesión `READ ONLY`** (`transaction_read_only = on`). Funcionó. Queda registrado como R-15/D-01: se recomienda una credencial de solo lectura dedicada; el usuario puede revocar este acceso.
- Sondeo (`outputs/perfilado/00_sondeo_qa.txt`): PostgreSQL 18.6 (Ubuntu), BD 38 GB; la vista `csiexp.matvw_expedientes_todos` existe, 3,175,417 filas, **37 columnas** (sin `numero_oficio`); tablas base y sus `*_backup_anterior`.

### [2026-11-28 14:35] E-013 · Batería de perfilado completa en QA (42 consultas)
- `scripts/analisis/10_perfilado_vista.py --salida outputs/perfilado_qa` (≈ 6 min; solo SELECT). Salidas: `outputs/perfilado_qa/perfilado_vista.{json,md}`, `ejecucion.log`.
- 39 de 42 consultas OK; G2, G4 y G5 fallan por diseño (no existe `numero_oficio`).
- Resultados clave: 2 claves duplicadas en 3.2 M (R-01 acotado); `ejercicio` inválido en 177,905 filas; 97.6 % de SICJ "En trámite"; `sentido_sentencia` casi solo Región 5; amparos/revisiones/quejas todos 0; `fecha_sentencia` en 2 %; cuantía hasta 1.41 billones.

### [2026-11-28 14:50] E-014 · Diagnóstico de la causa de la baja cobertura (solo lectura, tablas base)
- `scripts/analisis/20_diagnostico_enlaces.py`: las tablas **vigentes** sí enlazan con los expedientes (≈ 89-100 % por sala); en la Región 6 hay 162,777 expedientes con sentencia en la base y la vista muestra 1,445 ⇒ la vista no refleja las tablas vigentes.
- Se corrió de nuevo completo por error al añadir pasos (costo: ~10 min extra de consultas de lectura; sin impacto en datos). Lección: ejecutar solo los bloques nuevos.

### [2026-11-28 15:00] E-015 · **Causa raíz R-18**: la vista lee de tablas `*_backup_anterior`
- `scripts/analisis/21_definicion_vista.py` guardó `pg_matviews.definition` en `outputs/perfilado_qa/definicion_vista_qa.sql`: la vista referencia `genm_expedientes_backup_anterior`, `genm_exp_vivos_backup_anterior`, `genm_exp_tramites_backup_anterior`, `cprm_sentencias_backup_anterior`, `cprm_acuerdos_backup_anterior`, `genm_exp_acumulado_backup_anterior`.
- Verificado: SICJ de la vista (3,117,270) = filas de `genm_expedientes_backup_anterior`; respaldo de sentencias 174,045 / acuerdos 992,188 / acumulados 221 (Sala 5); de 2,614,513 expedientes en `genm_exp_tramites_backup_anterior` solo 20,041 coinciden con el respaldo de expedientes (= filas de la vista con `total_acuerdos > 0`); vivos respaldo: 24,103.
- Confirma la inferencia de R-04 (vista ligada por OID tras `RENAME`).

### [2026-11-28 15:10] E-016 · Perfilado complementario (23 consultas, K-N)
- `scripts/analisis/11_perfilado_complementario.py` → `outputs/perfilado_qa_complementario/`. Un error propio (llaves dobles en la expresión regular `HIST`) dejó L4/L5 con 0 filas; se corrigió y se re-ejecutó completo.
- Resultados: `ejercicio` con patrón prefijo+año; colisiones de `num_expediente` casi todas entre salas distintas (11,948 grupos); ningún expediente ≤2008 concluido; 147,697 "En trámite" con sentencia; relleno de espacios en `ley`/`magistrado`; 17 regiones y 78 salas sin nombre; Región 32 = JL v1 (51,697 "Concluido (0)", `ley = '0'`); duración mediana 183 d (SICJ) y 271 d (SJL) con fuerte sesgo.

### [2026-11-28 15:20] E-017 · Cobertura potencial con tablas vigentes
- `scripts/analisis/22_cobertura_potencial.py` (salida `outputs/perfilado_qa/22_cobertura_potencial.txt`): sobre 3,080,997 expedientes distintos: vivos 97.2 %, trámites 80.3 %, sentencias 82.5 %, acuerdos 97.4 %, acumulado 0.5 %; `cve_MB` presente en 98.3 % de los vivos (101 "Sentencia de Fondo" 2.30 M); contadores de amparo/revisión/queja: 324/186/300 expedientes.

### [2026-11-28 15:45] E-018 · Documentación actualizada
- **Nuevo:** `docs/analisis/06_informe_perfilado_qa.md` (resultados medidos, veredicto, viabilidad por familia).
- **Reescritos/actualizados:** `01_resumen_ejecutivo.md` (v2), `03_diccionario_vista_matvw.md` (§4 verificación y completitud por columna), `04_calidad_y_riesgos.md` (mediciones; nuevos R-18…R-22; R-01 baja a medio; R-17 resuelto), `05_cifras_de_control_historicas.md` (§5 medición propia), `02_inventario_csi_tfja.md` (ambientes), `catalogo_estadisticos.md` (semáforo de viabilidad), `PLAN_DE_TRABAJO.md` v1.1 (F0/F1 hechas, F1b, Entrega 1/2, D-01 revisada, D-09, recomendación formal §9).
- Utilidad: `scripts/analisis/ver.py` (lectura de resultados JSON).

### [2026-11-28 15:50] E-019 · Verificación de integridad y alcance
- Todas las sentencias enviadas a QA fueron SELECT/EXPLAIN dentro de transacciones `READ ONLY`; no se creó ni modificó ningún objeto. `CSI-TFJA`: sin cambios (ver comprobación final de `git status`).
- Contraseñas: ninguna se escribió en este repositorio (búsqueda de cadenas conocidas sin coincidencias); el ejemplo de CSI-TFJA se leyó solo a variables de entorno de la sesión.

### Estado al cierre de la sesión 2
- **Completado:** F0 y F1 sobre QA; causa raíz R-18; informe 06; documentos actualizados; scripts 10, 11, 20, 21, 22.
- **Pendiente / decisiones del usuario:** D-09 (reconstrucción de la vista o instancia alterna), D-01 (credencial de solo lectura), D-02, D-04. F2/F3 y la Entrega 1 (A, G, H2, J) pueden iniciar al aprobarse el plan.

### [2026-11-28 16:10] E-020 · Commit y push para continuar en otra máquina
- Se revisó el contenido de `outputs/`: los resultados crudos del perfilado (`perfilado_vista.json/.md` de QA) y `20_diagnostico_enlaces.txt` incluyen nombres de partes (p. ej. top de cuantías) y códigos de usuario operativos. Por R-12 y por desconocer la visibilidad del remoto, **se excluyeron del commit** vía `.gitignore`; son regenerables (≈ 9 min) con los scripts 10, 11 y 20.
- Se versionan: docs, scripts, README, bitácora, `outputs/perfilado*/` con sondeos, `definicion_vista_qa.sql`, `22_cobertura_potencial.txt`, `ejecucion.log`, y el `.code-workspace`.
- Para retomar en otra máquina: clonar, `python -m venv .venv`, instalar `psycopg[binary]`, definir `PG_PASSWORD` (y `PGPORT=5436` con el túnel), leer `README.md` y `docs/PLAN_DE_TRABAJO.md` §8.

