#!/usr/bin/env bash
set -euo pipefail
cd /home/white_ember/DevOps-Lab/md05_ss11_bai_04
./scripts/evidence-screen.sh "$1"
exec sleep 90
