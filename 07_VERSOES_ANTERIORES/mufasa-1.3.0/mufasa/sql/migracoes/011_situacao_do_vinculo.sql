ALTER TABLE alunos ADD COLUMN IF NOT EXISTS situacao_vinculo VARCHAR(12) NOT NULL DEFAULT 'ATIVO';
ALTER TABLE alunos ADD COLUMN IF NOT EXISTS vinculo_alterado_em TIMESTAMPTZ;
ALTER TABLE alunos DROP CONSTRAINT IF EXISTS ck_alunos_situacao_vinculo;
ALTER TABLE alunos ADD CONSTRAINT ck_alunos_situacao_vinculo
    CHECK (situacao_vinculo IN ('ATIVO', 'TRANCADO', 'EVADIDO', 'TRANSFERIDO', 'CONCLUIDO'));

CREATE OR REPLACE FUNCTION tg_alunos_vinculo()
RETURNS TRIGGER LANGUAGE plpgsql SECURITY DEFINER SET search_path = public, pg_temp AS $$
DECLARE
    alerta RECORD;
    momento TIMESTAMPTZ := COALESCE(NEW.vinculo_alterado_em, now());
BEGIN
    IF NEW.situacao_vinculo = OLD.situacao_vinculo THEN
        RETURN NEW;
    END IF;
    IF NEW.situacao_vinculo <> 'ATIVO' THEN
        DELETE FROM fila_recalculo WHERE id_aluno = NEW.id_aluno;
        FOR alerta IN SELECT id_alerta, tipo FROM alertas WHERE id_aluno = NEW.id_aluno AND situacao <> 'ENCERRADO' LOOP
            UPDATE alertas
               SET situacao = 'ENCERRADO', encerrado_em = momento, atualizado_em = momento,
                   causa = COALESCE(causa, 'NAO_IDENTIFICADA'),
                   desfecho = CASE WHEN alerta.tipo = 'DADOS' THEN 'DADOS_CORRIGIDOS'
                                   WHEN NEW.situacao_vinculo = 'TRANCADO' THEN 'TRANCOU'
                                   WHEN NEW.situacao_vinculo = 'TRANSFERIDO' THEN 'TRANSFERIU'
                                   WHEN NEW.situacao_vinculo = 'EVADIDO' THEN 'EVADIU'
                                   ELSE 'PERMANECEU' END,
                   houve_contato = COALESCE(houve_contato, FALSE),
                   acoes_executadas = COALESCE(acoes_executadas, 'Encerrado automaticamente: vínculo do aluno mudou para '
                                               || lower(NEW.situacao_vinculo) || '.')
             WHERE id_alerta = alerta.id_alerta;
            INSERT INTO alerta_eventos (id_alerta, momento, id_usuario, tipo, descricao)
            VALUES (alerta.id_alerta, momento, NULL, 'ENCERRADO',
                    'Encerrado automaticamente: vínculo do aluno mudou para ' || lower(NEW.situacao_vinculo) || '.');
        END LOOP;
    ELSE
        INSERT INTO fila_recalculo (id_aluno, motivo) VALUES (NEW.id_aluno, 'vinculo_reativado')
        ON CONFLICT (id_aluno) DO UPDATE SET motivo = EXCLUDED.motivo, enfileirado_em = now(), disponivel_em = now(),
                                            tentativas = 0, ultimo_erro = NULL;
        PERFORM pg_notify('mufasa_recalculo', '');
    END IF;
    RETURN NEW;
END $$;
ALTER FUNCTION tg_alunos_vinculo() OWNER TO mufasa_dono;

DROP TRIGGER IF EXISTS tg_alunos_vinculo ON alunos;
CREATE TRIGGER tg_alunos_vinculo BEFORE UPDATE OF situacao_vinculo ON alunos
    FOR EACH ROW EXECUTE FUNCTION tg_alunos_vinculo();

CREATE OR REPLACE VIEW vw_score_atual WITH (security_barrier = true) AS
SELECT DISTINCT ON (s.id_aluno) s.id_score, s.id_aluno, s.score, s.nivel, s.completude, s.fatores_principais,
       s.detalhamento, s.contribuicoes, s.sobreposicao_frequencia, s.recomendacao, s.versao_modelo, s.calculado_em,
       s.nivel_origem, s.motivo_sobreposicao, s.parcial, s.fatores, s.modificadores, s.recomendacoes, s.tendencia,
       s.score_anterior, s.nivel_anterior, s.versao_parametros
  FROM scores_risco s
 WHERE EXISTS (SELECT 1 FROM alunos a WHERE a.id_aluno = s.id_aluno AND a.situacao_vinculo = 'ATIVO')
 ORDER BY s.id_aluno, s.calculado_em DESC, s.id_score DESC;

GRANT SELECT (situacao_vinculo, vinculo_alterado_em) ON alunos TO mufasa_api, mufasa_chat, mufasa_calculo;
GRANT UPDATE (situacao_vinculo, vinculo_alterado_em) ON alunos TO mufasa_api;
