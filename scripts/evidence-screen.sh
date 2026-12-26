#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export DOCKER_HOST="${DOCKER_HOST:-unix:///run/user/$(id -u)/docker.sock}"
export NO_PROXY='*' no_proxy='*'
printf 'RIKKEI DEVOPS | MODULE 05 / SESSION 11 / EXERCISE 04\n'
printf 'Evidence %s | %s\n\n' "$1" "$(date -u '+%Y-%m-%d %H:%M:%S UTC')"
run() { printf '$ '; printf '%q ' "$@"; printf '\n'; "$@"; }
case "$1" in
  01)
    echo 'ACTUAL FAILED 3 MiB MULTIPART UPLOAD — LEGACY 1 MiB CONFIG'
    run curl --noproxy '*' -sS -i -F 'file=@.fixtures/failing-avatar.bin' http://127.0.0.1:18084/api/avatar
    run grep 'client intended to send too large body' docs/evidence/nginx-upload-error.log
    ;;
  02)
    echo 'ACTUAL SAFE NGINX CONFIGURATION TEST'
    run docker compose -p rikkei-ss11-bai04 exec -T nginx nginx -t
    ;;
  03)
    echo 'ACTUAL GRACEFUL RELOAD PROCESS EVIDENCE'
    run cat docs/evidence/nginx-process-before.json
    run cat docs/evidence/nginx-process-after.json
    run cat docs/evidence/in-flight-request-verification.json
    ;;
  04)
    echo 'ACTUAL GZIP HTTP RESPONSE HEADERS'
    run cat docs/evidence/optimized-response-headers.txt
    ;;
  05)
    echo 'ACTUAL VERIFIED OPTIMIZATION SUMMARY'
    run cat docs/evidence/verification-summary.txt
    run cat docs/evidence/reload-request-continuity.json
    ;;
  06)
    echo 'ACTUAL BASELINE CONFIGURATION — 1 MiB AND GZIP OFF'
    run grep -nE 'client_max_body_size|gzip off' docs/legacy/default.conf
    ;;
  07)
    echo 'ACTUAL ISOLATED COMPOSE CONTAINER STATES'
    docker compose -p rikkei-ss11-bai04 ps --format json | python3 -c 'import json,sys; [print("{} {} {}".format(x.get("Name"),x.get("Service"),x.get("State"))) for line in sys.stdin for x in [json.loads(line)] ]'
    run curl --noproxy '*' -sS -o /dev/null -w 'frontend HTTP %{http_code}\n' http://127.0.0.1:18084/
    run curl --noproxy '*' -sS -o /dev/null -w 'backend HTTP %{http_code}\n' http://127.0.0.1:18084/api/health
    ;;
  08)
    echo 'ACTUAL ORIGINAL 3 MiB HTTP 413 RESPONSE CAPTURED FROM THE BASELINE RUN'
    run cat docs/evidence/baseline-upload-response.txt
    ;;
  09)
    echo 'ACTUAL NGINX REQUEST-BODY REJECTION DIAGNOSTIC'
    grep -oE 'client intended to send too large body: [0-9]+ bytes' docs/evidence/nginx-upload-error.log | tail -1
    ;;
  10)
    echo 'OPTIMIZED CONFIGURATION — REQUEST BODY LIMIT 10 MiB'
    run grep -n 'client_max_body_size' nginx/default.conf
    run grep -nE 'client_max_body_size|gzip on|gzip_vary|gzip_min_length|gzip_comp_level|gzip_proxied|gzip_types|text/plain|text/css|application/javascript|text/javascript|application/json|application/xml|text/xml' nginx/default.conf
    ;;
  11)
    echo 'OPTIMIZED GZIP CONFIGURATION'
    run grep -nE 'client_max_body_size|gzip on|gzip_vary|gzip_min_length|gzip_comp_level|gzip_proxied|gzip_types|text/plain|text/css|application/javascript|text/javascript|application/json|application/xml|text/xml' nginx/default.conf
    ;;
  12)
    echo 'ACTUAL NGINX CONFIGURATION VALIDATION'
    run docker compose -p rikkei-ss11-bai04 exec -T nginx nginx -t
    ;;
  13)
    echo 'ACTUAL NGINX GRACEFUL RELOAD — VALIDATE THEN SIGNAL MASTER'
    run docker compose -p rikkei-ss11-bai04 exec -T nginx nginx -t
    run docker compose -p rikkei-ss11-bai04 exec -T nginx nginx -s reload
    run docker compose -p rikkei-ss11-bai04 logs --no-color --since 30s nginx
    ;;
  14)
    echo 'ACTUAL NGINX MASTER PID AND WORKER PROCESS IDENTITY'
    python3 - <<'PYPROC'
