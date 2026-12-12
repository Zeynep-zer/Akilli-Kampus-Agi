#!/usr/bin/env bash
# Görev 4 kanıtı (Kişi 2): HTTPS (Caddy yerel CA), yük dağıtımı, /health, aktif sağlık kontrolü.
# Sistem ./scripts/up.sh ile açıkken çalıştırılır. Testler client1 konteynerinden yapılır.
# (client -> app doğrudan erişim yasağı Kişi 1'in gorev2_yalitim.sh betiğinde test edilir.)
#   ./scripts/kanit/gorev4_https.sh
source "$(dirname "$0")/ortak.sh"
OUT=evidence/gorev4
mkdir -p "$OUT"

URL=https://portal.g03.test
CURL=(docker compose exec -T client1 curl -sS --http1.1)

{
  baslik "Test zamanı"; date -Is
  baslik "Servisler"
  docker compose ps proxy app1 app2 client1 --format 'table {{.Service}}\t{{.Status}}'
  baslik "Caddy sürümü"
  calistir docker compose exec -T proxy caddy version
  baslik "Kullanılan Caddyfile (config/caddy/Caddyfile)"
  cat config/caddy/Caddyfile

  # --- Sertifika dağıtımı: istemciye yalnız CA sertifikası ---
  baslik "İstemciye verilen dosyalar (yalnız root.crt olmalı, özel anahtar YOK)"
  calistir docker compose exec -T client1 ls -la /certs
  baslik "Yerel CA kök sertifikası (ana makinedeki kopya)"
  calistir openssl x509 -in config/caddy/certs/root.crt -noout -subject -issuer -dates -fingerprint -sha256

  # --- Doğrulama atlanmadan TLS ---
  negatif_test "CA sertifikası vermeden HTTPS (Caddy'nin yerel CA'sı tanınmaz)" \
    "${CURL[@]}" -o /dev/null "$URL/"
  negatif_test "Sertifikadaki ad yerine proxy IP'si ile HTTPS (ad doğrulaması)" \
    "${CURL[@]}" --cacert /certs/root.crt -o /dev/null "https://$(ip_of proxy users)/"
  pozitif_test "Yalnız CA sertifikasıyla HTTPS (-k KULLANILMADI)" \
    "${CURL[@]}" --cacert /certs/root.crt -o /dev/null \
      -w 'HTTP %{http_code}  sürüm HTTP/%{http_version}  sertifika_doğrulama=%{ssl_verify_result} (0 = geçerli)\n' \
      "$URL/"
  pozitif_test "/health proxy üzerinden" \
    "${CURL[@]}" --cacert /certs/root.crt -w '\nHTTP %{http_code}\n' "$URL/health"

  baslik "Sunucu sertifikası ve TLS bağlantısı (client1'den, Python ssl, doğrulama açık)"
  calistir docker compose exec -T client1 python -c '
import socket, ssl
ctx = ssl.create_default_context(cafile="/certs/root.crt")
with socket.create_connection(("portal.g03.test", 443), timeout=5) as s:
    with ctx.wrap_socket(s, server_hostname="portal.g03.test") as t:
        c = t.getpeercert()
        print("TLS sürümü  :", t.version())
        print("Şifre takımı:", t.cipher()[0])
        print("Konu        :", c.get("subject"))
        print("Yayıncı     :", c.get("issuer"))
        print("Alt adlar   :", c.get("subjectAltName"))
        print("Geçerlilik  :", c["notBefore"], "->", c["notAfter"])
'

  # --- Yük dağıtımı: iki örnek ayrı kimlik döndürür ---
  baslik "Yük dağıtımı: 10 ardışık istek (round_robin, her istek yeni bağlantı)"
  LB=$(for i in $(seq 1 10); do "${CURL[@]}" --cacert /certs/root.crt "$URL/"; echo; done)
  echo "$LB"
  N1=$(grep -c '"instance": "app1"' <<<"$LB"); N2=$(grep -c '"instance": "app2"' <<<"$LB")
  echo "app1: $N1 istek   app2: $N2 istek"
  if [[ $N1 -ge 4 && $N2 -ge 4 ]]; then
    echo "SONUÇ: ✔ GEÇTİ - iki örnek de yanıt verdi, kimlikleri farklı"
  else
    echo "SONUÇ: ✘ HATA - yük iki örneğe dağılmadı"
  fi

  # --- Aktif sağlık kontrolü ---
  baslik "Aktif sağlık kontrolü: proxy logu (son 1 dakika, 'host is up' = /health başarılı)"
  docker compose logs --no-color --since 1m proxy 2>&1 | grep health_checker | tail -n 8

  baslik "Not"
  echo "Dış bağlantı (client -> proxy) TLS ile korunur. proxy -> app1/app2 arası backend ağında düz HTTP'dir (şifresiz)."
} 2>&1 | tee "$OUT/https_testleri.txt"

echo; echo "Kaydedildi: $OUT/https_testleri.txt"
grep -c "✔ GEÇTİ" "$OUT/https_testleri.txt" | xargs echo "Geçen test sayısı:"
grep -c "✘ HATA" "$OUT/https_testleri.txt" | xargs echo "Hatalı test sayısı:"
