CREATE OR REPLACE VIEW vw_chat_cruzamento WITH (security_barrier = true) AS
SELECT b.id_aluno, b.id_curso, b.semestre_atual, b.nivel_risco, s.score,
       b.frequencia_pct, b.media_atual, b.faltas_total, b.atividades_pendentes,
       se.distancia_km, se.tempo_deslocamento_min, se.renda_familiar_mensal, se.renda_per_capita,
       se.horas_trabalho_dia, se.horas_estudo_semana
  FROM vw_chat_busca_alunos b
  LEFT JOIN vw_score_atual s ON s.id_aluno = b.id_aluno
  LEFT JOIN socioeconomico se ON se.id_aluno = b.id_aluno;

CREATE OR REPLACE VIEW vw_chat_risco_turma WITH (security_barrier = true) AS
SELECT t.id_turma, mt.nome AS disciplina, t.periodo_letivo, t.id_professor, a.id_curso,
       count(*) AS alunos,
       count(*) FILTER (WHERE s.nivel = 'CRITICO') AS criticos,
       count(*) FILTER (WHERE s.nivel = 'ALTO') AS altos,
       round(avg(s.score)) AS score_medio
  FROM matriculas m
  JOIN turmas t ON t.id_turma = m.id_turma
  JOIN materias mt ON mt.id_materia = t.id_materia
  JOIN alunos a ON a.id_aluno = m.id_aluno
  LEFT JOIN vw_score_atual s ON s.id_aluno = m.id_aluno AND s.nivel <> 'INDETERMINADO'
 GROUP BY t.id_turma, mt.nome, t.periodo_letivo, t.id_professor, a.id_curso;

ALTER VIEW vw_chat_cruzamento OWNER TO mufasa_dono;
ALTER VIEW vw_chat_risco_turma OWNER TO mufasa_dono;
GRANT SELECT ON vw_chat_cruzamento, vw_chat_risco_turma TO mufasa_chat;
