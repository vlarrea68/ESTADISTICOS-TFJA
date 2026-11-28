"""Perfilado complementario de la vista (SOLO LECTURA): profundiza hallazgos de 10_perfilado_vista.py.

Reutiliza el ejecutor de 10_perfilado_vista.py con otra lista de consultas.
Uso:  python -I scripts/analisis/11_perfilado_complementario.py [--salida outputs/perfilado_qa_complementario]
"""
import importlib.util
import pathlib
import sys

aqui = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("perfilado", aqui / "10_perfilado_vista.py")
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)

V = p.V
SI = "origen_sistema = 'SICJ_FISICO'"
HIST = r"'^\d{4}-\d{2}-\d{2}$'"  # sin llaves dobles: se inserta tal cual dentro de f-strings

p.CONSULTAS = [
    ("K1", "Ejercicio fuera de rango razonable (<1990 o >2026)",
     f"SELECT origen_sistema, count(*) AS n, min(ejercicio) AS min_ej, max(ejercicio) AS max_ej FROM {V} WHERE ejercicio < 1990 OR ejercicio > 2026 GROUP BY 1"),
    ("K2", "Diferencia ejercicio − año(fec_ingreso): distribución (solo ejercicios plausibles)",
     f"SELECT (ejercicio - extract(year FROM fec_ingreso))::int AS dif, count(*) AS n FROM {V} WHERE ejercicio BETWEEN 1990 AND 2026 GROUP BY 1 ORDER BY 2 DESC LIMIT 12"),
    ("K3", "Ejemplos de ejercicio inválido",
     f"SELECT origen_sistema, cve_region, cve_sala, num_expediente, ejercicio, fec_ingreso::date FROM {V} WHERE ejercicio > 2026 OR ejercicio < 1990 ORDER BY ejercicio DESC LIMIT 12"),
    ("K4", "Contaminación por homónimos: mismo num_expediente en >1 sala con total_acuerdos idéntico (>0)",
     f"SELECT count(*) AS grupos FROM (SELECT num_expediente FROM {V} WHERE total_acuerdos > 0 GROUP BY 1 "
     f"HAVING count(*) > 1 AND count(DISTINCT (cve_region, cve_sala)) > 1 AND count(DISTINCT total_acuerdos) = 1) t"),
    ("K5", "Colisiones de num_expediente: ¿entre salas distintas o dentro de la misma sala?",
     f"SELECT (s > 1) AS entre_salas_distintas, count(*) AS grupos, sum(n) AS filas FROM "
     f"(SELECT num_expediente, count(*) AS n, count(DISTINCT (origen_sistema, cve_region, cve_sala)) AS s FROM {V} GROUP BY 1 HAVING count(*) > 1) g GROUP BY 1 ORDER BY 1"),
    ("K6", "Las dos claves duplicadas completas (diferencias entre filas)",
     f"SELECT num_expediente, ejercicio, cve_region, cve_sala, fec_ingreso::date, estado_tramite, total_acuerdos, left(actor,40) AS actor FROM {V} "
     f"WHERE (origen_sistema, cve_region, cve_sala, num_expediente, ejercicio) IN (SELECT origen_sistema, cve_region, cve_sala, num_expediente, ejercicio FROM {V} GROUP BY 1,2,3,4,5 HAVING count(*) > 1) ORDER BY 1,2"),
    ("L1", "SICJ: estado base por año de ingreso (¿'En trámite' de expedientes antiguos?)",
     f"SELECT extract(year FROM fec_ingreso)::int AS anio, count(*) AS n, count(*) FILTER (WHERE estado_tramite LIKE 'En trámite%') AS en_tramite, "
     f"count(*) FILTER (WHERE estado_tramite = 'En trámite (Validado)') AS validado, count(*) FILTER (WHERE estado_tramite LIKE 'Concluido%') AS concluido "
     f"FROM {V} WHERE {SI} AND fec_ingreso >= DATE '1996-01-01' GROUP BY 1 ORDER BY 1"),
    ("L2", "SICJ: 'En trámite' por región (top 20 por volumen)",
     f"SELECT cve_region, count(*) AS n, count(*) FILTER (WHERE estado_tramite LIKE 'Concluido%') AS concluidos, "
     f"round(100.0 * count(*) FILTER (WHERE estado_tramite LIKE 'Concluido%') / count(*), 2) AS pct_concluido FROM {V} WHERE {SI} GROUP BY 1 ORDER BY 2 DESC LIMIT 20"),
    ("L3", "Concluidos con fecha_sentencia por origen",
     f"SELECT origen_sistema, count(*) FILTER (WHERE estado_tramite LIKE 'Concluido%') AS concluidos, "
     f"count(*) FILTER (WHERE estado_tramite LIKE 'Concluido%' AND fecha_sentencia <> '') AS con_fecha, "
     f"count(*) FILTER (WHERE estado_tramite LIKE 'En trámite%' AND (sentido_sentencia <> '' OR num_sentencia <> '')) AS en_tramite_con_sentencia FROM {V} GROUP BY 1"),
    ("L4", "Concluidos por año de fecha_sentencia y origen (base de productividad con datos actuales)",
     f"SELECT left(fecha_sentencia,4) AS anio, origen_sistema, count(*) AS n FROM {V} WHERE fecha_sentencia ~ {HIST} AND fecha_sentencia >= '2015-01-01' GROUP BY 1,2 ORDER BY 1,2"),
    ("L5", "Duración ingreso→sentencia (días) por origen, solo fechas válidas",
     f"SELECT origen_sistema, count(*) AS n, percentile_cont(ARRAY[0.1,0.5,0.9]) WITHIN GROUP (ORDER BY d) AS p10_p50_p90, min(d) AS min_d, max(d) AS max_d FROM "
     f"(SELECT origen_sistema, (fecha_sentencia::date - fec_ingreso::date) AS d FROM {V} WHERE fecha_sentencia ~ {HIST} AND fec_ingreso >= DATE '1990-01-01') t WHERE d >= 0 GROUP BY 1"),
    ("L6", "tuvo_condena: valores observados",
     f"SELECT tuvo_condena, count(*) AS n FROM {V} GROUP BY 1 ORDER BY 1"),
    ("M1", "Texto con relleno de espacios (CHAR heredado): ley, magistrado, actor, nombre_sala",
     f"SELECT count(*) FILTER (WHERE ley <> btrim(ley)) AS ley_con_espacios, count(*) FILTER (WHERE magistrado ~ '\\s{{2,}}') AS magistrado_espacios_internos, "
     f"count(*) FILTER (WHERE actor <> btrim(actor)) AS actor_con_espacios, count(*) FILTER (WHERE nombre_sala <> btrim(nombre_sala)) AS sala_con_espacios, "
     f"count(DISTINCT ley) AS leyes_distintas, count(DISTINCT btrim(ley)) AS leyes_tras_trim FROM {V}"),
    ("M2", "Ley o materia como código numérico (catálogo faltante) por región",
     f"SELECT cve_region, count(*) FILTER (WHERE btrim(ley) ~ '^[0-9]+$') AS ley_codigo, count(*) FILTER (WHERE btrim(materia) ~ '^[0-9]+$') AS materia_codigo, count(*) AS n "
     f"FROM {V} GROUP BY 1 HAVING count(*) FILTER (WHERE btrim(ley) ~ '^[0-9]+$' OR btrim(materia) ~ '^[0-9]+$') > 0 ORDER BY 2 DESC LIMIT 20"),
    ("M3", "Regiones/salas sin nombre en catálogo (fallback 'Región N' / 'Sala N')",
     f"SELECT count(*) FILTER (WHERE nombre_region ~ '^Región [0-9]+$') AS filas_region_sin_nombre, count(DISTINCT cve_region) FILTER (WHERE nombre_region ~ '^Región [0-9]+$') AS regiones_sin_nombre, "
     f"count(*) FILTER (WHERE nombre_sala ~ '^Sala [0-9]+$') AS filas_sala_sin_nombre, count(DISTINCT (cve_region, cve_sala)) FILTER (WHERE nombre_sala ~ '^Sala [0-9]+$') AS salas_sin_nombre FROM {V} WHERE {SI}"),
    ("M4", "Región 32 (BDSICJ-SJL / Juicio en Línea v1): perfil",
     f"SELECT count(*) AS n, min(ejercicio) AS min_ej, max(ejercicio) AS max_ej, min(fec_ingreso)::date AS min_ing, max(fec_ingreso)::date AS max_ing, "
     f"mode() WITHIN GROUP (ORDER BY estado_tramite) AS estado_modal, mode() WITHIN GROUP (ORDER BY btrim(ley)) AS ley_modal, mode() WITHIN GROUP (ORDER BY nombre_sala) AS sala_modal FROM {V} WHERE cve_region = 32 AND {SI}"),
    ("M5", "Cuantía: expedientes por umbral de monto (posibles errores de captura)",
     f"SELECT origen_sistema, count(*) FILTER (WHERE cuantia >= 1e9) AS ge_1e9, count(*) FILTER (WHERE cuantia >= 1e10) AS ge_1e10, count(*) FILTER (WHERE cuantia >= 1e11) AS ge_1e11, "
     f"count(*) FILTER (WHERE cuantia > 0 AND cuantia < 100) AS entre_0_y_100 FROM {V} GROUP BY 1"),
    ("M6", "Suspensión por origen y región (SICJ: ¿solo salas con trámites cargados?)",
     f"SELECT origen_sistema, cve_region, count(*) FILTER (WHERE tuvo_suspension = 1) AS con_suspension, count(*) AS n FROM {V} GROUP BY 1,2 HAVING count(*) FILTER (WHERE tuvo_suspension = 1) > 0 ORDER BY 3 DESC LIMIT 12"),
    ("M7", "SJL: perfil de campos clave",
     f"SELECT count(*) AS n, count(DISTINCT nombre_sala) AS salas_distintas, count(*) FILTER (WHERE magistrado = '') AS sin_ponencia, count(*) FILTER (WHERE btrim(ley) = '') AS sin_ley, "
     f"count(*) FILTER (WHERE fecha_sentencia = '') AS sin_fecha_sent, count(*) FILTER (WHERE tuvo_suspension = 1) AS suspension, count(*) FILTER (WHERE cuantia = 0) AS cuantia_cero FROM {V} WHERE origen_sistema = 'SJL_LINEA'"),
    ("M8", "SJL: sala (nombre) y volumen",
     f"SELECT nombre_sala, count(*) AS n FROM {V} WHERE origen_sistema = 'SJL_LINEA' GROUP BY 1 ORDER BY 2 DESC LIMIT 15"),
    ("N1", "Regiones sin ingresos recientes (último ingreso previo a 2026-06-01)",
     f"SELECT cve_region, max(fec_ingreso)::date AS ultimo_ingreso, count(*) AS n FROM {V} WHERE {SI} GROUP BY 1 HAVING max(fec_ingreso) < DATE '2026-06-01' ORDER BY 2"),
    ("N2", "Ingresos por año y región (2022‑2026), regiones principales",
     f"SELECT cve_region, extract(year FROM fec_ingreso)::int AS anio, count(*) AS n FROM {V} WHERE fec_ingreso >= DATE '2022-01-01' AND cve_region IN (5,6,7,11,12,17,99) GROUP BY 1,2 ORDER BY 1,2"),
]

if __name__ == "__main__":
    if "--salida" not in sys.argv:
        sys.argv += ["--salida", "outputs/perfilado_qa_complementario"]
    p.main()
