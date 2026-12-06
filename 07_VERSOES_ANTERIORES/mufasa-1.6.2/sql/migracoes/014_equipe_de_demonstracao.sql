INSERT INTO usuarios (login, senha_hash, perfil, id_professor, nome, deve_trocar_senha, termo_versao, termo_aceito_em, demonstracao)
SELECT lower(p.id_professor), '$2b$12$F6993jnc4.rJfwcmuBgG4.8epbnhtYabVyDjz.zX6iZOZn/f42BC2', 'DOCENTE', p.id_professor, p.nome, FALSE, '1.0', now(), TRUE
  FROM professores p
ON CONFLICT (login) DO NOTHING;

INSERT INTO usuarios (login, senha_hash, perfil, id_curso, nome, deve_trocar_senha, termo_versao, termo_aceito_em, demonstracao)
SELECT n.login, n.senha_hash, n.perfil, c.id_curso, n.nome, FALSE, '1.0', now(), TRUE
  FROM (VALUES
('nae3.demo', '$2b$12$JBz9SJg2h3ZmpdhcrBEdu.6wH/1rRqYx8L0wjFb3SMw1MLqYcgokW', 'NUCLEO_APOIO', 'Ana Paula Ramos (núcleo de apoio)'),
('nae4.demo', '$2b$12$JBz9SJg2h3ZmpdhcrBEdu.6wH/1rRqYx8L0wjFb3SMw1MLqYcgokW', 'NUCLEO_APOIO', 'Bruno Tavares Lins (núcleo de apoio)'),
('nae5.demo', '$2b$12$JBz9SJg2h3ZmpdhcrBEdu.6wH/1rRqYx8L0wjFb3SMw1MLqYcgokW', 'NUCLEO_APOIO', 'Cecília Moraes Prado (núcleo de apoio)'),
('nae6.demo', '$2b$12$JBz9SJg2h3ZmpdhcrBEdu.6wH/1rRqYx8L0wjFb3SMw1MLqYcgokW', 'NUCLEO_APOIO', 'Diego Fontana Reis (núcleo de apoio)'),
('nae7.demo', '$2b$12$JBz9SJg2h3ZmpdhcrBEdu.6wH/1rRqYx8L0wjFb3SMw1MLqYcgokW', 'NUCLEO_APOIO', 'Elisa Barros Nogueira (núcleo de apoio)'),
('nae8.demo', '$2b$12$JBz9SJg2h3ZmpdhcrBEdu.6wH/1rRqYx8L0wjFb3SMw1MLqYcgokW', 'NUCLEO_APOIO', 'Fábio Lacerda Sena (núcleo de apoio)'),
('nae9.demo', '$2b$12$JBz9SJg2h3ZmpdhcrBEdu.6wH/1rRqYx8L0wjFb3SMw1MLqYcgokW', 'NUCLEO_APOIO', 'Gisele Amorim Couto (núcleo de apoio)'),
('nae10.demo', '$2b$12$JBz9SJg2h3ZmpdhcrBEdu.6wH/1rRqYx8L0wjFb3SMw1MLqYcgokW', 'NUCLEO_APOIO', 'Heitor Valença Dias (núcleo de apoio)')
  ) AS n(login, senha_hash, perfil, nome)
  JOIN cursos c ON c.id_curso = 'CUR01'
ON CONFLICT (login) DO NOTHING;
