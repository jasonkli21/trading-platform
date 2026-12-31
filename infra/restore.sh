#!/usr/bin/env bash
# Local drill only. The generated DB is never passed to a server or worker.
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
export PGHOST=127.0.0.1 PGPORT="${LOCAL_PORT:-55439}" PGUSER=postgres PGPASSWORD="${PGPASSWORD:-local}"
unset HOSTED K_SERVICE MAIL_KEY EMAIL_ENABLED SEC_ID TIINGO_TOKEN ROLE PGHOSTADDR PGSERVICE PGOPTIONS
export MODE=demo
source_db="${RESTORE_SOURCE:-research_demo}"
[[ "$source_db" =~ ^[a-zA-Z][a-zA-Z0-9_]*_demo$ ]] || { echo "Expected local _demo database" >&2; exit 1; }
if [[ "$source_db" != research_demo && -z "${OBJECTS:-}" ]]; then
  echo "Specify the matching private OBJECTS directory" >&2
  exit 1
fi
mkdir -p .private
bundle=$(mktemp -d "$PWD/.private/restore.XXXXXXXX")
target="restore_$(date +%s)_$$_demo"
pg_dump --no-owner --no-privileges -Fc -f "$bundle/db.dump" "$source_db"
mkdir "$bundle/objects"
cp -R "${OBJECTS:-$PWD/.private/demo}/." "$bundle/objects/"
createdb "$target"
trap 'unset PGOPTIONS; dropdb "$target"' EXIT
pg_restore --exit-on-error --no-privileges --no-owner -d "$target" "$bundle/db.dump"
export DATABASE_URL="postgresql+psycopg://postgres@127.0.0.1:$PGPORT/$target"
export OBJECTS="$bundle/objects"
export PGOPTIONS="-c default_transaction_read_only=on"
(cd services/api && .venv/bin/python -m app.cli verify)
unset PGOPTIONS
echo "Verified isolated restore from $bundle"
