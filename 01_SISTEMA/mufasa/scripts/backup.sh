#!/bin/sh
set -u
PASTA=${BACKUP_PASTA:-/backups}
HOST=${BACKUP_HOST:-db}
DIAS=${BACKUP_DIAS:-7}
INTERVALO=${BACKUP_INTERVALO_HORAS:-24}
export PGPASSWORD="${POSTGRES_SENHA:?defina POSTGRES_SENHA}"
mkdir -p "$PASTA"

registrar() {
    echo "$(date '+%Y-%m-%d %H:%M:%S') $1" >> "$PASTA/backup.log"
    echo "$1"
}

copiar() {
    ARQ="$PASTA/mufasa_$(date +%Y%m%d_%H%M).dump"
    if ! pg_dump -h "$HOST" -U postgres -Fc mufasa -f "$ARQ.tmp"; then
        rm -f "$ARQ.tmp"
        registrar "FALHA: pg_dump nao conseguiu copiar o banco"
        return 1
    fi
    mv "$ARQ.tmp" "$ARQ"
    dropdb -h "$HOST" -U postgres --if-exists mufasa_restauro 2>/dev/null
    createdb -h "$HOST" -U postgres mufasa_restauro
    pg_restore -h "$HOST" -U postgres -d mufasa_restauro --no-owner --no-privileges "$ARQ" >/dev/null 2>&1
    ORIGINAL=$(psql -h "$HOST" -U postgres -d mufasa -tAc "SELECT count(*) FROM alunos")
    RESTAURADO=$(psql -h "$HOST" -U postgres -d mufasa_restauro -tAc "SELECT count(*) FROM alunos" 2>/dev/null || echo 0)
    dropdb -h "$HOST" -U postgres --if-exists mufasa_restauro
    if [ "$RESTAURADO" = "$ORIGINAL" ] && [ "$ORIGINAL" -gt 0 ]; then
        registrar "ok: $ARQ ($(du -h "$ARQ" | cut -f1)), restauracao testada com $RESTAURADO alunos"
    else
        registrar "FALHA: restauracao de $ARQ trouxe $RESTAURADO de $ORIGINAL alunos"
        return 1
    fi
    find "$PASTA" -name 'mufasa_*.dump' -mtime +"$DIAS" -delete
}

copiar
RESULTADO=$?
if [ "${BACKUP_UMA_VEZ:-0}" = "1" ]; then
    exit $RESULTADO
fi
while true; do
    sleep $((INTERVALO * 3600))
    copiar
done
