#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
export DOCKER_HOST="${DOCKER_HOST:-unix:///run/user/$(id -u)/docker.sock}"
OUT="$ROOT/homework/session_11/exercise_04"
RAW="$ROOT/docs/evidence/screenshot-raw"
mkdir -p "$OUT" "$RAW"

if ! command -v grim >/dev/null || ! command -v tesseract >/dev/null; then
  echo 'grim and tesseract are required for genuine screenshot capture/OCR.' >&2
  exit 1
fi

# This script runs inside one visible, opaque xterm on the isolated Hyprland
# workspace. Each frame is captured from that real terminal after its genuine
# command has completed; no terminal image is constructed or edited.
show_section() {
  local section="$1" target="$2" expected="$3" text
  clear
  ./scripts/evidence-screen.sh "$section"
  sleep 1
  grim -o eDP-1 "$RAW/$target"
  text=$(tesseract "$RAW/$target" stdout 2>/dev/null)
  printf '%s\n' "$text" > "$RAW/${target%.png}.ocr.txt"
  if ! grep -qi "$expected" "$RAW/${target%.png}.ocr.txt"; then
    echo "OCR assertion failed for $target; refusing to publish this capture." >&2
    return 1
  fi
  cp "$RAW/$target" "$OUT/$target"
  printf '\nAuthentic screenshot captured and OCR-verified: %s\n' "$target"
}

show_section 06 01_original_nginx_upload_limit.png 'client_max_body_size 1m'
show_section 07 02_nginx_frontend_backend_running.png 'frontend running'
show_section 08 03_http_413_upload_failure.png '413 Request Entity Too Large'
show_section 09 04_nginx_request_body_error_log.png 'client intended to send too large body'
show_section 10 05_client_max_body_size_10m.png 'client_max_body_size 10m'
show_section 11 06_nginx_gzip_configuration.png 'gzip on'
show_section 12 07_nginx_configuration_test_success.png 'test is successful'
show_section 13 08_nginx_graceful_reload.png 'nginx -s reload'
show_section 14 09_nginx_master_process_unchanged.png 'master PID'
show_section 15 10_zero_downtime_reload_verification.png 'requests_completed_during_and_after_reload'
show_section 16 11_avatar_upload_success_after_reload.png 'failing-avatar.bin'
show_section 17 12_ten_megabyte_limit_verified.png 'Request Entity Too Large'
show_section 18 13_gzip_response_headers.png 'Content-Encoding: gzip'
show_section 19 14_gzip_compression_comparison.png 'reduction'
show_section 20 15_nginx_optimization_verification_passed.png 'Overall mandatory runtime result'

sha256sum "$OUT"/*.png > "$OUT/screenshots.sha256"
sha256sum -c "$OUT/screenshots.sha256"
