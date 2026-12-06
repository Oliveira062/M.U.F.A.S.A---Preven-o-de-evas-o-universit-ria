CREATE TABLE IF NOT EXISTS simulacao_relogio (
    id               SMALLINT PRIMARY KEY CHECK (id = 1),
    inicio_real      TIMESTAMPTZ NOT NULL,
    inicio_simulado  TIMESTAMPTZ NOT NULL,
    velocidade       NUMERIC(10,2) NOT NULL CHECK (velocidade > 0 AND velocidade <= 100000),
    pausado_em       TIMESTAMPTZ,
    atualizado_em    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS simulacao_estado (
    id               SMALLINT PRIMARY KEY CHECK (id = 1),
    semente          INTEGER NOT NULL,
    inicio_letivo    DATE NOT NULL,
    fim_letivo       DATE NOT NULL,
    proximo_passo    TIMESTAMPTZ NOT NULL,
    situacao         VARCHAR(12) NOT NULL DEFAULT 'PREPARADA'
                     CHECK (situacao IN ('PREPARADA', 'RODANDO', 'CONCLUIDA')),
    preparada_em     TIMESTAMPTZ NOT NULL DEFAULT now(),
    atualizado_em    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS simulacao_alunos (
    id_aluno             VARCHAR(255) PRIMARY KEY REFERENCES alunos(id_aluno),
    persona              VARCHAR(20) NOT NULL,
    persona_inicial      VARCHAR(20) NOT NULL,
    engajamento          NUMERIC(5,3) NOT NULL,
    habilidade           NUMERIC(4,2) NOT NULL,
    queda_em             DATE,
    choque_ate           DATE,
    choque_causa         VARCHAR(20),
    evadiu_em            DATE,
    intervencoes         INTEGER NOT NULL DEFAULT 0,
    primeira_intervencao DATE
);

CREATE TABLE IF NOT EXISTS simulacao_matriculas (
    id_matricula     VARCHAR(255) PRIMARY KEY REFERENCES matriculas(id_matricula),
    id_aluno         VARCHAR(255) NOT NULL,
    dias_aula        SMALLINT[] NOT NULL,
    aulas            INTEGER NOT NULL DEFAULT 0,
    presencas        INTEGER NOT NULL DEFAULT 0,
    soma_atividades  NUMERIC NOT NULL DEFAULT 0,
    qtd_atividades   INTEGER NOT NULL DEFAULT 0,
    ultima_presenca  DATE
);

CREATE INDEX IF NOT EXISTS ix_simulacao_matriculas_aluno ON simulacao_matriculas (id_aluno);

CREATE TABLE IF NOT EXISTS simulacao_metricas (
    dia              DATE PRIMARY KEY,
    momento_real     TIMESTAMPTZ NOT NULL DEFAULT now(),
    dados            JSONB NOT NULL
);

CREATE TABLE IF NOT EXISTS simulacao_eventos (
    id_evento        BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    dia              DATE NOT NULL,
    momento_real     TIMESTAMPTZ NOT NULL DEFAULT now(),
    tipo             VARCHAR(30) NOT NULL,
    descricao        VARCHAR(400) NOT NULL
);

CREATE INDEX IF NOT EXISTS ix_simulacao_eventos_dia ON simulacao_eventos (dia DESC, id_evento DESC);

ALTER TABLE simulacao_relogio OWNER TO mufasa_dono;
ALTER TABLE simulacao_estado OWNER TO mufasa_dono;
ALTER TABLE simulacao_alunos OWNER TO mufasa_dono;
ALTER TABLE simulacao_matriculas OWNER TO mufasa_dono;
ALTER TABLE simulacao_metricas OWNER TO mufasa_dono;
ALTER TABLE simulacao_eventos OWNER TO mufasa_dono;

GRANT SELECT ON simulacao_relogio TO mufasa_api, mufasa_chat, mufasa_calculo;
GRANT UPDATE (inicio_real, inicio_simulado, velocidade, pausado_em, atualizado_em) ON simulacao_relogio TO mufasa_api;
GRANT SELECT ON simulacao_estado, simulacao_alunos, simulacao_metricas, simulacao_eventos TO mufasa_api;
