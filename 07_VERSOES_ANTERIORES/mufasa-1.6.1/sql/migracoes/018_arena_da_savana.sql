CREATE TABLE IF NOT EXISTS arena_perfil (
    id_aluno         VARCHAR(255) PRIMARY KEY REFERENCES alunos(id_aluno),
    montagem         JSONB        NOT NULL,
    ciclo            SMALLINT     NOT NULL DEFAULT 1 CHECK (ciclo BETWEEN 1 AND 99),
    eco_publico      BOOLEAN      NOT NULL DEFAULT FALSE,
    tempo_automatico BOOLEAN      NOT NULL DEFAULT FALSE,
    iniciado_em      DATE         NOT NULL,
    ciclo_iniciado_em DATE        NOT NULL,
    historias_vistas JSONB        NOT NULL DEFAULT '[]'::jsonb,
    atualizado_em    TIMESTAMPTZ  NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS arena_vitorias (
    id_aluno     VARCHAR(255) NOT NULL REFERENCES alunos(id_aluno),
    ciclo        SMALLINT     NOT NULL,
    regiao       SMALLINT     NOT NULL CHECK (regiao BETWEEN 1 AND 5),
    etapa        SMALLINT     NOT NULL CHECK (etapa BETWEEN 1 AND 5),
    primeira_em  TIMESTAMPTZ  NOT NULL DEFAULT now(),
    vezes        INTEGER      NOT NULL DEFAULT 1,
    PRIMARY KEY (id_aluno, ciclo, regiao, etapa)
);

CREATE TABLE IF NOT EXISTS arena_lutas (
    id_luta       BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_usuario    BIGINT       NOT NULL REFERENCES usuarios(id_usuario),
    id_aluno      VARCHAR(255) REFERENCES alunos(id_aluno),
    tipo          VARCHAR(10)  NOT NULL CHECK (tipo IN ('trilha', 'chefe', 'duelo')),
    demonstracao  BOOLEAN      NOT NULL DEFAULT FALSE,
    regiao        SMALLINT,
    etapa         SMALLINT,
    ciclo         SMALLINT     NOT NULL DEFAULT 1,
    estado        JSONB        NOT NULL,
    situacao      VARCHAR(12)  NOT NULL DEFAULT 'EM_ANDAMENTO'
                  CHECK (situacao IN ('EM_ANDAMENTO', 'VITORIA', 'DERROTA', 'DESISTENCIA')),
    criada_em     TIMESTAMPTZ  NOT NULL DEFAULT now(),
    encerrada_em  TIMESTAMPTZ
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_arena_luta_ativa ON arena_lutas (id_usuario) WHERE situacao = 'EM_ANDAMENTO';
CREATE INDEX IF NOT EXISTS ix_arena_lutas_aluno ON arena_lutas (id_aluno, criada_em DESC);

ALTER TABLE arena_perfil OWNER TO mufasa_dono;
ALTER TABLE arena_vitorias OWNER TO mufasa_dono;
ALTER TABLE arena_lutas OWNER TO mufasa_dono;

GRANT SELECT, INSERT, UPDATE ON arena_perfil, arena_vitorias, arena_lutas TO mufasa_api;
GRANT SELECT (id_materia, nome) ON materias TO mufasa_api;
