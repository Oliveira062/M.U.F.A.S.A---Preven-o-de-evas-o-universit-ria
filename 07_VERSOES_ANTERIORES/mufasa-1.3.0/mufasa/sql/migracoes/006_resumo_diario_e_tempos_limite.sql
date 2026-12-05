ALTER TABLE notificacoes DROP CONSTRAINT IF EXISTS notificacoes_tipo_check;
ALTER TABLE notificacoes ADD CONSTRAINT notificacoes_tipo_check CHECK (tipo IN (
    'ALERTA_NOVO', 'ALERTA_NIVEL', 'ALERTA_ATRIBUIDO', 'PRAZO_VENCIDO', 'DIVERGENCIA', 'PARAMETRO', 'CARGA',
    'TAREFA_DADOS', 'RESUMO_DIARIO'));

CREATE OR REPLACE FUNCTION enviar_resumo_diario(p_agora TIMESTAMPTZ, p_hora_local INTEGER DEFAULT 7)
RETURNS INTEGER
LANGUAGE plpgsql SECURITY DEFINER SET search_path = public, pg_temp AS $$
DECLARE
    hoje DATE := (p_agora AT TIME ZONE 'America/Sao_Paulo')::date;
    pessoa RECORD;
    enviados INTEGER := 0;
    abertos INTEGER;
    vencendo INTEGER;
    vencidos INTEGER;
    sem_resp INTEGER;
    texto TEXT;
BEGIN
    IF extract(hour FROM p_agora AT TIME ZONE 'America/Sao_Paulo') < p_hora_local THEN
        RETURN 0;
    END IF;
    FOR pessoa IN
        SELECT u.id_usuario, u.perfil, u.id_curso FROM usuarios u
         WHERE u.ativo AND u.perfil IN ('NUCLEO_APOIO', 'COORDENACAO') AND u.id_curso IS NOT NULL
           AND NOT EXISTS (SELECT 1 FROM notificacoes n WHERE n.id_usuario = u.id_usuario AND n.tipo = 'RESUMO_DIARIO'
                              AND (n.criada_em AT TIME ZONE 'America/Sao_Paulo')::date = hoje)
    LOOP
        SELECT count(*),
               count(*) FILTER (WHERE a.primeira_acao_em IS NULL AND a.prazo_em BETWEEN p_agora AND p_agora + interval '24 hours'),
               count(*) FILTER (WHERE a.primeira_acao_em IS NULL AND a.prazo_em < p_agora),
               count(*) FILTER (WHERE a.id_responsavel IS NULL)
          INTO abertos, vencendo, vencidos, sem_resp
          FROM alertas a JOIN alunos al ON al.id_aluno = a.id_aluno
         WHERE a.situacao <> 'ENCERRADO' AND a.tipo = 'PEDAGOGICO'
           AND (pessoa.perfil = 'COORDENACAO' AND al.id_curso = pessoa.id_curso
                OR pessoa.perfil = 'NUCLEO_APOIO' AND a.id_responsavel = pessoa.id_usuario);
        IF abertos = 0 THEN
            CONTINUE;
        END IF;
        texto := CASE WHEN pessoa.perfil = 'COORDENACAO'
            THEN abertos || ' alertas ativos no curso, ' || sem_resp || ' sem responsável, '
            ELSE abertos || ' alertas com você, ' END
            || vencendo || ' vencem nas próximas 24 horas e ' || vencidos || ' já passaram do prazo.';
        INSERT INTO notificacoes (id_usuario, criada_em, atualizada_em, tipo, titulo, texto)
        VALUES (pessoa.id_usuario, p_agora, p_agora, 'RESUMO_DIARIO', 'Resumo do dia', left(texto, 300));
        enviados := enviados + 1;
    END LOOP;
    RETURN enviados;
END $$;
ALTER FUNCTION enviar_resumo_diario(TIMESTAMPTZ, INTEGER) OWNER TO mufasa_dono;
REVOKE ALL ON FUNCTION enviar_resumo_diario(TIMESTAMPTZ, INTEGER) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION enviar_resumo_diario(TIMESTAMPTZ, INTEGER) TO mufasa_calculo;
GRANT SELECT (id_usuario, perfil, id_curso, ativo) ON usuarios TO mufasa_dono;

ALTER ROLE mufasa_api SET statement_timeout = '10s';
ALTER ROLE mufasa_calculo SET statement_timeout = '120s';
ALTER ROLE mufasa_api SET idle_in_transaction_session_timeout = '60s';
ALTER ROLE mufasa_calculo SET idle_in_transaction_session_timeout = '300s';
