"""Perfilado de calidad y distribución de csiexp.matvw_expedientes_todos (SOLO LECTURA).

Uso:
    set PG_PASSWORD=...           (variable de entorno; nunca en el repo)
    python -I scripts/analisis/10_perfilado_vista.py [--vista esquema.nombre] [--salida outputs/perfilado]

Produce, en la carpeta de salida:
    perfilado_vista.json   resultados crudos de cada consulta (columnas + filas)
    perfilado_vista.md     resumen legible con una tabla por consulta

Cada consulta tiene un identificador estable (A1, B2, …) que se cita en
docs/ y en el plan de trabajo. Ninguna consulta escribe en la BD: la sesión
se abre con `read_only=True` (ver scripts/db.py).
"""
import argparse
import datetime as dt
import decimal
import json
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from db import conectar, consultar  # noqa: E402

V = "{vista}"  # marcador sustituido por la vista objetivo

# Clave natural propuesta (ver docs/analisis/03_calidad_y_riesgos.md, R-01)
CLAVE = "origen_sistema, cve_region, cve_sala, num_expediente, ejercicio"

CONSULTAS = [
    # ---- A. Estructura y volumen -------------------------------------------------
    ("A1", "Volumen total y por origen",
     f"SELECT origen_sistema, count(*) AS filas FROM {V} GROUP BY ROLLUP(origen_sistema) ORDER BY 1 NULLS LAST"),
    ("A2", "Estado de la vista materializada",
     "SELECT schemaname, matviewname, ispopulated, pg_size_pretty(pg_total_relation_size(format('%I.%I',schemaname,matviewname)::regclass)) AS tam_total "
     "FROM pg_matviews WHERE format('%I.%I',schemaname,matviewname) = '{vista_q}'"),
    ("A3", "Columnas y tipos (catálogo)",
     "SELECT a.attnum, a.attname, format_type(a.atttypid,a.atttypmod) AS tipo FROM pg_attribute a "
     "WHERE a.attrelid = '{vista}'::regclass AND a.attnum > 0 AND NOT a.attisdropped ORDER BY 1"),
    ("A4", "Índices de la vista",
     "SELECT indexname, pg_size_pretty(pg_relation_size(format('%I.%I',schemaname,indexname)::regclass)) AS tam, indexdef "
     "FROM pg_indexes WHERE format('%I.%I',schemaname,tablename) = '{vista_q}' ORDER BY indexname"),

    # ---- B. Unicidad / duplicados ------------------------------------------------
    ("B1", "Unicidad de la clave natural propuesta",
     f"SELECT count(*) AS filas, count(DISTINCT ({CLAVE})) AS claves_distintas, count(*) - count(DISTINCT ({CLAVE})) AS filas_sobrantes FROM {V}"),
    ("B2", "Colisiones de num_expediente (misma cadena en >1 fila)",
     f"SELECT count(*) AS num_exp_con_colision, sum(n) AS filas_involucradas, max(n) AS max_filas_por_num FROM "
     f"(SELECT num_expediente, count(*) AS n FROM {V} GROUP BY 1 HAVING count(*) > 1) t"),
    ("B3", "Muestra de claves duplicadas (top 25)",
     f"SELECT {CLAVE}, count(*) AS n FROM {V} GROUP BY {CLAVE} HAVING count(*) > 1 ORDER BY n DESC, 1,2,3,4 LIMIT 25"),
    ("B4", "Duplicados exactos de fila completa por origen",
     f"SELECT origen_sistema, count(*) AS filas, count(DISTINCT t::text) AS filas_distintas FROM {V} t GROUP BY 1"),

    ("B5", "Duplicados por clave sin ejercicio (¿mismo expediente con ejercicio distinto?)",
     f"SELECT count(*) AS filas, count(DISTINCT (origen_sistema, cve_region, cve_sala, num_expediente)) AS claves_sin_ejercicio FROM {V}"),

    # ---- C. Temporalidad ---------------------------------------------------------
    ("C1", "Rango de fec_ingreso y anomalías",
     f"SELECT min(fec_ingreso) AS min_ing, max(fec_ingreso) AS max_ing, "
     f"count(*) FILTER (WHERE fec_ingreso IS NULL) AS nulos, "
     f"count(*) FILTER (WHERE fec_ingreso > now()) AS futuras, "
     f"count(*) FILTER (WHERE fec_ingreso < DATE '1990-01-01') AS anteriores_1990 FROM {V}"),
    ("C2", "Expedientes por año de ingreso y origen",
     f"SELECT extract(year FROM fec_ingreso)::int AS anio, origen_sistema, count(*) AS n FROM {V} GROUP BY 1,2 ORDER BY 1,2"),
    ("C3", "Coherencia ejercicio vs año de fec_ingreso",
     f"SELECT count(*) FILTER (WHERE ejercicio IS NULL) AS ejercicio_nulo, "
     f"count(*) FILTER (WHERE ejercicio IS NOT NULL AND fec_ingreso IS NOT NULL AND ejercicio <> extract(year FROM fec_ingreso)) AS ejercicio_distinto_anio, "
     f"min(ejercicio) AS min_ejercicio, max(ejercicio) AS max_ejercicio FROM {V}"),
    ("C4", "Formato de fechas almacenadas como texto",
     f"SELECT count(*) FILTER (WHERE fecha_sentencia = '') AS sent_vacia, "
     f"count(*) FILTER (WHERE fecha_sentencia ~ '^\\d{{4}}-\\d{{2}}-\\d{{2}}$') AS sent_iso, "
     f"count(*) FILTER (WHERE fecha_sentencia <> '' AND fecha_sentencia !~ '^\\d{{4}}-\\d{{2}}-\\d{{2}}$') AS sent_otro, "
     f"count(*) FILTER (WHERE fecha_ultimo_tramite = '') AS ult_vacia, "
     f"count(*) FILTER (WHERE fecha_ultimo_tramite ~ '^\\d{{4}}-\\d{{2}}-\\d{{2}}$') AS ult_iso, "
     f"count(*) FILTER (WHERE fecha_ultimo_tramite <> '' AND fecha_ultimo_tramite !~ '^\\d{{4}}-\\d{{2}}-\\d{{2}}$') AS ult_otro FROM {V}"),
    ("C5", "Orden lógico de fechas (sentencia/último trámite antes del ingreso; futuras)",
     f"SELECT count(*) FILTER (WHERE fecha_sentencia ~ '^\\d{{4}}-\\d{{2}}-\\d{{2}}$' AND fecha_sentencia::date < fec_ingreso::date) AS sent_antes_ingreso, "
     f"count(*) FILTER (WHERE fecha_ultimo_tramite ~ '^\\d{{4}}-\\d{{2}}-\\d{{2}}$' AND fecha_ultimo_tramite::date < fec_ingreso::date) AS tramite_antes_ingreso, "
     f"count(*) FILTER (WHERE fecha_sentencia ~ '^\\d{{4}}-\\d{{2}}-\\d{{2}}$' AND fecha_sentencia::date > current_date) AS sent_futura, "
     f"count(*) FILTER (WHERE fecha_ultimo_tramite ~ '^\\d{{4}}-\\d{{2}}-\\d{{2}}$' AND fecha_ultimo_tramite::date > current_date) AS tramite_futuro FROM {V}"),

    ("C6", "Fechas de ingreso anómalas por origen (R-07: SJL con fecha numérica → 1970)",
     f"SELECT origen_sistema, extract(year FROM fec_ingreso)::int AS anio, count(*) AS n FROM {V} "
     f"WHERE fec_ingreso < DATE '1995-01-01' OR fec_ingreso > now() GROUP BY 1,2 ORDER BY 1,2"),

    # ---- D. Dimensiones categóricas ---------------------------------------------
    ("D1", "Cardinalidad de dimensiones",
     f"SELECT count(DISTINCT nombre_region) AS regiones, count(DISTINCT (cve_region, cve_sala)) AS salas_clave, count(DISTINCT nombre_sala) AS salas_nombre, "
     f"count(DISTINCT magistrado) AS magistrados, count(DISTINCT ley) AS leyes, count(DISTINCT materia) AS materias, "
     f"count(DISTINCT autoridad_superior) AS autoridades_sup, count(DISTINCT autemisora) AS aut_emisoras, count(DISTINCT sentido_sentencia) AS sentidos, "
     f"count(DISTINCT tipo_ultimo_acuerdo) AS tipos_acuerdo, count(DISTINCT estado_tramite) AS estados_tramite FROM {V}"),
    ("D2", "Expedientes por región",
     f"SELECT cve_region, nombre_region, count(*) AS n FROM {V} GROUP BY 1,2 ORDER BY 1"),
    ("D3", "Expedientes por sala (clave) con rango de ingreso (cobertura/frescura)",
     f"SELECT origen_sistema, cve_region, cve_sala, nombre_sala, count(*) AS n, min(fec_ingreso)::date AS primer_ingreso, max(fec_ingreso)::date AS ultimo_ingreso "
     f"FROM {V} GROUP BY 1,2,3,4 ORDER BY 2,3,4"),
    ("D4", "Distribución por vía de tramitación",
     f"SELECT origen_sistema, via_tramitacion, count(*) AS n FROM {V} GROUP BY 1,2 ORDER BY 1,3 DESC"),
    ("D5", "Top 40 leyes",
     f"SELECT ley, count(*) AS n FROM {V} GROUP BY 1 ORDER BY 2 DESC LIMIT 40"),
    ("D6", "Distribución por materia",
     f"SELECT materia, count(*) AS n FROM {V} GROUP BY 1 ORDER BY 2 DESC LIMIT 60"),
    ("D7", "Top 40 autoridades superiores",
     f"SELECT autoridad_superior, count(*) AS n FROM {V} GROUP BY 1 ORDER BY 2 DESC LIMIT 40"),
    ("D8", "Top 40 magistrados",
     f"SELECT magistrado, count(*) AS n FROM {V} GROUP BY 1 ORDER BY 2 DESC LIMIT 40"),

    # ---- E. Estado procesal y resolución ----------------------------------------
    ("E1", "Estado del trámite (valores completos, top 60)",
     f"SELECT estado_tramite, count(*) AS n FROM {V} GROUP BY 1 ORDER BY 2 DESC LIMIT 60"),
    ("E2", "Estado agrupado (prefijo antes de '(')",
     f"SELECT origen_sistema, split_part(estado_tramite,' (',1) AS estado_base, count(*) AS n FROM {V} GROUP BY 1,2 ORDER BY 1,3 DESC"),
    ("E3", "Sentido de sentencia (cprm_sentencias / SJL)",
     f"SELECT origen_sistema, sentido_sentencia, count(*) AS n FROM {V} GROUP BY 1,2 ORDER BY 3 DESC LIMIT 60"),
    ("E4", "Campo 'sentencia' (movimiento de baja / terminación), top 60",
     f"SELECT origen_sistema, sentencia, count(*) AS n FROM {V} GROUP BY 1,2 ORDER BY 3 DESC LIMIT 60"),
    ("E5", "Último tipo de acuerdo, top 40",
     f"SELECT tipo_ultimo_acuerdo, count(*) AS n FROM {V} GROUP BY 1 ORDER BY 2 DESC LIMIT 40"),
    ("E6", "Consistencia estado vs resolución",
     f"SELECT split_part(estado_tramite,' (',1) AS estado_base, "
     f"count(*) FILTER (WHERE sentencia <> '') AS con_sentencia, count(*) FILTER (WHERE sentencia = '') AS sin_sentencia, "
     f"count(*) FILTER (WHERE fecha_sentencia <> '') AS con_fecha_sent, count(*) FILTER (WHERE sentido_sentencia <> '') AS con_sentido, "
     f"count(*) AS total FROM {V} GROUP BY 1 ORDER BY total DESC"),
    ("E7", "Condena y sentido",
     f"SELECT tuvo_condena, (sentido_sentencia <> '') AS tiene_sentido, count(*) AS n FROM {V} GROUP BY 1,2 ORDER BY 1,2"),

    # ---- F. Medidas numéricas ----------------------------------------------------
    ("F1", "Cuantía: percentiles y anomalías por origen",
     f"SELECT origen_sistema, count(*) AS n, count(*) FILTER (WHERE cuantia IS NULL) AS nulos, count(*) FILTER (WHERE cuantia = 0) AS ceros, "
     f"count(*) FILTER (WHERE cuantia < 0) AS negativos, count(*) FILTER (WHERE cuantia > 0) AS positivos, "
     f"percentile_cont(ARRAY[0.5,0.9,0.99,0.999]) WITHIN GROUP (ORDER BY cuantia) FILTER (WHERE cuantia > 0) AS p50_p90_p99_p999, "
     f"max(cuantia) AS maximo, sum(cuantia) FILTER (WHERE cuantia > 0) AS suma FROM {V} GROUP BY 1"),
    ("F2", "Cuantía: top 15 valores más grandes (detección de outliers/errores de captura)",
     f"SELECT origen_sistema, num_expediente, ejercicio, cuantia, left(actor,60) AS actor FROM {V} WHERE cuantia IS NOT NULL ORDER BY cuantia DESC LIMIT 15"),
    ("F3", "Medios de impugnación (amparos/revisiones/quejas)",
     f"SELECT origen_sistema, sum(amparos) AS amparos, sum(revisiones) AS revisiones, sum(quejas) AS quejas, "
     f"count(*) FILTER (WHERE amparos>0) AS exp_con_amparo, count(*) FILTER (WHERE revisiones>0) AS exp_con_revision, count(*) FILTER (WHERE quejas>0) AS exp_con_queja, "
     f"max(amparos) AS max_amp, max(revisiones) AS max_rev, max(quejas) AS max_que FROM {V} GROUP BY 1"),
    ("F4", "total_acuerdos: percentiles por origen",
     f"SELECT origen_sistema, count(*) FILTER (WHERE total_acuerdos=0) AS ceros, percentile_cont(ARRAY[0.5,0.9,0.99]) WITHIN GROUP (ORDER BY total_acuerdos) AS p50_p90_p99, max(total_acuerdos) AS maximo FROM {V} GROUP BY 1"),
    ("F5", "Suspensión, acumulados y condena por origen",
     f"SELECT origen_sistema, count(*) FILTER (WHERE tuvo_suspension=1) AS con_suspension, count(*) FILTER (WHERE es_acumulado=1) AS acumulados, count(*) FILTER (WHERE tuvo_condena=1) AS con_condena FROM {V} GROUP BY 1"),

    # ---- G. Completitud ----------------------------------------------------------
    ("G1", "Completitud de columnas de texto (nulo o vacío) — generada dinámicamente", None),
    ("G2", "Cobertura de numero_oficio por origen",
     f"SELECT origen_sistema, count(*) AS n, count(*) FILTER (WHERE numero_oficio <> '') AS con_oficio FROM {V} GROUP BY 1"),
    ("G3", "Cobertura de columnas enriquecidas por sala (R-02: ¿carga solo de la Sala 5?)",
     f"SELECT origen_sistema, cve_region, cve_sala, count(*) AS n, "
     f"count(*) FILTER (WHERE sentido_sentencia <> '') AS con_sentido, count(*) FILTER (WHERE num_sentencia <> '') AS con_num_sentencia, "
     f"count(*) FILTER (WHERE tipo_ultimo_acuerdo <> '') AS con_tipo_acuerdo, count(*) FILTER (WHERE es_acumulado = 1) AS acumulados, "
     f"count(*) FILTER (WHERE tuvo_condena = 1) AS con_condena, count(*) FILTER (WHERE total_acuerdos > 0) AS con_tramites "
     f"FROM {V} GROUP BY 1,2,3 ORDER BY 1,2,3"),
    ("G4", "Calidad de numero_oficio: valores más repetidos y patrones sospechosos",
     f"SELECT numero_oficio, count(*) AS n FROM {V} WHERE numero_oficio <> '' GROUP BY 1 ORDER BY 2 DESC LIMIT 30"),
    ("G5", "numero_oficio con forma de fecha, sigla o ruido",
     f"SELECT count(*) FILTER (WHERE numero_oficio ~ '^\\d{{1,2}}[/-]\\d{{1,2}}[/-]\\d{{2,4}}$') AS parece_fecha, "
     f"count(*) FILTER (WHERE numero_oficio ~* '^(s\\.?a\\.?|c\\.?v\\.?|de)\\.?$') AS siglas, "
     f"count(*) FILTER (WHERE numero_oficio ~ '[.]$') AS termina_en_punto, count(*) FILTER (WHERE numero_oficio ~ '^[0-9a-f]{{16}}-[0-9a-f]{{16}}$') AS parece_hash_mongo, "
     f"count(*) FILTER (WHERE numero_oficio <> '') AS con_oficio FROM {V}"),

    # ---- H. Frescura -------------------------------------------------------------
    ("H1", "Frescura: máximos de actividad",
     f"SELECT origen_sistema, max(fec_ingreso)::date AS max_ingreso, max(NULLIF(fecha_sentencia,'')) AS max_fecha_sentencia, max(NULLIF(fecha_ultimo_tramite,'')) AS max_ultimo_tramite FROM {V} GROUP BY 1"),
    ("H2", "Ingresos por mes, últimos 36 meses",
     f"SELECT date_trunc('month', fec_ingreso)::date AS mes, count(*) AS n FROM {V} WHERE fec_ingreso >= date_trunc('month', now()) - interval '36 months' GROUP BY 1 ORDER BY 1"),
]


