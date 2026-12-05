ALTER TABLE fila_recalculo ADD COLUMN IF NOT EXISTS tentativas INTEGER NOT NULL DEFAULT 0;
ALTER TABLE fila_recalculo ADD COLUMN IF NOT EXISTS disponivel_em TIMESTAMPTZ NOT NULL DEFAULT now();
ALTER TABLE fila_recalculo ADD COLUMN IF NOT EXISTS ultimo_erro VARCHAR(200);
CREATE INDEX IF NOT EXISTS ix_fila_recalculo_disponivel ON fila_recalculo (disponivel_em, enfileirado_em);

CREATE TABLE IF NOT EXISTS fila_recalculo_erros (
    id_erro       BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_aluno      VARCHAR(255) NOT NULL REFERENCES alunos(id_aluno),
    motivo        VARCHAR(40)  NOT NULL,
    tentativas    INTEGER      NOT NULL,
    erro          VARCHAR(200) NOT NULL,
    registrado_em TIMESTAMPTZ  NOT NULL DEFAULT now(),
    resolvido_em  TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS ix_fila_erros_abertos ON fila_recalculo_erros (registrado_em) WHERE resolvido_em IS NULL;
ALTER TABLE fila_recalculo_erros OWNER TO mufasa_dono;

CREATE OR REPLACE FUNCTION enfileirar_recalculo() RETURNS trigger
LANGUAGE plpgsql SECURITY DEFINER SET search_path = public, pg_temp AS $$
DECLARE
    aluno VARCHAR;
BEGIN
    aluno := CASE WHEN TG_OP = 'DELETE' THEN OLD.id_aluno ELSE NEW.id_aluno END;
    INSERT INTO fila_recalculo (id_aluno, motivo) VALUES (aluno, TG_TABLE_NAME)
    ON CONFLICT (id_aluno) DO UPDATE SET motivo = EXCLUDED.motivo, enfileirado_em = now(), disponivel_em = now(),
                                        tentativas = 0, ultimo_erro = NULL;
    PERFORM pg_notify('mufasa_recalculo', '');
    RETURN NULL;
END $$;
ALTER FUNCTION enfileirar_recalculo() OWNER TO mufasa_dono;

GRANT UPDATE (tentativas, disponivel_em, ultimo_erro) ON fila_recalculo TO mufasa_calculo;
GRANT SELECT, INSERT ON fila_recalculo_erros TO mufasa_calculo;
GRANT SELECT, UPDATE (resolvido_em) ON fila_recalculo_erros TO mufasa_api;
GRANT USAGE ON SEQUENCE fila_recalculo_erros_id_erro_seq TO mufasa_calculo;
