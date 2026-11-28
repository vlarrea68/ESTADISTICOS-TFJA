# ESTADISTICOS-TFJA

Proyecto para **obtener y presentar estadísticos** del Tribunal Federal de Justicia Administrativa (TFJA) a partir de **una sola fuente**: la vista materializada PostgreSQL `csiexp.matvw_expedientes_todos` (BD `dbcsiexp`), generada por el proyecto hermano [`CSI-TFJA`](../CSI-TFJA).

> **Estado (2026‑11‑28, sesión 2):** análisis completo con **datos reales de QA** (túnel `127.0.0.1:5436`). **Hallazgo principal:** la vista de QA está enlazada a tablas `*_backup_anterior`, por lo que hoy **solo es confiable para estadísticas de ingreso y calidad**; estado procesal, sentencias, duración y actividad esperan su reconstrucción (decisión **D‑09**). Plan v1.1 pendiente de aprobación.

## Reglas del proyecto

1. `CSI-TFJA/` es **solo lectura**: no se modifica nada allí.
2. La BD es **solo lectura**: toda conexión se abre `READ ONLY` ([`scripts/db.py`](scripts/db.py)); no se crean objetos ni se refresca la vista.
3. Todo lo que se escribe vive en este repositorio.
4. **Sin credenciales en el repositorio**: se pasan por variable de entorno (`PG_PASSWORD`, y opcionalmente `PGHOST`, `PGPORT`, `PGDATABASE`, `PGUSER`).
5. Cada actividad queda registrada en la [bitácora](docs/BITACORA.md); este README se actualiza con cada hito.

## Documentación

| Documento | Contenido |
|---|---|
| [`docs/BITACORA.md`](docs/BITACORA.md) | Registro cronológico y trazable (sesión 1: E‑001…E‑011; sesión 2: E‑012…E‑020) |
| [`docs/analisis/01_resumen_ejecutivo.md`](docs/analisis/01_resumen_ejecutivo.md) | Conclusiones (v2, con datos medidos) y decisiones requeridas |
| [`docs/analisis/02_inventario_csi_tfja.md`](docs/analisis/02_inventario_csi_tfja.md) | Documentos, programas, orquestación y ambientes de CSI‑TFJA |
| [`docs/analisis/03_diccionario_vista_matvw.md`](docs/analisis/03_diccionario_vista_matvw.md) | Diccionario de la vista: origen, reglas, aptitud estadística y **completitud medida por columna** |
| [`docs/analisis/04_calidad_y_riesgos.md`](docs/analisis/04_calidad_y_riesgos.md) | Registro de riesgos R‑01…R‑22 con evidencia, medición QA y mitigación |
| [`docs/analisis/05_cifras_de_control_historicas.md`](docs/analisis/05_cifras_de_control_historicas.md) | Cronología de volúmenes, discrepancias y medición propia |
| [`docs/analisis/06_informe_perfilado_qa.md`](docs/analisis/06_informe_perfilado_qa.md) | **Informe de resultados medidos en QA**, causa raíz y viabilidad por familia |
| [`docs/catalogo_estadisticos.md`](docs/catalogo_estadisticos.md) | Catálogo de estadísticos (familias A‑J) con semáforo de viabilidad |
| [`docs/PLAN_DE_TRABAJO.md`](docs/PLAN_DE_TRABAJO.md) | Arquitectura, fases F0‑F8, decisiones D‑xx, riesgos y recomendación al equipo CSI‑TFJA |

## Hallazgos principales (medidos en QA, 2026‑11‑28)

- La vista tiene **3,175,417 filas** (3,117,270 salas + 58,147 Juicio en Línea) y **37 columnas** (no coincide con el SQL del repositorio: falta `numero_oficio`). La clave `(origen, región, sala, num_expediente, ejercicio)` es prácticamente única.
- **Causa raíz (R‑18):** la definición real lee de `*_backup_anterior`. Consecuencias: 97.6 % de SICJ "En trámite"; sentencias/condena/acumulados casi solo de la Región 5; `total_acuerdos > 0` solo en 20,041 filas; amparos/revisiones/quejas = 0; `fecha_sentencia` solo en 2 %.
- Con las tablas vigentes la cobertura potencial sería ≈ 82 % sentencias, 97 % acuerdos y ≈ 98 % de expedientes con baja.
- Otros: `ejercicio` inválido en 177,905 filas; 17 regiones y 78 salas sin nombre; relleno de espacios en `ley`/`magistrado`; cuantía con outliers de hasta 1.4 billones; SJL 100 % "Concluido".
- **Viable hoy:** ingreso (A), cuantía con tratamiento (G), ley/materia (H2), calidad (J). **No viable hasta reconstruir:** B, C, D, E, F y autoridades/ponencias.

