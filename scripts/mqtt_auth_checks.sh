#!/usr/bin/env bash
set -u

HOST="${MQTT_HOST:-broker}"
PORT="${MQTT_PORT:-8883}"
CA_CERT="${MQTT_CA_CERT:-./config/mosquitto/certs/ca.crt}"
OUT_LOG="${1:-./evidence/mqtt_auth_checks.log}"

mkdir -p "$(dirname "$OUT_LOG")"
: > "$OUT_LOG"

log() {
  echo "$1" | tee -a "$OUT_LOG"
}

log "=== 1. YANLIS PAROLA TESTI ==="
mosquitto_pub -h "$HOST" -p "$PORT" --cafile "$CA_CERT" \
  -u "sensor1" -P "yanlis_parola_123" \
  -t "campus/g03/sensor1/temperature" -m '{"test":"wrong_pass"}' 2>&1 | tee -a "$OUT_LOG"

log "=== 2. SENSOR1 -> SENSOR2 KONUSUNA YAZMA (ACL) TESTI ==="
mosquitto_pub -h "$HOST" -p "$PORT" --cafile "$CA_CERT" \
  -u "sensor1" -P "${SENSOR1_PASS:-}" \  # parolayı ortam değişkeni olarak verdik doğrudan sabit olarak yazmak yerine. (güvenlik için)
  -t "campus/g03/sensor2/temperature" -m '{"test":"cross_topic"}' 2>&1 | tee -a "$OUT_LOG"

log "=== 3. COLLECTOR YETKISIZ YAYIN (ACL) TESTI ==="
mosquitto_pub -h "$HOST" -p "$PORT" --cafile "$CA_CERT" \
  -u "collector" -P "${COLLECTOR_PASS:-}" \
  -t "campus/g03/sensor1/temperature" -m '{"test":"collector_pub"}' 2>&1 | tee -a "$OUT_LOG"

log "Tamamlandi. Cikti: $OUT_LOG"