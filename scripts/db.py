"""Conexión de SOLO LECTURA a PostgreSQL para el análisis de ESTADISTICOS-TFJA.

Las credenciales NO viven en el repositorio: se leen de variables de entorno
(PGHOST, PGPORT, PGDATABASE, PGUSER, PG_PASSWORD). Toda sesión se abre en modo
read-only y con tiempo máximo por sentencia, de modo que sea imposible
modificar la BD de origen desde estos scripts.
"""
import os
import psycopg

VISTA = "csiexp.matvw_expedientes_todos"


def conectar(statement_timeout_s: int = 300) -> psycopg.Connection:
    conn = psycopg.connect(
        host=os.environ.get("PGHOST", "127.0.0.1"),
        port=int(os.environ.get("PGPORT", "5432")),
        dbname=os.environ.get("PGDATABASE", "dbcsiexp"),
        user=os.environ.get("PGUSER", "usrcsiexp"),
        password=os.environ["PG_PASSWORD"],
        connect_timeout=15,
        application_name="estadisticos_tfja_analisis_ro",
    )
    conn.read_only = True  # BEGIN READ ONLY: rechaza cualquier DDL/DML
    conn.autocommit = False
    with conn.cursor() as cur:
        cur.execute(f"SET statement_timeout = '{int(statement_timeout_s)}s'")
    return conn


def consultar(conn, sql: str, params=None):
    """Ejecuta una consulta y devuelve (columnas, filas)."""
    with conn.cursor() as cur:
        cur.execute(sql, params)
        cols = [d.name for d in cur.description] if cur.description else []
        return cols, (cur.fetchall() if cur.description else [])
