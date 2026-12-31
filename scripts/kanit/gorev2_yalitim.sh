#!/usr/bin/env bash
# Görev 2 kanıtı: mimarideki iki doğrudan erişim yasağının testi.
#   client -> app IP adresi : engelli
#   sensor -> app IP adresi : engelli
# Hedefler ÇALIŞIRKEN test edilir (önce pozitif kontrol yapılır).
# Testler client/sensor konteynerlerinin içinden yapılır, ana makineden değil.
#   ./scripts/kanit/gorev2_yalitim.sh
source "$(dirname "$0")/ortak.sh"
OUT=evidence/gorev2
mkdir -p "$OUT"

APP1=$(ip_of app1 backend); APP2=$(ip_of app2 backend); PORT=8080
BROKER_DEV=$(ip_of broker devices); BROKER_BE=$(ip_of broker backend)

# Ham TCP bağlantı denemesi (sensör imajında curl yok; client ve sensörde Python var).
tcp_dene() {  # tcp_dene <servis> <ip> <port>
  docker compose exec -T "$1" python -c "
import socket, sys
try:
    socket.create_connection(('$2', $3), timeout=3).close()
    print('BAĞLANDI: $2:$3')
except Exception as e:
    print('BAĞLANAMADI: $2:$3 ->', type(e).__name__, e); sys.exit(1)
"
}

{
  baslik "Test zamanı"; date -Is
  baslik "Hedefler ayakta mı?"
  docker compose ps app1 app2 broker --format 'table {{.Service}}\t{{.Status}}'
  echo "app1=$APP1  app2=$APP2  port=$PORT  broker(devices)=$BROKER_DEV  broker(backend)=$BROKER_BE"

  # --- Pozitif kontroller: hedefler gerçekten yanıt veriyor ---
  pozitif_test "proxy -> app1 doğrudan (backend ağı içinden)" \
    docker compose exec -T proxy wget -qO- -T 3 "http://$APP1:$PORT/health"
  pozitif_test "proxy -> app2 doğrudan (backend ağı içinden)" \
    docker compose exec -T proxy wget -qO- -T 3 "http://$APP2:$PORT/health"
  pozitif_test "client1 -> proxy HTTPS (izinli yol, yalnız CA ile doğrulama)" \
    docker compose exec -T client1 curl -sS --http1.1 --cacert /certs/root.crt \
      -o /dev/null -w 'HTTP %{http_code}  sürüm %{http_version}  sertifika_doğrulama=%{ssl_verify_result}\n' \
      https://portal.g03.test/
  pozitif_test "sensor1 -> broker:8883 (izinli yol)" tcp_dene sensor1 "$BROKER_DEV" 8883

  # --- Yasak 1: client -> app IP adresi ---
  negatif_test "client1 -> app1 IP:port" \
    docker compose exec -T client1 curl -sS --connect-timeout 3 --max-time 5 "http://$APP1:$PORT/health"
  negatif_test "client1 -> app2 IP:port" \
    docker compose exec -T client1 curl -sS --connect-timeout 3 --max-time 5 "http://$APP2:$PORT/health"
  negatif_test "client2 -> app1 IP:port" \
    docker compose exec -T client2 curl -sS --connect-timeout 3 --max-time 5 "http://$APP1:$PORT/health"
  negatif_test "client1 -> app1 ad ile (users ağında 'app1' adı çözülmemeli)" \
    docker compose exec -T client1 curl -sS --connect-timeout 3 --max-time 5 "http://app1:$PORT/health"

  # --- Yasak 2: sensor -> app IP adresi ---
  negatif_test "sensor1 -> app1 IP:port" tcp_dene sensor1 "$APP1" "$PORT"
  negatif_test "sensor2 -> app2 IP:port" tcp_dene sensor2 "$APP2" "$PORT"

  # --- Ek: istemciler broker'a ulaşamaz (farklı ağ) ---
  negatif_test "client1 -> broker (devices IP):8883" tcp_dene client1 "$BROKER_DEV" 8883
  negatif_test "client1 -> broker (backend IP):8883" tcp_dene client1 "$BROKER_BE" 8883

  baslik "Testlerden sonra hedefler hâlâ ayakta mı?"
  docker compose ps app1 app2 broker --format 'table {{.Service}}\t{{.Status}}'
} 2>&1 | tee "$OUT/yalitim_testleri.txt"

echo; echo "Kaydedildi: $OUT/yalitim_testleri.txt"
grep -c "✔ GEÇTİ" "$OUT/yalitim_testleri.txt" | xargs echo "Geçen test sayısı:"
HATALI=$(grep -c "✘ HATA" "$OUT/yalitim_testleri.txt")
echo "Hatalı test sayısı: $HATALI"

# Çıkış kodu: hatalı test yoksa 0, varsa 1
[[ "$HATALI" == "0" ]]
