"""Sondeo inicial (solo lectura): versión, objetos del esquema y existencia/columnas de la vista.

Uso:  PG_PASSWORD=... python -I scripts/analisis/00_sondeo.py
Código de salida: 0 si la vista existe y tiene filas; 2 si no existe o está vacía (útil para F0).
"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from db import conectar, consultar, VISTA

conn = conectar()


def mostrar(titulo, sql, params=None):
    print(f"\n== {titulo} ==")
    try:
        _, filas = consultar(conn, sql, params)
    except Exception as e:  # p. ej. la vista no existe
        conn.rollback()
        print("ERROR:", str(e).splitlines()[0])
        return None
    if not filas:
        print("(sin filas)")
    for f in filas:
        print(f)
    return filas


mostrar("versión", "select version()")
mostrar("base / usuario / sesión de solo lectura",
        "select current_database(), current_user, current_setting('transaction_read_only')")
mostrar("tamaño de la base", "select pg_size_pretty(pg_database_size(current_database()))")
mostrar("esquemas de usuario",
        "select nspname from pg_namespace where nspname !~ '^pg_' and nspname <> 'information_schema' order by 1")
mostrar("objetos de usuario (tablas/vistas/vistas materializadas)",
        """select n.nspname, c.relname, c.relkind, c.reltuples::bigint
           from pg_class c join pg_namespace n on n.oid = c.relnamespace
           where n.nspname !~ '^pg_' and n.nspname <> 'information_schema' and c.relkind in ('r','m','v','p')
           order by 1, 2""")
existe = mostrar("¿existe la vista?", "select to_regclass(%s) is not null", (VISTA,))
filas = 0
if existe and existe[0][0]:
    mostrar("columnas de la vista",
            """select a.attnum, a.attname, format_type(a.atttypid, a.atttypmod)
               from pg_attribute a where a.attrelid = %s::regclass and a.attnum > 0 and not a.attisdropped order by 1""",
            (VISTA,))
    r = mostrar("filas de la vista", f"select count(*) from {VISTA}")
    filas = r[0][0] if r else 0
conn.close()
sys.exit(0 if filas else 2)
