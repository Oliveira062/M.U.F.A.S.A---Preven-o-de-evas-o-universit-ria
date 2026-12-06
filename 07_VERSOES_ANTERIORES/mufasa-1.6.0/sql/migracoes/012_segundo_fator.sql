ALTER TABLE usuarios ADD COLUMN IF NOT EXISTS totp_segredo TEXT;
ALTER TABLE usuarios ADD COLUMN IF NOT EXISTS totp_ativo BOOLEAN NOT NULL DEFAULT FALSE;
ALTER TABLE usuarios ADD COLUMN IF NOT EXISTS totp_ultimo_passo BIGINT;
ALTER TABLE usuarios ADD COLUMN IF NOT EXISTS totp_ativado_em TIMESTAMPTZ;
ALTER TABLE usuarios ADD COLUMN IF NOT EXISTS codigos_recuperacao TEXT[];

GRANT UPDATE (totp_segredo, totp_ativo, totp_ultimo_passo, totp_ativado_em, codigos_recuperacao)
      ON usuarios TO mufasa_api;
