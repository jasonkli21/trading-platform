#!/usr/bin/env bash
# Operator-run configuration for an existing project, registry, private IAP load
# balancer, service accounts, Neon databases and secrets. Never used by CI.
set -euo pipefail
: "${PROJECT:?}" "${REGION:?}" "${IMAGE:?immutable image digest}" "${BUCKET:?}" "${ORIGIN:?}" "${IAP_AUDIENCE:?}"
: "${TICK_SUB:?numeric Scheduler service account ID}" "${CHECK_SUB:?numeric watchdog service account ID}"
[[ "$IMAGE" == *@sha256:* ]] || exit 2
account(){ printf '%s@%s.iam.gserviceaccount.com' "research-$1" "$PROJECT"; }
cloud(){ gcloud --project "$PROJECT" "$@"; }
base="MODE=connected,HOSTED=1,BUCKET=$BUCKET"
email="${EMAIL_ENABLED:-0}"
case "${1:-}" in
 migrate)
  cloud run jobs deploy research-migrate --region "$REGION" --image "$IMAGE" --service-account "$(account migrate)" \
    --set-env-vars "$base" --set-secrets "DATABASE_URL=db-migrate:latest" --command alembic --args upgrade,head --max-retries 0
  cloud run jobs execute research-migrate --region "$REGION" --wait ;;
 services)
  for role in api worker watchdog; do
    config="$base,ROLE=$role"
    secrets="DATABASE_URL=db-$role:latest"
    ingress=internal
    if [[ "$role" == api ]]; then
      ingress=internal-and-cloud-load-balancing
      config+=",IAP_AUDIENCE=$IAP_AUDIENCE,ORIGIN=$ORIGIN,EMAIL_ENABLED=$email"
      secrets+=",OWNER_SUB=owner-sub:latest,OWNER_EMAIL=owner-email:latest"
    else
      sub="$CHECK_SUB"
      if [[ "$role" == worker ]]; then
        sub="$TICK_SUB"
        secrets+=",SEC_ID=sec-id:latest,TIINGO_TOKEN=tiingo-token:latest"
        config+=",EMAIL_ENABLED=$email"
        if [[ "$email" == 1 ]]; then
          secrets+=",MAIL_KEY=mail-key:latest,MAIL_FROM=mail-from:latest,OWNER_EMAIL=owner-email:latest"
          config+=",ORIGIN=$ORIGIN"
        fi
      fi
      config+=",SERVICE_SUB=$sub,SERVICE_AUD=https://research-$role.internal"
    fi
    audience=()
    if [[ "$role" != api ]]; then audience=("--add-custom-audiences=https://research-$role.internal"); fi
    cloud run deploy "research-$role" --region "$REGION" --image "$IMAGE" --service-account "$(account "$role")" \
      --no-allow-unauthenticated --ingress "$ingress" --set-env-vars "$config" --set-secrets "$secrets" \
      --concurrency 4 --max-instances 2 --timeout 180 --memory 1Gi "${audience[@]}"
  done ;;
 schedules)
  for role in worker watchdog; do
    url=$(cloud run services describe "research-$role" --region "$REGION" --format='value(status.url)')
    sa=$(account tick)
    if [[ "$role" == watchdog ]]; then sa=$(account check); fi
    cloud run services add-iam-policy-binding "research-$role" --region "$REGION" --member "serviceAccount:$sa" --role roles/run.invoker
    action=create
    if cloud scheduler jobs describe "research-$role" --location "$REGION" >/dev/null 2>&1; then action=update; fi
    cloud scheduler jobs "$action" http "research-$role" --location "$REGION" --schedule '* * * * *' --time-zone UTC \
     --http-method POST --uri "$url/internal/$role" --oidc-service-account-email "$sa" --oidc-token-audience "https://research-$role.internal" --attempt-deadline 180s
  done ;;
 *) echo 'Choose migrate, services or schedules' >&2; exit 2 ;;
esac
