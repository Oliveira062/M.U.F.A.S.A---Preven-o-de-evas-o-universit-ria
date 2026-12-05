ALTER TABLE notificacoes ADD COLUMN IF NOT EXISTS quantidade INTEGER NOT NULL DEFAULT 1;
ALTER TABLE notificacoes ADD COLUMN IF NOT EXISTS itens JSONB NOT NULL DEFAULT '{}'::jsonb;
ALTER TABLE notificacoes ADD COLUMN IF NOT EXISTS atualizada_em TIMESTAMPTZ;
UPDATE notificacoes SET atualizada_em = criada_em WHERE atualizada_em IS NULL;
CREATE INDEX IF NOT EXISTS ix_notificacoes_grupo ON notificacoes (id_usuario, tipo, titulo, atualizada_em DESC)
    WHERE lida_em IS NULL;

CREATE OR REPLACE FUNCTION notificacao_itens(p_texto TEXT) RETURNS JSONB
LANGUAGE plpgsql IMMUTABLE SET search_path = public, pg_temp AS $$
DECLARE
    resultado JSONB := '{}'::jsonb;
    par TEXT[];
    nivel TEXT;
BEGIN
    FOR par IN SELECT regexp_matches(p_texto, '(\d+) (Crítico|Alto|Moderado|Baixo)', 'g') LOOP
        resultado := resultado || jsonb_build_object(par[2], COALESCE((resultado->>par[2])::int, 0) + par[1]::int);
    END LOOP;
    IF resultado = '{}'::jsonb THEN
        nivel := substring(p_texto FROM '(?i)(crítico|alto|moderado|baixo)');
        IF nivel IS NOT NULL THEN
            resultado := jsonb_build_object(initcap(nivel), 1);
        END IF;
    END IF;
    RETURN resultado;
END $$;

CREATE OR REPLACE FUNCTION notificar_agrupado(p_usuario BIGINT, p_agora TIMESTAMPTZ, p_tipo VARCHAR, p_titulo VARCHAR,
                                              p_texto VARCHAR, p_id_alerta BIGINT, p_janela_horas INTEGER DEFAULT 12)
RETURNS VOID
LANGUAGE plpgsql SECURITY DEFINER SET search_path = public, pg_temp AS $$
DECLARE
    atual RECORD;
    novos JSONB := notificacao_itens(p_texto);
    soma INTEGER;
    quantidade_nova INTEGER;
    itens_novos JSONB;
    frase TEXT;
    detalhe TEXT;
BEGIN
    soma := COALESCE((SELECT sum(value::int) FROM jsonb_each_text(novos)), 0);
    IF soma = 0 THEN
        soma := 1;
    END IF;
    SELECT id_notificacao, quantidade, itens INTO atual
      FROM notificacoes
     WHERE id_usuario = p_usuario AND tipo = p_tipo AND titulo = p_titulo AND lida_em IS NULL
       AND atualizada_em >= p_agora - make_interval(hours => p_janela_horas)
     ORDER BY atualizada_em DESC
     LIMIT 1
       FOR UPDATE;
    IF NOT FOUND THEN
        INSERT INTO notificacoes (id_usuario, criada_em, atualizada_em, tipo, titulo, texto, id_alerta, quantidade, itens)
        VALUES (p_usuario, p_agora, p_agora, p_tipo, left(p_titulo, 120), left(p_texto, 300), p_id_alerta, soma, novos);
        RETURN;
    END IF;
    quantidade_nova := atual.quantidade + soma;
    SELECT COALESCE(jsonb_object_agg(k, v), '{}'::jsonb) INTO itens_novos
      FROM (SELECT k, sum(v) AS v
              FROM (SELECT key AS k, value::int AS v FROM jsonb_each_text(atual.itens)
                    UNION ALL
                    SELECT key, value::int FROM jsonb_each_text(novos)) x
             GROUP BY k) y;
    frase := CASE
        WHEN p_tipo = 'ALERTA_NOVO' THEN quantidade_nova || ' alunos entraram na fila de alertas'
        WHEN p_tipo = 'PRAZO_VENCIDO' THEN quantidade_nova || ' alertas passaram do prazo sem atendimento registrado'
        WHEN p_tipo = 'ALERTA_NIVEL' THEN quantidade_nova || ' alunos sob sua responsabilidade mudaram de nível'
        WHEN p_titulo = 'Alerta atribuído a você' THEN quantidade_nova || ' alertas foram atribuídos a você'
        WHEN p_titulo = 'Encaminhamento registrado' THEN quantidade_nova || ' encaminhamentos foram registrados'
        WHEN p_titulo = 'Novo agendamento' THEN quantidade_nova || ' novos agendamentos'
        ELSE quantidade_nova || ' avisos do mesmo tipo'
    END;
    SELECT string_agg(v || ' ' || k, ', ' ORDER BY array_position(ARRAY['Crítico','Alto','Moderado','Baixo'], k))
      INTO detalhe
      FROM (SELECT key AS k, value AS v FROM jsonb_each_text(itens_novos)) z;
    UPDATE notificacoes
       SET quantidade = quantidade_nova, itens = itens_novos, atualizada_em = p_agora, id_alerta = NULL,
           texto = left(frase || COALESCE(': ' || detalhe, '') || '. Toque para ver a lista.', 300)
     WHERE id_notificacao = atual.id_notificacao;
END $$;

ALTER FUNCTION notificacao_itens(TEXT) OWNER TO mufasa_dono;
ALTER FUNCTION notificar_agrupado(BIGINT, TIMESTAMPTZ, VARCHAR, VARCHAR, VARCHAR, BIGINT, INTEGER) OWNER TO mufasa_dono;
REVOKE ALL ON FUNCTION notificar_agrupado(BIGINT, TIMESTAMPTZ, VARCHAR, VARCHAR, VARCHAR, BIGINT, INTEGER) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION notificar_agrupado(BIGINT, TIMESTAMPTZ, VARCHAR, VARCHAR, VARCHAR, BIGINT, INTEGER)
    TO mufasa_api, mufasa_calculo;
