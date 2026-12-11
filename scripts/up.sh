#!/usr/bin/env bash
# Tüm sistemi tek komutla başlatır (Görev 1).
#   ./scripts/up.sh
# 1) Parola/sertifika yoksa setup.sh ile yerelde üretir (gizli bilgi repoya girmez)
# 2) İmajları derleyip tüm servisleri başlatır
# 3) Caddy'nin yerel CA sertifikasını (yalnız root.crt, anahtar değil) istemcilere verir
set -euo pipefail
cd "$(dirname "$0")/.."

# Broker ve collector ana makine kullanıcısıyla çalışır (dosya izinleri için)
export HOST_UID="$(id -u)" HOST_GID="$(id -g)"

if [[ ! -f .env || ! -f config/mosquitto/passwd || ! -f config/mosquitto/certs/server.crt ]]; then
  echo "[up] Parolalar ve MQTT sertifikaları üretiliyor (scripts/setup.sh)..."
  bash scripts/setup.sh
fi

# passwd dosyası setup.sh içinde konteynerde (root olarak) üretilir;
# broker ana makine kullanıcısıyla çalıştığı için sahipliği düzeltilir.
docker run --rm -v "$PWD/config/mosquitto:/m" eclipse-mosquitto:2.0.20 \
  sh -c "chown ${HOST_UID}:${HOST_GID} /m/passwd && chmod 600 /m/passwd"

# Bağlanacak klasörler önceden kullanıcı adına oluşturulur (root'a ait olmasın)
mkdir -p config/caddy/certs results/raw/mqtt

echo "[up] Servisler derleniyor ve başlatılıyor..."
docker compose up -d --build

echo "[up] Caddy yerel CA'sı bekleniyor..."
for _ in $(seq 1 30); do
  if docker compose exec -T proxy test -f /data/caddy/pki/authorities/local/root.crt; then
    break
  fi
  sleep 1
done
docker compose cp proxy:/data/caddy/pki/authorities/local/root.crt config/caddy/certs/root.crt
echo "[up] İstemcilere yalnız root.crt verildi: config/caddy/certs/root.crt -> /certs/root.crt"

docker compose ps
echo "[up] Hazır. Hızlı test: docker compose exec client1 curl --http1.1 --cacert /certs/root.crt https://portal.g03.test/"
