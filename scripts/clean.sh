#!/usr/bin/env bash
# Temiz proje durumuna döner (temiz kurulum testi için).
#   ./scripts/clean.sh        -> konteynerler, ağlar, volume'lar (Caddy CA) ve yerel imajlar silinir
#   ./scripts/clean.sh --hepsi -> ek olarak üretilen gizli dosyalar da silinir
#                                (.env, passwd, MQTT sertifikaları, root.crt)
# results/ ve evidence/ altındaki ölçüm ve kanıtlara DOKUNMAZ.
set -euo pipefail
cd "$(dirname "$0")/.."

docker compose down -v --remove-orphans --rmi local

if [[ "${1:-}" == "--hepsi" ]]; then
  echo "[clean] Üretilen parola ve sertifikalar siliniyor..."
  rm -f .env config/mosquitto/passwd config/caddy/certs/root.crt
  rm -rf config/mosquitto/certs
fi
echo "[clean] Tamam. Yeniden kurmak için: ./scripts/up.sh"
