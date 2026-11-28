-- Definición real obtenida de pg_matviews (csiexp.matvw_expedientes_todos)
 SELECT 'SICJ_FISICO'::text AS origen_sistema,
    e.num_expediente,
    e.ejercicio,
    e.fec_ingreso,
    e.cve_region,
    COALESCE(TRIM(BOTH FROM r.descripcion), ('Región '::text || (e.cve_region)::text)) AS nombre_region,
    e.cve_sala,
    COALESCE(TRIM(BOTH FROM s.descripcion), ('Sala '::text || (e.cve_sala)::text)) AS nombre_sala,
    e.actor,
    e.rep_legal,
    e.autemisora,
    COALESCE(TRIM(BOTH FROM sup.descripcion), ''::text) AS autoridad_superior,
    e.resolucion_imp,
    e.cuantia,
        CASE
            WHEN (e.est_suma = 1) THEN 'Vía Sumaria'::text
            ELSE 'Vía Ordinaria'::text
        END AS via_tramitacion,
    TRIM(BOTH FROM concat_ws(' '::text, mag.nombre, mag.ap_paterno, mag.ap_materno)) AS magistrado,
    COALESCE(l.descripcion, ((e.cve_ley)::text)::character varying, ''::character varying) AS ley,
    COALESCE(m.descripcion, ((e.cve_materia)::text)::character varying, ''::character varying) AS materia,
    COALESCE(NULLIF(TRIM(BOTH FROM v."num_DocMB"), ''::text), NULLIF(TRIM(BOTH FROM e.observaciones), ''::text), ''::text) AS boletin,
        CASE
            WHEN (t_baja.desc_movto IS NOT NULL) THEN (('Concluido ('::text || TRIM(BOTH FROM t_baja.desc_movto)) || ')'::text)
            WHEN ((e.terminacion IS NOT NULL) AND (TRIM(BOTH FROM e.terminacion) <> ''::text)) THEN (('Concluido ('::text || TRIM(BOTH FROM e.terminacion)) || ')'::text)
            WHEN (t_alta.desc_movto IS NOT NULL) THEN (('En trámite ('::text || TRIM(BOTH FROM t_alta.desc_movto)) || ')'::text)
            WHEN (e.est_validado = 1) THEN 'En trámite (Validado)'::text
            ELSE 'En trámite'::text
        END AS estado_tramite,
    COALESCE(NULLIF(TRIM(BOTH FROM t_baja.desc_movto), ''::text), NULLIF(TRIM(BOTH FROM e.terminacion), ''::text), ''::text) AS sentencia,
    COALESCE(to_char(v."fec_MB", 'YYYY-MM-DD'::text), ''::text) AS fecha_sentencia,
    COALESCE(v."cant_Amp", 0) AS amparos,
    COALESCE(v."cant_Rev", 0) AS revisiones,
    COALESCE(v."cant_Que", 0) AS quejas,
    COALESCE(tr.total_acuerdos, 0) AS total_acuerdos,
    COALESCE(to_char(tr.fecha_ultimo_tramite, 'YYYY-MM-DD'::text), ''::text) AS fecha_ultimo_tramite,
    COALESCE(tr.tuvo_suspension, 0) AS tuvo_suspension,
    COALESCE(TRIM(BOTH FROM sentido.descripcion), ''::text) AS sentido_sentencia,
    COALESCE(sent.sintesis_sentencia, ''::text) AS sintesis_sentencia,
    COALESCE(TRIM(BOTH FROM sent.num_sentencia), ''::text) AS num_sentencia,
    COALESCE(sent.est_condena, (0)::smallint) AS tuvo_condena,
    COALESCE(TRIM(BOTH FROM clac_acu.descripcion), ''::text) AS tipo_ultimo_acuerdo,
    COALESCE(acu.sintesis_ultimo_acuerdo, ''::text) AS sintesis_ultimo_acuerdo,
    COALESCE(TRIM(BOTH FROM acu.oficio_ultimo_acuerdo), ''::text) AS oficio_ultimo_acuerdo,
    COALESCE(acum.es_acumulado, 0) AS es_acumulado,
    COALESCE(acum.expedientes_acumulados, ''::text) AS expedientes_acumulados
   FROM (((((((((((((((csiexp.genm_expedientes_backup_anterior e
     LEFT JOIN csiexp.clac_regiones r ON ((r.cve_region = e.cve_region)))
     LEFT JOIN csiexp.clac_salas s ON (((s.cve_region = e.cve_region) AND (s.cve_sala = e.cve_sala))))
     LEFT JOIN csiexp.clac_magistrados mag ON (((mag.cve_region = e.cve_region) AND (mag.cve_sala = e.cve_sala) AND (mag.cve_mag = e.cve_mag))))
     LEFT JOIN csiexp.clac_autsuperiores sup ON ((sup.cve_autsuperior = e.cve_autsuperior)))
     LEFT JOIN csiexp.clac_leyes l ON ((l.cve_ley = e.cve_ley)))
     LEFT JOIN csiexp.clac_materias m ON ((m.cve_materia = e.cve_materia)))
     LEFT JOIN csiexp.genm_exp_vivos_backup_anterior v ON (((v.num_expediente)::text = (e.num_expediente)::text)))
     LEFT JOIN csiexp.admm_tramites t_alta ON ((t_alta.cve_movto = v."cve_MA")))
     LEFT JOIN csiexp.admm_tramites t_baja ON ((t_baja.cve_movto = v."cve_MB")))
     LEFT JOIN ( SELECT t.num_expediente,
            (count(*))::integer AS total_acuerdos,
            max(COALESCE(t.fec_mb, t.fec_ma)) AS fecha_ultimo_tramite,
            max(
                CASE
                    WHEN ((t.cve_ma = ANY (ARRAY[44, 144])) OR (t.cve_mb = ANY (ARRAY[44, 144]))) THEN 1
                    ELSE 0
                END) AS tuvo_suspension
           FROM csiexp.genm_exp_tramites_backup_anterior t
          GROUP BY t.num_expediente) tr ON (((tr.num_expediente)::text = (e.num_expediente)::text)))
     LEFT JOIN ( SELECT DISTINCT ON (cprm_sentencias_backup_anterior.num_expediente) cprm_sentencias_backup_anterior.num_expediente,
            cprm_sentencias_backup_anterior.num_sentencia,
            cprm_sentencias_backup_anterior.cve_sentido,
            cprm_sentencias_backup_anterior.fec_sentencia,
            COALESCE(NULLIF(TRIM(BOTH FROM cprm_sentencias_backup_anterior.sintesis), ''::text), NULLIF(TRIM(BOTH FROM cprm_sentencias_backup_anterior.descripcion), ''::text), ''::text) AS sintesis_sentencia,
            cprm_sentencias_backup_anterior.est_condena
           FROM csiexp.cprm_sentencias_backup_anterior
          ORDER BY cprm_sentencias_backup_anterior.num_expediente, cprm_sentencias_backup_anterior.fec_sentencia DESC NULLS LAST, cprm_sentencias_backup_anterior.no_entrada DESC) sent ON (((sent.num_expediente)::text = (e.num_expediente)::text)))
     LEFT JOIN csiexp.clac_sentidos sentido ON ((sentido.cve_sentido = sent.cve_sentido)))
     LEFT JOIN ( SELECT DISTINCT ON (cprm_acuerdos_backup_anterior.num_expediente) cprm_acuerdos_backup_anterior.num_expediente,
            cprm_acuerdos_backup_anterior.acuerdo,
            cprm_acuerdos_backup_anterior.num_oficio AS oficio_ultimo_acuerdo,
            cprm_acuerdos_backup_anterior.fec_documento AS fec_ultimo_acuerdo,
            COALESCE(NULLIF(TRIM(BOTH FROM cprm_acuerdos_backup_anterior.sintesis), ''::text), ''::text) AS sintesis_ultimo_acuerdo
           FROM csiexp.cprm_acuerdos_backup_anterior
          ORDER BY cprm_acuerdos_backup_anterior.num_expediente, cprm_acuerdos_backup_anterior.fec_documento DESC NULLS LAST, cprm_acuerdos_backup_anterior.num_entrada DESC) acu ON (((acu.num_expediente)::text = (e.num_expediente)::text)))
     LEFT JOIN csiexp.clac_acuerdos clac_acu ON ((clac_acu.acuerdo = acu.acuerdo)))
     LEFT JOIN ( SELECT genm_exp_acumulado_backup_anterior.num_expediente,
            1 AS es_acumulado,
            string_agg(TRIM(BOTH FROM genm_exp_acumulado_backup_anterior.num_exp_acumulado), ', '::text ORDER BY genm_exp_acumulado_backup_anterior.fec_acumulacion DESC) AS expedientes_acumulados
           FROM csiexp.genm_exp_acumulado_backup_anterior
          GROUP BY genm_exp_acumulado_backup_anterior.num_expediente) acum ON (((acum.num_expediente)::text = (e.num_expediente)::text)))
