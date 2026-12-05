CREATE TABLE IF NOT EXISTS jornada_aluno (
    id_aluno         VARCHAR(255) PRIMARY KEY REFERENCES alunos(id_aluno),
    xp_total         INTEGER      NOT NULL DEFAULT 0 CHECK (xp_total >= 0),
    nivel            SMALLINT     NOT NULL DEFAULT 1,
    nivel_visto      SMALLINT     NOT NULL DEFAULT 1,
    ofensiva         SMALLINT     NOT NULL DEFAULT 0,
    melhor_ofensiva  SMALLINT     NOT NULL DEFAULT 0,
    visual           JSONB        NOT NULL DEFAULT '{}'::jsonb,
    oculta           BOOLEAN      NOT NULL DEFAULT FALSE,
    visto_em         TIMESTAMPTZ,
    atualizado_em    TIMESTAMPTZ  NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS jornada_eventos (
    id_evento      BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_aluno       VARCHAR(255) NOT NULL REFERENCES alunos(id_aluno),
    chave          VARCHAR(80)  NOT NULL,
    tipo           VARCHAR(30)  NOT NULL,
    xp             SMALLINT     NOT NULL CHECK (xp >= 0),
    descricao      VARCHAR(200) NOT NULL,
    ocorrido_em    DATE         NOT NULL,
    versao_regras  SMALLINT     NOT NULL DEFAULT 1,
    registrado_em  TIMESTAMPTZ  NOT NULL DEFAULT now(),
    CONSTRAINT ux_jornada_eventos UNIQUE (id_aluno, chave)
);
CREATE INDEX IF NOT EXISTS ix_jornada_eventos_data ON jornada_eventos (id_aluno, ocorrido_em DESC);

CREATE TABLE IF NOT EXISTS jornada_conquistas (
    id_aluno   VARCHAR(255) NOT NULL REFERENCES alunos(id_aluno),
    codigo     VARCHAR(30)  NOT NULL,
    obtida_em  TIMESTAMPTZ  NOT NULL DEFAULT now(),
    PRIMARY KEY (id_aluno, codigo)
);

CREATE TABLE IF NOT EXISTS jornada_missoes (
    id_missao     BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_aluno      VARCHAR(255) NOT NULL REFERENCES alunos(id_aluno),
    semana        DATE         NOT NULL,
    ordem         SMALLINT     NOT NULL,
    codigo        VARCHAR(30)  NOT NULL,
    titulo        VARCHAR(200) NOT NULL,
    alvo          JSONB        NOT NULL DEFAULT '{}'::jsonb,
    xp            SMALLINT     NOT NULL CHECK (xp >= 0),
    concluida_em  DATE,
    CONSTRAINT ux_jornada_missoes UNIQUE (id_aluno, semana, ordem)
);

CREATE TABLE IF NOT EXISTS jornada_lembretes (
    id_aluno    VARCHAR(255) NOT NULL REFERENCES alunos(id_aluno),
    chave       VARCHAR(80)  NOT NULL,
    enviado_em  TIMESTAMPTZ  NOT NULL DEFAULT now(),
    PRIMARY KEY (id_aluno, chave)
);

CREATE TABLE IF NOT EXISTS jornada_execucoes (
    dia           DATE        PRIMARY KEY,
    alunos        INTEGER     NOT NULL DEFAULT 0,
    lembretes     INTEGER     NOT NULL DEFAULT 0,
    executada_em  TIMESTAMPTZ NOT NULL DEFAULT now()
);

ALTER TABLE jornada_aluno OWNER TO mufasa_dono;
ALTER TABLE jornada_eventos OWNER TO mufasa_dono;
ALTER TABLE jornada_conquistas OWNER TO mufasa_dono;
ALTER TABLE jornada_missoes OWNER TO mufasa_dono;
ALTER TABLE jornada_lembretes OWNER TO mufasa_dono;
ALTER TABLE jornada_execucoes OWNER TO mufasa_dono;

GRANT SELECT ON atividades_aluno TO mufasa_api;
GRANT SELECT, INSERT ON jornada_eventos, jornada_conquistas TO mufasa_api;
GRANT SELECT, INSERT, UPDATE ON jornada_aluno TO mufasa_api;
GRANT SELECT, INSERT ON jornada_missoes TO mufasa_api;
GRANT UPDATE (concluida_em) ON jornada_missoes TO mufasa_api;

GRANT SELECT (id_atividade, id_aluno, id_turma, titulo, prazo_em, entregue_em) ON atividades_aluno TO mufasa_calculo;
GRANT SELECT (id_agendamento, id_aluno, inicio, situacao) ON agendamentos TO mufasa_calculo;
GRANT SELECT (id_aluno, situacao_vinculo) ON alunos TO mufasa_calculo;
GRANT SELECT (id_aluno) ON usuarios TO mufasa_calculo;
GRANT SELECT, INSERT ON jornada_eventos, jornada_conquistas, jornada_lembretes, jornada_execucoes TO mufasa_calculo;
GRANT SELECT, INSERT, UPDATE ON jornada_aluno TO mufasa_calculo;
GRANT SELECT, INSERT ON jornada_missoes TO mufasa_calculo;
GRANT UPDATE (concluida_em) ON jornada_missoes TO mufasa_calculo;
GRANT UPDATE (alunos, lembretes, executada_em) ON jornada_execucoes TO mufasa_calculo;

ALTER TABLE notificacoes DROP CONSTRAINT IF EXISTS notificacoes_tipo_check;
ALTER TABLE notificacoes ADD CONSTRAINT notificacoes_tipo_check CHECK (tipo IN (
    'ALERTA_NOVO', 'ALERTA_NIVEL', 'ALERTA_ATRIBUIDO', 'PRAZO_VENCIDO', 'DIVERGENCIA', 'PARAMETRO', 'CARGA',
    'TAREFA_DADOS', 'RESUMO_DIARIO', 'JORNADA'));
