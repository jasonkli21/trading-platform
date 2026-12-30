#!/usr/bin/env bash
# Local drill only. The generated DB is never passed to a server or worker.
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
export PGHOST=127.0.0.1 PGPORT="${LOCAL_PORT:-55439}" PGUSER=postgres PGPASSWORD="${PGPASSWORD:-local}"
unset HOSTED K_SERVICE MAIL_KEY EMAIL_ENABLED SEC_ID TIINGO_TOKEN ROLE
export MODE=demo
mkdir -p .private
bundle=$(mktemp -d "$PWD/.private/restore.XXXXXXXX")
target="restore_$(date +%s)_$$_demo"
pg_dump --no-owner --no-privileges -Fc -f "$bundle/db.dump" research_demo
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
