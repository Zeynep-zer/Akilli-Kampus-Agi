#!/usr/bin/env bash
# Servisleri durdurur ve konteynerleri/ağları kaldırır.
# Volume'lar (Caddy CA) ve üretilen parolalar korunur; tekrar ./scripts/up.sh ile açılır.
set -euo pipefail
cd "$(dirname "$0")/.."
docker compose down --remove-orphans
