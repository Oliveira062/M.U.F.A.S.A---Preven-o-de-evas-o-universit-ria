ALTER TABLE chat_mensagens ADD COLUMN IF NOT EXISTS avaliacao SMALLINT;
ALTER TABLE chat_mensagens ADD COLUMN IF NOT EXISTS avaliada_em TIMESTAMPTZ;
ALTER TABLE chat_mensagens DROP CONSTRAINT IF EXISTS ck_chat_mensagens_avaliacao;
ALTER TABLE chat_mensagens ADD CONSTRAINT ck_chat_mensagens_avaliacao CHECK (avaliacao IS NULL OR avaliacao IN (-1, 1));
CREATE INDEX IF NOT EXISTS ix_chat_conversas_usuario ON chat_conversas (id_usuario, ultima_interacao DESC);

GRANT UPDATE (avaliacao, avaliada_em) ON chat_mensagens TO mufasa_chat;
