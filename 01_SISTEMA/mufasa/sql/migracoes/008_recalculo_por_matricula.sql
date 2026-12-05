CREATE OR REPLACE FUNCTION public.tg_matriculas_indicadores()
 RETURNS trigger
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'public', 'pg_temp'
AS $function$
DECLARE
    aluno VARCHAR;
BEGIN
    IF TG_OP IN ('UPDATE', 'DELETE') THEN
        PERFORM recalcular_indicadores_do_aluno(OLD.id_aluno);
    END IF;
    IF TG_OP IN ('INSERT', 'UPDATE') AND (TG_OP = 'INSERT' OR NEW.id_aluno IS DISTINCT FROM OLD.id_aluno) THEN
        PERFORM recalcular_indicadores_do_aluno(NEW.id_aluno);
    END IF;
    aluno := CASE WHEN TG_OP = 'DELETE' THEN OLD.id_aluno ELSE NEW.id_aluno END;
    INSERT INTO fila_recalculo (id_aluno, motivo) VALUES (aluno, 'matriculas')
    ON CONFLICT (id_aluno) DO UPDATE SET motivo = EXCLUDED.motivo, enfileirado_em = now(), disponivel_em = now(),
                                        tentativas = 0, ultimo_erro = NULL;
    PERFORM pg_notify('mufasa_recalculo', '');
    RETURN NULL;
END $function$;