Ver el [informe 06](docs/analisis/06_informe_perfilado_qa.md) y el [resumen ejecutivo](docs/analisis/01_resumen_ejecutivo.md).

## Scripts (solo lectura)

| Script | Uso | Estado |
|---|---|---|
| [`scripts/db.py`](scripts/db.py) | Conexión `READ ONLY` con credenciales por entorno | Verificado |
| [`scripts/analisis/00_sondeo.py`](scripts/analisis/00_sondeo.py) | Versión, objetos, existencia/columnas/filas de la vista (exit 2 si no hay vista) | Ejecutado en DEV local (vacío) y QA |
| [`scripts/analisis/10_perfilado_vista.py`](scripts/analisis/10_perfilado_vista.py) | Batería de 42 consultas de calidad y distribución (A‑H) | **Ejecutado en QA** → `outputs/perfilado_qa/` |
| [`scripts/analisis/11_perfilado_complementario.py`](scripts/analisis/11_perfilado_complementario.py) | 23 consultas de profundización (K‑N) | **Ejecutado en QA** → `outputs/perfilado_qa_complementario/` |
| [`scripts/analisis/20_diagnostico_enlaces.py`](scripts/analisis/20_diagnostico_enlaces.py) | Diagnóstico de por qué la vista tiene baja cobertura (lee tablas base) | Ejecutado → `outputs/perfilado_qa/20_diagnostico_enlaces.txt` |
| [`scripts/analisis/21_definicion_vista.py`](scripts/analisis/21_definicion_vista.py) | Guarda la definición real de la vista | Ejecutado → `outputs/perfilado_qa/definicion_vista_qa.sql` |
| [`scripts/analisis/22_cobertura_potencial.py`](scripts/analisis/22_cobertura_potencial.py) | Cobertura potencial con tablas vigentes | Ejecutado → `outputs/perfilado_qa/22_cobertura_potencial.txt` |
| [`scripts/analisis/ver.py`](scripts/analisis/ver.py) | Imprime resultados del JSON por id de consulta | Utilidad |

> **Datos personales:** los resultados crudos (`perfilado_vista.json/.md`, `20_diagnostico_enlaces.txt`) contienen nombres de partes y códigos de usuario y **no se versionan** (ver `.gitignore`, riesgo R‑12). Se regeneran con los scripts; en el repositorio quedan solo agregados (docs), sondeos, la definición de la vista y la cobertura potencial.

### Cómo reproducir

```bash
python -m venv .venv
.venv/Scripts/python -m pip install "psycopg[binary]"
export PG_PASSWORD='...'            # nunca guardarla en el repo
export PGPORT=5436                  # túnel a QA; PGUSER recomendado: un rol de solo lectura
.venv/Scripts/python -I scripts/analisis/00_sondeo.py
.venv/Scripts/python -I scripts/analisis/10_perfilado_vista.py --salida outputs/perfilado_qa
.venv/Scripts/python -I scripts/analisis/11_perfilado_complementario.py
```

El perfilado completo tarda ≈ 6 min (A‑H) y ≈ 3 min (K‑N) sobre QA.

## Estructura

```
ESTADISTICOS-TFJA/
├── README.md
├── docs/               BITACORA, PLAN_DE_TRABAJO, catálogo de estadísticos, analisis/01…06
├── scripts/            db.py (solo lectura) y analisis/ (sondeo, perfilado, diagnóstico)
├── outputs/            perfilado/ (sondeos), perfilado_qa/, perfilado_qa_complementario/
└── .gitignore          venv, secretos, salidas voluminosas
```

## Próximos pasos

1. **Decisión D‑09:** ¿se solicita al equipo de CSI‑TFJA reconstruir la vista sobre las tablas vigentes (borrador en el [plan §9](docs/PLAN_DE_TRABAJO.md))? ¿Hay otra instancia ya reconstruida?
2. **D‑01:** credencial de solo lectura dedicada (la contraseña de ejemplo de `usrcsireportes` no funciona; el perfilado usó `usrcsiexp` solo en sesiones `READ ONLY`).
3. Con aprobación del plan: F2 (glosario y homologaciones) y F3 (snapshot y capa limpia) → **Entrega 1** (ingreso, cuantía, ley/materia, calidad).
4. Tras la reconstrucción: re‑perfilado (F1b) y Entrega 2 (estado, productividad, duración, sentencias).
