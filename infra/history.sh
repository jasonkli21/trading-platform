#!/usr/bin/env bash
# Local PostgreSQL 16, private data directory, no dependency on a running service.
set -euo pipefail
umask 077
export LC_ALL=C
cd "$(dirname "$0")/.."
[[ "$(pg_ctl --version)" == *" 16."* ]] || { echo "Put PostgreSQL 16 on PATH"; exit 1; }
[[ "${MODE:-demo}" == demo && "${HOSTED:-}" != 1 && -z "${K_SERVICE:-}" ]] || exit 1
unset PGHOSTADDR PGSERVICE PGOPTIONS PGDATABASE MAIL_KEY SEC_ID TIINGO_TOKEN FRED_API_KEY APCA_API_KEY_ID APCA_API_SECRET_KEY
mkdir -p .private
bundle=$(mktemp -d "$PWD/.private/history.XXXXXXXX")
python=services/api/.venv/bin/python
export PGHOST=127.0.0.1 PGUSER=postgres
PGPORT=$("$python" -c 'import socket
with socket.socket() as s:
    s.bind(("127.0.0.1",0))
    print(s.getsockname()[1])')
PGPASSWORD=$("$python" -c 'import secrets;print(secrets.token_hex(24))')
export PGPORT PGPASSWORD
export MODE=demo OBJECTS="$bundle/objects" DATABASE_URL="postgresql+psycopg://postgres@127.0.0.1:$PGPORT/history_demo"
printf '%s\n' "$PGPASSWORD" > "$bundle/password"
initdb -U postgres --encoding=UTF8 --auth=scram-sha-256 --pwfile="$bundle/password" -D "$bundle/db" >/dev/null
pg_ctl -D "$bundle/db" -l "$bundle/server.log" -o "-h 127.0.0.1 -p $PGPORT -c unix_socket_directories=''" start
trap 'pg_ctl -D "$bundle/db" -m fast stop' EXIT
createdb history_demo
make migrate
make -s history-demo
make -s history-sync
PGOPTIONS="-c default_transaction_read_only=on" make -s history-verify
echo "Verified private workspace $bundle"
if [[ "${1:-}" == serve ]]; then
  echo 'Open http://127.0.0.1:8000/#research and expand Data history. Ctrl-C stops both services.'
  make api
fi