UNION ALL
 SELECT 'SJL_LINEA'::text AS origen_sistema,
    sjl.num_expediente,
    sjl.ejercicio,
    sjl.fec_ingreso,
    sjl.cve_region,
    'SALA ESPECIALIZADA EN JUICIO EN LÍNEA'::text AS nombre_region,
    sjl.cve_sala,
    COALESCE((sjl.datos_crudos_sjl ->> 'sala'::text), 'Sala de Juicio en LíNEA'::text) AS nombre_sala,
    sjl.actor,
    sjl.rep_legal,
    sjl.autemisora,
    COALESCE((sjl.datos_crudos_sjl ->> 'parteDemandada'::text), sjl.autemisora) AS autoridad_superior,
    sjl.resolucion_imp,
    (NULLIF(regexp_replace((sjl.datos_crudos_sjl ->> 'cuantia'::text), '[^0-9.]'::text, ''::text, 'g'::text), ''::text))::numeric AS cuantia,
    COALESCE((sjl.datos_crudos_sjl ->> 'viaSubstanciacion'::text), 'Vía Ordinaria'::text) AS via_tramitacion,
    COALESCE((sjl.datos_crudos_sjl ->> 'ponencia'::text), ''::text) AS magistrado,
    sjl.ley,
    sjl.materia,
    COALESCE(NULLIF(sjl.observaciones, ''::text), (sjl.num_doc)::text, ''::text) AS boletin,
    COALESCE(sjl.estado_tramite, 'En trámite'::text) AS estado_tramite,
    COALESCE(sjl.sentencia, ''::text) AS sentencia,
    COALESCE(to_char(sjl.fec_sentencia, 'YYYY-MM-DD'::text), ''::text) AS fecha_sentencia,
    COALESCE(sjl.cant_amp, 0) AS amparos,
    COALESCE(sjl.cant_rev, 0) AS revisiones,
    COALESCE(sjl.cant_que, 0) AS quejas,
    COALESCE(sjl_agg.total_acuerdos, 1) AS total_acuerdos,
    COALESCE(to_char(sjl_agg.fecha_ultimo_tramite, 'YYYY-MM-DD'::text), ''::text) AS fecha_ultimo_tramite,
    COALESCE(sjl_agg.tuvo_suspension, 0) AS tuvo_suspension,
    COALESCE(sjl.sentencia, ''::text) AS sentido_sentencia,
    ''::text AS sintesis_sentencia,
    ''::text AS num_sentencia,
    (0)::smallint AS tuvo_condena,
    ''::text AS tipo_ultimo_acuerdo,
    ''::text AS sintesis_ultimo_acuerdo,
    ''::text AS oficio_ultimo_acuerdo,
    0 AS es_acumulado,
    ''::text AS expedientes_acumulados
   FROM (( SELECT DISTINCT ON (s.num_expediente) s.id_mongo,
            s.num_expediente,
            s.num_doc,
            s.ejercicio,
            s.fec_ingreso,
            s.cve_region,
            s.cve_sala,
            s.actor,
            s.rep_legal,
            s.autemisora,
            s.resolucion_imp,
            s.cve_ley,
            s.cve_materia,
            s.ley,
            s.materia,
            s.observaciones,
            s.terminacion,
            s.estado_tramite,
            s.sentencia,
            s.fec_sentencia,
            s.cant_amp,
            s.cant_rev,
            s.cant_que,
            s.datos_crudos_sjl,
            s.fec_sincronizacion
           FROM csiexp.genm_expedientes_sjl s
          ORDER BY s.num_expediente, s.fec_ingreso DESC NULLS LAST) sjl
     LEFT JOIN ( SELECT s2.num_expediente,
            (count(*))::integer AS total_acuerdos,
            max(COALESCE(s2.fec_sentencia, s2.fec_ingreso)) AS fecha_ultimo_tramite,
            max(
                CASE
                    WHEN (lower(COALESCE((s2.datos_crudos_sjl ->> 'suspensionMedidasCautelares'::text), ''::text)) = ANY (ARRAY['si'::text, 'sí'::text, '1'::text, 'true'::text])) THEN 1
                    ELSE 0
                END) AS tuvo_suspension
           FROM csiexp.genm_expedientes_sjl s2
          GROUP BY s2.num_expediente) sjl_agg ON (((sjl_agg.num_expediente)::text = (sjl.num_expediente)::text)));
