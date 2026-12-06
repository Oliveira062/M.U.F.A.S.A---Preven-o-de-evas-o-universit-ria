INSERT INTO usuarios (login, senha_hash, perfil, nome, deve_trocar_senha, termo_versao, termo_aceito_em, demonstracao)
VALUES ('admin', '$2b$12$StWsXzkxkUnenEF4mjYD1OrASHH3ePZP8jYx.Yece3ygWTENUqxV2', 'ADMIN', 'Acesso de demonstração (todos os perfis)', FALSE, '1.0', now(), TRUE)
ON CONFLICT (login) DO NOTHING;