def _serializable(v):
    if isinstance(v, (dt.date, dt.datetime)):
        return v.isoformat()
    if isinstance(v, decimal.Decimal):
        return float(v)
    if isinstance(v, (list, tuple)):
        return [_serializable(x) for x in v]
    return v


def _md_tabla(cols, filas, max_filas=60):
    if not cols:
        return "_(sin resultados)_\n"
    out = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for f in filas[:max_filas]:
        out.append("| " + " | ".join(str(_serializable(x)).replace("|", "\\|").replace("\n", " ") for x in f) + " |")
    if len(filas) > max_filas:
        out.append(f"\n_… {len(filas) - max_filas} filas más en el JSON_")
    return "\n".join(out) + "\n"


def completitud_sql(conn, vista):
    """Una consulta por columna de texto/numérica: nulos y vacíos."""
    cols, filas = consultar(conn,
        "SELECT a.attname, format_type(a.atttypid,a.atttypmod) FROM pg_attribute a "
        "WHERE a.attrelid = %s::regclass AND a.attnum > 0 AND NOT a.attisdropped ORDER BY a.attnum", (vista,))
    partes = []
    for nombre, tipo in filas:
        q = f'"{nombre}"'
        if tipo.startswith(("text", "character")):
            partes.append(f"SELECT '{nombre}' AS columna, '{tipo}' AS tipo, count(*) FILTER (WHERE {q} IS NULL) AS nulos, "
                          f"count(*) FILTER (WHERE trim({q}) = '') AS vacios FROM {vista}")
        else:
            partes.append(f"SELECT '{nombre}' AS columna, '{tipo}' AS tipo, count(*) FILTER (WHERE {q} IS NULL) AS nulos, "
                          f"0::bigint AS vacios FROM {vista}")
    return " UNION ALL ".join(partes)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vista", default="csiexp.matvw_expedientes_todos")
    ap.add_argument("--salida", default="outputs/perfilado")
    ap.add_argument("--solo", nargs="*", help="ids de consulta a ejecutar (p. ej. A1 B1)")
    args = ap.parse_args()

    salida = pathlib.Path(args.salida)
    salida.mkdir(parents=True, exist_ok=True)
    conn = conectar(statement_timeout_s=900)
    resultados, md = [], [f"# Perfilado de `{args.vista}`\n",
                          f"_Generado: {dt.datetime.now().isoformat(timespec='seconds')} — sesión READ ONLY_\n"]
    for cid, titulo, sql in CONSULTAS:
        if args.solo and cid not in args.solo:
            continue
        sql = completitud_sql(conn, args.vista) if sql is None else sql.replace(V, args.vista).replace("{vista_q}", args.vista).replace("{vista}", args.vista)
        t0 = time.time()
        try:
            cols, filas = consultar(conn, sql)
            err = None
        except Exception as e:  # una consulta fallida no detiene la batería
            conn.rollback()
            cols, filas, err = [], [], str(e).splitlines()[0]
        seg = round(time.time() - t0, 2)
        print(f"[{cid}] {titulo}: {'ERROR ' + err if err else str(len(filas)) + ' filas'} ({seg}s)")
        resultados.append({"id": cid, "titulo": titulo, "segundos": seg, "error": err,
                           "columnas": cols, "filas": [[_serializable(x) for x in f] for f in filas]})
        md.append(f"\n## {cid} · {titulo}\n")
        md.append(f"_Error: {err}_\n" if err else _md_tabla(cols, filas))
    conn.close()
    (salida / "perfilado_vista.json").write_text(json.dumps(resultados, ensure_ascii=False, indent=1), encoding="utf-8")
    (salida / "perfilado_vista.md").write_text("\n".join(md), encoding="utf-8")


if __name__ == "__main__":
    main()
