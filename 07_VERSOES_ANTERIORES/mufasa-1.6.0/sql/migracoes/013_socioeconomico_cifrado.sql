CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE OR REPLACE FUNCTION socio_chave() RETURNS TEXT
LANGUAGE sql STABLE AS $$ SELECT NULLIF(current_setting('mufasa.chave_socio', true), '') $$;

CREATE OR REPLACE FUNCTION socio_fechar(dados JSONB) RETURNS BYTEA
LANGUAGE plpgsql VOLATILE SET search_path = public, pg_temp AS $$
BEGIN
    IF socio_chave() IS NULL THEN
        RAISE EXCEPTION 'Chave dos dados socioeconômicos ausente na conexão (APOIO_CHAVE).' USING ERRCODE = '28000';
    END IF;
    RETURN pgp_sym_encrypt(dados::text, socio_chave(), 'cipher-algo=aes256, s2k-mode=1');
END $$;

CREATE OR REPLACE FUNCTION socio_abrir(dados BYTEA) RETURNS JSONB
LANGUAGE sql STABLE SET search_path = public, pg_temp AS $$
    SELECT CASE WHEN socio_chave() IS NULL THEN NULL ELSE pgp_sym_decrypt(dados, socio_chave())::jsonb END
$$;

CREATE OR REPLACE FUNCTION tg_socio_gravar() RETURNS TRIGGER
LANGUAGE plpgsql SECURITY DEFINER SET search_path = public, pg_temp AS $$
DECLARE
    conteudo JSONB;
BEGIN
    IF TG_OP = 'DELETE' THEN
        DELETE FROM socioeconomico_cifrado WHERE id_aluno = OLD.id_aluno;
        RETURN OLD;
    END IF;
    IF NOT ((NEW.renda_familiar_mensal IS NULL OR NEW.renda_familiar_mensal >= 0) AND
            (NEW.renda_per_capita IS NULL OR NEW.renda_per_capita >= 0) AND
            (NEW.horas_trabalho_dia IS NULL OR NEW.horas_trabalho_dia BETWEEN 0 AND 24) AND
            (NEW.tempo_deslocamento_min IS NULL OR NEW.tempo_deslocamento_min BETWEEN 0 AND 1440)) THEN
        RAISE EXCEPTION 'Valores socioeconômicos fora do intervalo permitido.' USING ERRCODE = '23514';
    END IF;
    conteudo := to_jsonb(NEW) - 'id_aluno';
    IF TG_OP = 'INSERT' THEN
        INSERT INTO socioeconomico_cifrado (id_aluno, dados) VALUES (NEW.id_aluno, socio_fechar(conteudo));
    ELSE
        UPDATE socioeconomico_cifrado SET id_aluno = NEW.id_aluno, dados = socio_fechar(conteudo), atualizado_em = now()
         WHERE id_aluno = OLD.id_aluno;
    END IF;
    RETURN NEW;
END $$;

DO $$
DECLARE
    dono TEXT;
    dep RECORD;
    priv RECORD;
