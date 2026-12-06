UPDATE usuarios
   SET login = 'demo.total',
       senha_hash = '$2b$12$M1/TP3NtM3yW/sdP6Wr4ROOY803X6LATxjbJRj1DbsOqDYhu/6EBq',
       nome = 'Demonstração total (todos os perfis)',
       deve_trocar_senha = FALSE, termo_versao = '1.0', termo_aceito_em = COALESCE(termo_aceito_em, now()),
       falhas_login = 0, bloqueado_ate = NULL, ativo = TRUE, demonstracao = TRUE
 WHERE login = 'admin';

INSERT INTO usuarios (login, senha_hash, perfil, nome, deve_trocar_senha, termo_versao, termo_aceito_em, demonstracao)
VALUES ('demo.total', '$2b$12$M1/TP3NtM3yW/sdP6Wr4ROOY803X6LATxjbJRj1DbsOqDYhu/6EBq', 'ADMIN', 'Demonstração total (todos os perfis)', FALSE, '1.0', now(), TRUE)
ON CONFLICT (login) DO NOTHING;
