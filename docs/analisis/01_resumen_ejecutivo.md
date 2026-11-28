# 01 · Resumen ejecutivo del análisis de CSI-TFJA

**Versión 2 · 2026‑11‑28.** Incluye la medición real sobre QA (túnel `127.0.0.1:5436`). La versión 1 (solo documentación y código, BD local vacía) quedó superada; su historia está en la [bitácora](../BITACORA.md) (E‑001…E‑011).

**Alcance:** documentación y programas de `CSI-TFJA/` (solo lectura) + perfilado de la vista `csiexp.matvw_expedientes_todos` en QA (solo lectura). **Objetivo:** fundamentar ESTADISTICOS‑TFJA, que producirá estadísticos **solo a partir de la vista**.

Documentos relacionados: [02 Inventario](02_inventario_csi_tfja.md) · [03 Diccionario](03_diccionario_vista_matvw.md) · [04 Riesgos](04_calidad_y_riesgos.md) · [05 Cifras históricas](05_cifras_de_control_historicas.md) · **[06 Informe de perfilado QA](06_informe_perfilado_qa.md)** · [Catálogo de estadísticos](../catalogo_estadisticos.md) · [Plan de trabajo](../PLAN_DE_TRABAJO.md)

---

## 1. Qué es la vista y qué contiene (medido)

CSI‑TFJA consolida expedientes del TFJA en PostgreSQL. La vista de QA tiene **3,175,417 filas** y **37 columnas**: 3,117,270 de `SICJ_FISICO` (salas, 53 regiones en la vista) y 58,147 de `SJL_LINEA` (Juicio en Línea, MongoDB). Ocupa 6,021 MB con 12 índices. La clave natural `(origen, región, sala, num_expediente, ejercicio)` es prácticamente única (2 filas sobrantes en 3.2 M). El ingreso va hasta 2026‑11‑24 (SICJ) y 2026‑11‑05 (SJL).

## 2. Conclusión principal

> **La vista de QA no sirve hoy para estadísticas de estado procesal, resoluciones, duración o actividad; sí sirve para estadísticas de ingreso y para el tablero de calidad.** La causa es una falla de construcción, no de los datos fuente.

**Causa raíz (R‑18, medida y verificada en `pg_matviews.definition`):** la vista lee de las tablas **`*_backup_anterior`** (`genm_expedientes`, `genm_exp_vivos`, `genm_exp_tramites`, `cprm_sentencias`, `cprm_acuerdos`, `genm_exp_acumulado`) porque PostgreSQL liga las vistas por identificador interno y el *swap* de tablas (renombrar) las dejó apuntando a los respaldos. Esos respaldos son de generaciones distintas y no enlazan entre sí (solo 20,041 de 2.6 M expedientes de trámites coinciden con los expedientes; 24,103 en vivos). Las tablas **vigentes** (25‑nov) sí están completas y enlazan bien.

| Efecto observado en la vista | Medida |
|---|---|
| Estado "En trámite" en SICJ | **97.6 %** (2.92 M como "Validado"); ningún expediente ≤2008 figura concluido |
| Cobertura de `sentido_sentencia`, condena, acumulados en SICJ | casi solo **Región 5** (112,556 de 117,774 filas con sentido; 100 % de condenas y acumulados) |
| `total_acuerdos > 0` en SICJ | solo 20,041 filas (0.6 %) |
| `amparos`/`revisiones`/`quejas` | **0 en todas las filas** (en origen solo 324/186/300 expedientes) |
| `fecha_sentencia` presente | 64,897 filas (2.0 %) |

Con las tablas vigentes la cobertura potencial sería: vivos 97 %, trámites 80 %, sentencia 82 %, acuerdos 97 %, acumulado 0.5 %, y el 98.3 % de los expedientes tendría baja (`cve_MB`): **las cifras de estado cambiarían de 2.4 % a ≈ 98 % concluidos**.

## 3. Otros hallazgos medidos

- **`ejercicio` inválido en 177,905 filas SICJ (5.6 %)** (7012, 4011, 16618…); usar el año de `fec_ingreso` (R‑19).
- **Catálogos incompletos:** 17 regiones y 78 salas sin nombre (≈ 151 K y 311 K filas); `ley`/`materia` como códigos numéricos en la Región 32 (51,697 filas de JL v1, todas "Concluido (0)") y otras; texto con relleno de espacios (ley en 3.0 M filas; magistrado en 2.6 M); `autoridad_superior` vacía en el 86 % (R‑21).
- **Cuantía:** 36.5 % nula en SICJ, 30 % cero en SJL, máximo de 1.41 billones (error de captura probable); 999 expedientes ≥ 1 mil millones: requiere tratamiento de outliers (R‑13).
- **SJL:** 100 % "Concluido"; `sentencia` = `sentido_sentencia` = descripción de baja; región/sala constantes (99/1) pero con 56 nombres de sala informados; rezago de 19 días respecto a SICJ (R‑05, R‑22).
- **Colisiones de `num_expediente`:** 11,953 cadenas / 48,567 filas, casi todas entre salas distintas (homónimos reales): nunca unir ni deduplicar por `num_expediente` solo (R‑01, acotado).
- **`tuvo_condena` no es booleano** (0/1/2/3); `tuvo_suspension` subestimado en SICJ y no comparable con SJL (40 %).
- **La vista de QA no coincide con el SQL del repositorio** (37 vs 38 columnas, sin `numero_oficio`); el ETL nocturno de Mongo puede revertirla a v1 (R‑03).
- **Seguridad:** contraseñas por defecto en texto claro en código y documentos de CSI‑TFJA; `usrcsiexp` es superusuario. La contraseña de ejemplo del lector `usrcsireportes` **no funcionó**; esta medición usó `usrcsiexp` exclusivamente en sesiones `READ ONLY` (R‑15). Se recomienda un acceso de solo lectura dedicado.

## 4. Qué se puede hacer hoy

| Se puede (con la vista actual) | No se puede hasta reconstruir la vista |
|---|---|
| Ingreso por año/mes/sala/región/vía/ley/materia (~10‑13 mil mensuales; ≈ 123 mil al año en 2024‑2025) | Inventario y rezago, productividad, duración |
| Cuantía (con winsorización) | Sentido de sentencias, condena, acumulados |
| Calidad y cobertura (tablero de calidad) | Medios de impugnación, actividad procesal |
| Capa de datos limpia y pruebas con datos reales | Autoridades y ponencias (catálogos vacíos/ruidosos) |

## 5. Recomendación y decisiones

1. **Solicitar al equipo de CSI‑TFJA la reconstrucción de la vista** apuntando a las tablas vigentes, con el SQL v2 del repositorio, unión por clave completa, índice único y sin *swap* que deje vistas ligadas a respaldos (borrador en el plan, D‑09). Después **repetir el perfilado** (mismos scripts, ~15 min).
2. **Mientras tanto avanzar** con: capa de datos limpia (snapshot Parquet + DuckDB), familia A (ingreso), H2 (ley/materia), G (cuantía) y J (calidad), y dejar B‑F preparadas con datos sintéticos.
3. **Decisiones del usuario:** D‑09 (¿se solicita la reconstrucción de la vista? ¿existe una instancia alterna ya reconstruida, DEV o PROD?), D‑01 (credencial de solo lectura dedicada), D‑02 (prioridades), D‑04 (formato de presentación). Ver [plan](../PLAN_DE_TRABAJO.md).
