ALTER TABLE jornada_aluno ADD COLUMN IF NOT EXISTS apelido VARCHAR(20);
ALTER TABLE jornada_aluno ADD COLUMN IF NOT EXISTS no_ranking BOOLEAN NOT NULL DEFAULT FALSE;
CREATE UNIQUE INDEX IF NOT EXISTS ux_jornada_aluno_apelido ON jornada_aluno (lower(apelido)) WHERE apelido IS NOT NULL;
CREATE INDEX IF NOT EXISTS ix_atividades_aluno_turma_prazo ON atividades_aluno (id_turma, prazo_em);

GRANT SELECT (id_materia, id_curso) ON materias TO mufasa_calculo;
GRANT SELECT (id_turma, turma, id_professor) ON turmas TO mufasa_calculo;
