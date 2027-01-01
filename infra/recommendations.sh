# Sourced from history.sh after starting a private PostgreSQL cluster.
[[ "${PAPER:-}" != off && "${ROLE:-api}" == api ]] || exit 1
unset MAKEFLAGS MFLAGS MAKEOVERRIDES
unset GROQ_API_KEY GEMINI_API_KEY CLOUDFLARE_API_TOKEN OPENROUTER_API_KEY
export PYTHONPATH="$PWD/infra/offline"
export LOCAL_PORT=$PGPORT RESTORE_SOURCE=weekly_demo
export DATABASE_URL="postgresql+psycopg://postgres@127.0.0.1:$PGPORT/weekly_demo"
createdb weekly_demo
make -s investigation-demo analyst-demo paper-demo > "$bundle/setup.log"
make -s recommendation STEP=open
case "$1" in
  weekly|open)
    cat > "$bundle/advance" <<EOF
#!/usr/bin/env bash
set -euo pipefail
cd "$PWD"
unset PGHOSTADDR PGSERVICE PGOPTIONS PGDATABASE MAKEFLAGS MFLAGS MAKEOVERRIDES
export MODE=demo DATABASE_URL="$DATABASE_URL" OBJECTS="$OBJECTS" PYTHONPATH="$PYTHONPATH"
export PGHOST=127.0.0.1 PGPORT=$PGPORT PGUSER=postgres PGPASSWORD=\$(cat "$bundle/password")
case "\$1" in
correct) make paper-demo STEP=correct; make recommendation STEP=correct ;;
expire) make paper-demo STEP=close; make recommendation STEP=expired ;;
match)
  make recommendation STEP=require-resize
  make investigation-demo STEP=catchup >> "$bundle/setup.log"
  make recommendation STEP=match
  make recommendation STEP=outcomes
  ;;
*) exit 1 ;;
esac
EOF
    echo "In another terminal while running, choose one ending before review and reload Decisions:"
    echo "bash '$bundle/advance' correct"
    echo "bash '$bundle/advance' expire"
    echo "After confirming a 12% resize, simulate and match the fictional sale:"
    echo "bash '$bundle/advance' match"
    ;;
  correct) make -s paper-demo STEP=correct; make -s recommendation STEP=correct ;;
  expired) make -s paper-demo STEP=close; make -s recommendation STEP=expired ;;
  outcomes)
    make -s investigation-demo STEP=catchup >> "$bundle/setup.log"
    make -s recommendation STEP=match
    make -s recommendation STEP=outcomes ;;
  *) exit 1 ;;
esac
inventory() {
  pg_dump --data-only weekly_demo 2>> "$bundle/setup.log" | grep -v '^\\' | LC_ALL=C sort | shasum -a 256
  find "$OBJECTS" -type f -exec shasum -a 256 {} + | LC_ALL=C sort
}
chmod -R a-w "$OBJECTS"
inventory > "$bundle/before"
PAPER=off PGOPTIONS="-c default_transaction_read_only=on" make -s recommendation-verify verify
inventory > "$bundle/after"
cmp "$bundle/before" "$bundle/after"
echo "Read-only rows and objects unchanged"
chmod -R u+w "$OBJECTS"
if [[ "$1" == correct && "${2:-}" != serve ]]; then
  createdb research_test
  TEST_DATABASE_URL="postgresql+psycopg://postgres@127.0.0.1:$PGPORT/research_test" make -s recommendation-test
fi
if [[ "${2:-}" == serve ]]; then
  echo "Open http://127.0.0.1:8000/#decisions · Ctrl-C stops both services"
  make api
elif [[ "$1" != expired ]]; then
  PAPER=off make -s restore
fi
echo "Private bundle $bundle"