BEGIN
    IF to_regclass('public.socioeconomico_cifrado') IS NOT NULL THEN
        RETURN;
    END IF;
    IF socio_chave() IS NULL THEN
        RAISE EXCEPTION 'Defina APOIO_CHAVE no .env antes de aplicar esta migração: ela cifra a tabela socioeconomico.';
    END IF;
    SELECT pg_get_userbyid(relowner) INTO dono FROM pg_class WHERE oid = 'public.socioeconomico'::regclass;

    CREATE TABLE socioeconomico_cifrado (
        id_aluno       VARCHAR(255) PRIMARY KEY REFERENCES alunos(id_aluno),
        dados          BYTEA NOT NULL,
        atualizado_em  TIMESTAMPTZ NOT NULL DEFAULT now()
    );
    INSERT INTO socioeconomico_cifrado (id_aluno, dados)
    SELECT s.id_aluno, socio_fechar(to_jsonb(s) - 'id_aluno') FROM socioeconomico s;

    ALTER TABLE socioeconomico RENAME TO socioeconomico_texto;

    CREATE VIEW socioeconomico AS
    SELECT c.id_aluno,
           (x.d->>'renda_familiar_mensal')::integer AS renda_familiar_mensal,
           (x.d->>'moradores_domicilio')::integer AS moradores_domicilio,
           (x.d->>'renda_per_capita')::numeric AS renda_per_capita,
           (x.d->>'auxilio_bolsa')::varchar(255) AS auxilio_bolsa,
           (x.d->>'trabalha')::varchar(255) AS trabalha,
           (x.d->>'horas_trabalho_dia')::integer AS horas_trabalho_dia,
           (x.d->>'horas_estudo_semana')::numeric AS horas_estudo_semana,
           (x.d->>'responsabilidades_familiares_h_semana')::integer AS responsabilidades_familiares_h_semana,
           (x.d->>'distancia_km')::numeric AS distancia_km,
           (x.d->>'tempo_deslocamento_min')::integer AS tempo_deslocamento_min,
           (x.d->>'meio_transporte')::varchar(255) AS meio_transporte,
           (x.d->>'prouni')::varchar(255) AS prouni,
           (x.d->>'fies')::varchar(255) AS fies,
           (x.d->>'desconto_funcionario')::varchar(255) AS desconto_funcionario
      FROM socioeconomico_cifrado c
     CROSS JOIN LATERAL socio_abrir(c.dados) AS x(d);

    FOR dep IN
        SELECT DISTINCT v.oid, v.relname, v.reloptions
          FROM pg_depend d
          JOIN pg_rewrite r ON r.oid = d.objid
          JOIN pg_class v ON v.oid = r.ev_class
         WHERE d.refobjid = 'public.socioeconomico_texto'::regclass AND v.oid <> 'public.socioeconomico_texto'::regclass
    LOOP
        EXECUTE 'CREATE OR REPLACE VIEW ' || quote_ident(dep.relname) || ' AS '
                || replace(pg_get_viewdef(dep.oid), 'socioeconomico_texto', 'socioeconomico');
        IF dep.reloptions IS NOT NULL THEN
            EXECUTE 'ALTER VIEW ' || quote_ident(dep.relname) || ' SET (' || array_to_string(dep.reloptions, ', ') || ')';
        END IF;
    END LOOP;

    FOR priv IN
        SELECT pg_get_userbyid(a.grantee) AS papel, a.privilege_type AS tipo
          FROM pg_class c, aclexplode(c.relacl) a
         WHERE c.oid = 'public.socioeconomico_texto'::regclass AND a.grantee <> c.relowner AND a.grantee <> 0
    LOOP
        EXECUTE 'GRANT ' || priv.tipo || ' ON socioeconomico TO ' || quote_ident(priv.papel);
    END LOOP;
    FOR priv IN
        SELECT pg_get_userbyid(a.grantee) AS papel, a.privilege_type AS tipo, t.attname AS coluna
          FROM pg_attribute t, aclexplode(t.attacl) a
         WHERE t.attrelid = 'public.socioeconomico_texto'::regclass AND t.attacl IS NOT NULL AND a.grantee <> 0
    LOOP
        EXECUTE 'GRANT ' || priv.tipo || ' (' || quote_ident(priv.coluna) || ') ON socioeconomico TO ' || quote_ident(priv.papel);
    END LOOP;

    DROP TABLE socioeconomico_texto;

    CREATE TRIGGER tg_recalculo_socioeconomico AFTER INSERT OR UPDATE OR DELETE ON socioeconomico_cifrado
        FOR EACH ROW EXECUTE FUNCTION enfileirar_recalculo();
    CREATE TRIGGER tg_socio_gravar INSTEAD OF INSERT OR UPDATE OR DELETE ON socioeconomico
        FOR EACH ROW EXECUTE FUNCTION tg_socio_gravar();

    REVOKE ALL ON socioeconomico_cifrado FROM PUBLIC;
    EXECUTE 'ALTER TABLE socioeconomico_cifrado OWNER TO ' || quote_ident(dono);
    EXECUTE 'ALTER VIEW socioeconomico OWNER TO ' || quote_ident(dono);
    EXECUTE 'ALTER FUNCTION tg_socio_gravar() OWNER TO ' || quote_ident(dono);
    EXECUTE 'ALTER FUNCTION socio_fechar(JSONB) OWNER TO ' || quote_ident(dono);
    EXECUTE 'ALTER FUNCTION socio_abrir(BYTEA) OWNER TO ' || quote_ident(dono);
    EXECUTE 'ALTER FUNCTION socio_chave() OWNER TO ' || quote_ident(dono);
END $$;