import json
b=json.load(open('docs/evidence/nginx-process-before.json'))
a=json.load(open('docs/evidence/nginx-process-after.json'))
print('before container:', b['container_id'])
print('after container:', a['container_id'])
print('before master PID/start ticks:', b['master_pid'], b['master_start_ticks'])
print('after master PID/start ticks:', a['master_pid'], a['master_start_ticks'])
print('before worker PIDs:', b['worker_pids'])
print('after worker PIDs:', a['worker_pids'])
PYPROC
    ;;
  15)
    echo 'ACTUAL REQUEST CONTINUITY AND TRACKED IN-FLIGHT RESPONSE'
    python3 - <<'PYCONT'
import json
c=json.load(open('docs/evidence/reload-request-continuity.json'))
for k in ['reload_timestamp_utc','total_requests','successful_requests','failed_requests','connection_errors','requests_completed_before_reload','requests_completed_during_and_after_reload','failed_before_reload','failed_during_and_after_reload','min_ms','median_ms','max_ms']:
 print(f'{k}: {c.get(k)}')
i=json.load(open('docs/evidence/in-flight-request-verification.json'))
print('in_flight_http_status:', i['http_status'])
print('backend_started_at:', i['body']['startedAt'])
print('backend_completed_at:', i['body']['completedAt'])
print('completion_marker_verified:', i['body_contains_completion_marker'])
PYCONT
    ;;
  16)
    echo 'ACTUAL 3 MiB UPLOAD AFTER GRACEFUL RELOAD'
    run curl --noproxy '*' -sS -i -F 'file=@.fixtures/failing-avatar.bin' http://127.0.0.1:18084/api/avatar
    ;;
  17)
    echo 'ACTUAL NEAR-LIMIT ACCEPTANCE AND REQUEST-BODY UPPER LIMIT'
    python3 - <<'PYLIMIT'
import json
for name in ['small-avatar.bin','failing-avatar.bin','near-limit-avatar.bin','oversized-avatar.bin']:
 d=json.load(open('.fixtures/metadata.json'))[name]
 print(f'{name}: actual file bytes={d["size"]} sha256={d["sha256"]}')
PYLIMIT
    run curl --noproxy '*' -sS -w '\nHTTP %{http_code}\n' -F 'file=@.fixtures/near-limit-avatar.bin' http://127.0.0.1:18084/api/avatar
    run curl --noproxy '*' -sS -i -F 'file=@.fixtures/oversized-avatar.bin' http://127.0.0.1:18084/api/avatar
    ;;
  18)
    echo 'ACTUAL GZIP CONTENT-NEGOTIATION RESPONSE HEADERS'
    run curl --noproxy '*' -sS -H 'Accept-Encoding: gzip' -D - -o /dev/null http://127.0.0.1:18084/
    run curl --noproxy '*' -sS -H 'Accept-Encoding: gzip' -D - -o /dev/null http://127.0.0.1:18084/api/products
    ;;
  19)
    echo 'ACTUAL HTML, CSS, JAVASCRIPT AND JSON BODY COMPARISON'
    python3 - <<'PYPERF'
import json
for name,d in json.load(open('docs/evidence/gzip-performance-comparison.json')).items():
 print(f'{name}: original {d["original_bytes"]} bytes; gzip {d["gzip_bytes"]} bytes; reduction {d["reduction_percent"]}%')
PYPERF
    ;;
  20)
    echo 'ACTUAL FINAL AUTOMATED VERIFICATION SUMMARY'
    run cat docs/evidence/verification-summary.txt
    ;;
  21)
    echo 'ACTUAL NGINX RUNNING CONFIGURATION AND GZIP SETTINGS'
    run grep -nE 'client_max_body_size|gzip on|gzip_vary|gzip_min_length|gzip_comp_level|gzip_proxied|gzip_types|text/plain|text/css|application/javascript|text/javascript|application/json|application/xml|text/xml' nginx/default.conf; run docker compose -p rikkei-ss11-bai04 exec -T nginx nginx -v
    ;;
  22)
    echo 'ACTUAL UPLOAD SIZE AND SHA-256 INTEGRITY RESULTS'
    python3 - <<'PYUPLOAD'
import json
d=json.load(open('docs/evidence/upload-verification.json'))
for x in d['checks']:
 print(f'{x["fixture"]}: expected={x["expected_size"]} received={x["received_size"]} sha256_match={x["expected_sha256"] == x["received_sha256"]} integrity={x["integrity_match"]}')
PYUPLOAD
    ;;
  23)
    echo 'ACTUAL GZIP DECOMPRESSION AND IDENTITY RESPONSE INTEGRITY'
    python3 - <<'PYGZIP'
import json
for name,x in json.load(open('docs/evidence/gzip-integrity-verification.json')).items():
 print(f'{name}: mime={x["content_type"]}; gzip={x["gzip_content_encoding_verified"]}; vary={x["vary_accept_encoding_verified"]}; gzip_decodes_to_baseline={x["decoded_matches_baseline"]}; identity_matches_baseline={x["identity_matches_baseline"]}')
PYGZIP
    ;;
  *) echo 'Expected evidence number 01..20' >&2; exit 2 ;;
esac
