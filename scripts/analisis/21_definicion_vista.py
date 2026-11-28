"""Guarda la definición real (pg_matviews.definition) de la vista en outputs/ — solo lectura."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from db import conectar, consultar, VISTA
conn = conectar()
_, f = consultar(conn, "select definition from pg_matviews where schemaname||'.'||matviewname = %s", (VISTA,))
out = pathlib.Path('outputs/perfilado_qa/definicion_vista_qa.sql'); out.write_text(f"-- Definición real obtenida de pg_matviews ({VISTA})\n" + f[0][0] + "\n", encoding='utf-8')
print(out, len(f[0][0]), 'caracteres')
