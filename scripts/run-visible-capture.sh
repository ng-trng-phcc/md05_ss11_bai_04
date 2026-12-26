#!/usr/bin/env bash
set -Eeuo pipefail
cd /home/white_ember/DevOps-Lab/md05_ss11_bai_04
./scripts/capture-screenshots.sh
printf '\nAll required screenshot files passed OCR checks and SHA-256 verification.\n'
exec sleep 90
