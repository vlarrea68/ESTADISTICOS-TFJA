"""Diagnóstico (solo lectura) de por qué la vista recibe pocos datos de vivos/trámites/sentencias.

Compara las tablas base con la vista para explicar la cobertura observada en el perfilado (G3, F3, F4).
Uso:  python -I scripts/analisis/20_diagnostico_enlaces.py
"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from db import conectar, consultar

conn = conectar(statement_timeout_s=600)
def q(t, sql, n=40):
    print(f"\n## {t}")
    try:
        c, f = consultar(conn, sql); print(' | '.join(c))
        for r in f[:n]: print(' | '.join(str(x) for x in r))
    except Exception as e:
        conn.rollback(); print('ERROR', str(e).splitlines()[0])

COLS = "select column_name, data_type from information_schema.columns where table_schema='csiexp' and table_name=%s order by ordinal_position"
for t in ('genm_exp_vivos', 'genm_exp_tramites', 'cprm_sentencias', 'genm_exp_acumulado'):
    c, f = consultar(conn, COLS, (t,)); print(f"\n## columnas {t}: " + ', '.join(f"{a}:{b}" for a, b in f))
q("genm_expedientes: filas por cve_region (top)", "select cve_region, count(*) from csiexp.genm_expedientes group by 1 order by 2 desc limit 8")
q("vivos: ejemplos de num_expediente", "select * from csiexp.genm_exp_vivos limit 3")
q("tramites: ejemplos", "select * from csiexp.genm_exp_tramites limit 3")
q("sentencias: ejemplos (cols clave)", "select num_expediente, cve_sentido, fec_sentencia, est_condena, idgenmexp from csiexp.cprm_sentencias limit 5")
q("genm_expedientes: ejemplos", "select num_expediente, cve_region, cve_sala, ejercicio, idgenmexp from csiexp.genm_expedientes limit 5")

# ---- Cuantificación de enlaces tabla base -> expediente ----------------------------
q("vivos: contadores en la tabla base (¿hay amparos/revisiones/quejas > 0?)",
  "select count(*) filas, count(*) filter (where \"cant_Amp\">0) amp, count(*) filter (where \"cant_Rev\">0) rev, count(*) filter (where \"cant_Que\">0) que, "
  "count(*) filter (where \"cve_MB\" is not null) con_baja, count(distinct num_expediente) exp_distintos, count(*) filter (where idgenmexp is null) sin_idgenmexp from csiexp.genm_exp_vivos")
q("vivos: filas por idgenmexp que SÍ enlazan con genm_expedientes por num_expediente",
  "select v.idgenmexp, count(*) filas, count(e.num_expediente) enlazan from csiexp.genm_exp_vivos v left join (select distinct num_expediente from csiexp.genm_expedientes) e using (num_expediente) group by 1 order by 2 desc limit 12")
q("tramites: filas por idgenmexp y enlace con expedientes",
  "select t.idgenmexp, count(*) filas, count(e.num_expediente) enlazan from csiexp.genm_exp_tramites t left join (select distinct num_expediente from csiexp.genm_expedientes) e using (num_expediente) group by 1 order by 2 desc limit 12")
q("sentencias: filas por idgenmexp y enlace con expedientes",
  "select s.idgenmexp, count(*) filas, count(e.num_expediente) enlazan from csiexp.cprm_sentencias s left join (select distinct num_expediente from csiexp.genm_expedientes) e using (num_expediente) group by 1 order by 2 desc limit 12")

# ---- ¿La vista está desactualizada respecto a las tablas base? ---------------------
q("base: expedientes por región con sentencia enlazable (por num_expediente) vs vista con sentido",
  "select e.cve_region, count(*) exp_base, count(*) filter (where exists (select 1 from csiexp.cprm_sentencias s where s.num_expediente=e.num_expediente)) con_sentencia_en_base, "
  "(select count(*) from csiexp.matvw_expedientes_todos m where m.cve_region=e.cve_region and m.origen_sistema='SICJ_FISICO' and m.sentido_sentencia<>'') con_sentido_en_vista "
  "from csiexp.genm_expedientes e where e.cve_region in (5,6,17,12) group by 1 order by 1")
q("base vs vista: totales y fechas",
  "select (select count(*) from csiexp.genm_expedientes) base_exp, (select count(*) from csiexp.matvw_expedientes_todos where origen_sistema='SICJ_FISICO') vista_sicj, "
  "(select max(fec_ingreso) from csiexp.genm_expedientes) max_ing_base, (select max(fec_ingreso) from csiexp.matvw_expedientes_todos where origen_sistema='SICJ_FISICO') max_ing_vista")
q("base: expedientes cuya clave (región,sala,num,ejercicio) NO está en la vista",
  "select count(*) from csiexp.genm_expedientes e where not exists (select 1 from csiexp.matvw_expedientes_todos m where m.origen_sistema='SICJ_FISICO' and m.cve_region=e.cve_region and m.cve_sala=e.cve_sala and m.num_expediente=e.num_expediente and m.ejercicio=e.ejercicio)")
q("vista: fechas de último análisis/actividad (pistas de cuándo se materializó)",
  "select relname, last_analyze, last_autoanalyze, n_live_tup from pg_stat_all_tables where relname in ('matvw_expedientes_todos','genm_expedientes','cprm_sentencias')")
q("vista vs base: ¿cuántos expedientes con baja en base (cve_MB) vs 'Concluido' en vista?",
  "select (select count(*) from csiexp.genm_exp_vivos where \"cve_MB\" is not null) vivos_con_baja, (select count(*) from csiexp.matvw_expedientes_todos where estado_tramite like 'Concluido%' and origen_sistema='SICJ_FISICO') vista_concluidos_sicj")

# ---- La vista de QA lee de tablas *_backup_anterior: ¿qué contienen? ----------------
q("tablas backup vs vigentes: filas y expedientes distintos",
  "select 'genm_expedientes' t, (select count(*) from csiexp.genm_expedientes) vigente, (select count(*) from csiexp.genm_expedientes_backup_anterior) backup union all "
  "select 'genm_exp_vivos', (select count(*) from csiexp.genm_exp_vivos), (select count(*) from csiexp.genm_exp_vivos_backup_anterior) union all "
  "select 'genm_exp_tramites', (select count(*) from csiexp.genm_exp_tramites), (select count(*) from csiexp.genm_exp_tramites_backup_anterior) union all "
  "select 'cprm_sentencias', (select count(*) from csiexp.cprm_sentencias), (select count(*) from csiexp.cprm_sentencias_backup_anterior) union all "
  "select 'cprm_acuerdos', (select count(*) from csiexp.cprm_acuerdos), (select count(*) from csiexp.cprm_acuerdos_backup_anterior) union all "
  "select 'genm_exp_acumulado', (select count(*) from csiexp.genm_exp_acumulado), (select count(*) from csiexp.genm_exp_acumulado_backup_anterior)")
q("tramites_backup_anterior: expedientes distintos y cuántos coinciden con expedientes_backup (hash join)",
  "select (select count(*) from (select distinct num_expediente from csiexp.genm_exp_tramites_backup_anterior) t) exp_en_tramites_backup, "
  "(select count(*) from (select distinct num_expediente from csiexp.genm_exp_tramites_backup_anterior) t join (select distinct num_expediente from csiexp.genm_expedientes_backup_anterior) e using (num_expediente)) coinciden_con_expedientes, "
  "(select count(*) from csiexp.matvw_expedientes_todos where origen_sistema='SICJ_FISICO' and total_acuerdos>0) vista_con_total_acuerdos")
q("expedientes_backup_anterior por región vs vista (SICJ)",
  "select e.cve_region, count(*) from csiexp.genm_expedientes_backup_anterior e where e.cve_region in (5,6,17) group by 1 order by 1")
q("sentencias vigentes por tipo de dato: ¿cve_sentido de otras salas existe en clac_sentidos?",
  "select (select count(*) from csiexp.clac_sentidos) filas_clac_sentidos, (select count(distinct cve_sentido) from csiexp.cprm_sentencias) sentidos_distintos_en_sentencias, "
  "(select count(distinct s.cve_sentido) from csiexp.cprm_sentencias s join csiexp.clac_sentidos c using (cve_sentido)) sentidos_con_catalogo")
