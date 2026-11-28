"""Cobertura POTENCIAL si la vista se reconstruyera con las tablas vigentes (solo lectura).

Cuenta, sobre las tablas base vigentes de QA, cuántos expedientes de genm_expedientes tendrían datos de
vivos, trámites, sentencias, acuerdos y acumulados, y qué significan los códigos cve_MB. No modifica nada.
"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from db import conectar, consultar
conn = conectar(statement_timeout_s=900)
def q(t, sql, n=30):
    print(f"\n## {t}")
    try:
        c, f = consultar(conn, sql); print(' | '.join(c))
        for r in f[:n]: print(' | '.join(str(x) for x in r))
    except Exception as e:
        conn.rollback(); print('ERROR', str(e).splitlines()[0])

E = "(select distinct num_expediente from csiexp.genm_expedientes)"
q("Cobertura potencial (expedientes distintos de genm_expedientes con dato en cada tabla vigente)",
  f"select (select count(*) from {E} e) exp_distintos, "
  f"(select count(*) from {E} e join (select distinct num_expediente from csiexp.genm_exp_vivos) x using (num_expediente)) con_vivos, "
  f"(select count(*) from {E} e join (select distinct num_expediente from csiexp.genm_exp_tramites) x using (num_expediente)) con_tramites, "
  f"(select count(*) from {E} e join (select distinct num_expediente from csiexp.cprm_sentencias) x using (num_expediente)) con_sentencia, "
  f"(select count(*) from {E} e join (select distinct num_expediente from csiexp.cprm_acuerdos) x using (num_expediente)) con_acuerdos, "
  f"(select count(*) from {E} e join (select distinct num_expediente from csiexp.genm_exp_acumulado) x using (num_expediente)) con_acumulado")
q("vivos: significado de cve_MB (top 15) y si existe en admm_tramites",
  "select v.\"cve_MB\", t.desc_movto, count(*) n from csiexp.genm_exp_vivos v left join csiexp.admm_tramites t on t.cve_movto = v.\"cve_MB\" group by 1,2 order by 3 desc limit 15")
q("vivos: cve_MB sin descripción en admm_tramites",
  "select count(*) filter (where t.cve_movto is null and v.\"cve_MB\" is not null) mb_sin_catalogo, count(*) filter (where v.\"cve_MB\" is null) mb_nulo, count(*) total from csiexp.genm_exp_vivos v left join csiexp.admm_tramites t on t.cve_movto = v.\"cve_MB\"")
q("vivos: contadores en base", "select count(*) filter (where \"cant_Amp\">0) amp, count(*) filter (where \"cant_Rev\">0) rev, count(*) filter (where \"cant_Que\">0) que from csiexp.genm_exp_vivos")
q("genm_expedientes: terminacion / est_validado / est_suma (distribución)",
  "select (terminacion is not null and btrim(terminacion)<>'') con_terminacion, est_validado, est_suma, count(*) from csiexp.genm_expedientes group by 1,2,3 order by 4 desc limit 12")

q("vivos_backup_anterior (tabla que lee la vista hoy): ¿cuántos tienen cve_MB y cuántos enlazan con expedientes_backup?",
  "select count(*) filas, count(*) filter (where \"cve_MB\" is not null) con_mb, "
  "(select count(*) from (select distinct num_expediente from csiexp.genm_exp_vivos_backup_anterior) a join (select distinct num_expediente from csiexp.genm_expedientes_backup_anterior) b using (num_expediente)) enlazan from csiexp.genm_exp_vivos_backup_anterior")
