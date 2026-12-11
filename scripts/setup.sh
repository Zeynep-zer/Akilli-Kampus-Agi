#!/bin/bash
set -e # herhangi bir hata olursa scripti durdurur.
umask 077

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$ROOT_DIR"

sensor1_pass=$(openssl rand -hex 16)
sensor2_pass=$(openssl rand -hex 16)
collector_pass=$(openssl rand -hex 16)

cat > .env <<EOF
GROUP_ID=g03
SENSOR1_PASS=$sensor1_pass
SENSOR2_PASS=$sensor2_pass
COLLECTOR_PASS=$collector_pass
EOF


MSYS_NO_PATHCONV=1 docker run --rm --user "$(id -u):$(id -g)" -v "$(pwd)/config/mosquitto:/mosquitto/config" eclipse-mosquitto:2.0.20 mosquitto_passwd -c -b /mosquitto/config/passwd  sensor1 "$sensor1_pass" 
MSYS_NO_PATHCONV=1 docker run --rm --user "$(id -u):$(id -g)" -v "$(pwd)/config/mosquitto:/mosquitto/config" eclipse-mosquitto:2.0.20 mosquitto_passwd -b /mosquitto/config/passwd  sensor2 "$sensor2_pass" 
MSYS_NO_PATHCONV=1 docker run --rm --user "$(id -u):$(id -g)" -v "$(pwd)/config/mosquitto:/mosquitto/config" eclipse-mosquitto:2.0.20 mosquitto_passwd -b /mosquitto/config/passwd  collector "$collector_pass" 

echo "Parolalar ve .env dosyası başarıyla üretildi."

# sertifika üretimi

CERT_DIR="$ROOT_DIR/config/mosquitto/certs"
mkdir -p "$CERT_DIR"

# 1. Yerel CA oluştur (özel anahtar ca.key sadece broker tarafında kalır)
openssl req -x509 -newkey rsa:2048 -nodes -days 365 \
  -keyout "$CERT_DIR/ca.key" \
  -out "$CERT_DIR/ca.crt" \
  -subj "/CN=Kampus-MQTT-CA"

# 2. Broker için CSR ve özel anahtar oluştur
openssl req -newkey rsa:2048 -nodes \
  -keyout "$CERT_DIR/server.key" \
  -out "$CERT_DIR/server.csr" \
  -subj "/CN=broker"

# 3. Sunucu adı doğrulaması (SAN) ile broker sertifikasını imzala
openssl x509 -req -in "$CERT_DIR/server.csr" \
  -CA "$CERT_DIR/ca.crt" \
  -CAkey "$CERT_DIR/ca.key" \
  -CAcreateserial \
  -out "$CERT_DIR/server.crt" \
  -days 365 \
  -extfile <(printf "subjectAltName=DNS:broker,DNS:localhost")

rm -f "$CERT_DIR/server.csr" "$CERT_DIR/ca.srl"
chmod 644 "$CERT_DIR/ca.crt" "$CERT_DIR/server.crt"
chmod 600 "$CERT_DIR/ca.key" "$CERT_DIR/server.key"