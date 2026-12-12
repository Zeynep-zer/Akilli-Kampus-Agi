#!/usr/bin/env bash
# Görev 3 kanıtı (DNS kısmı): users ağındaki portal.g03.test takma adının Docker'ın
# yerleşik DNS'i ile çözülmesi ve sonucun gerçek konteyner adresiyle karşılaştırılması.
#   ./scripts/kanit/gorev3_dns.sh
source "$(dirname "$0")/ortak.sh"
OUT=evidence/gorev3
mkdir -p "$OUT"

GERCEK=$(ip_of proxy users)

{
  baslik "Test zamanı"; date -Is
  baslik "client1 hangi DNS sunucusunu kullanıyor?"
  # 'search' satırı ana makinenin (ör. VPN) arama alanını içerebilir; gizlilik için maskelenir.
  calistir docker compose exec -T client1 cat /etc/resolv.conf \
    | sed 's/^search .*/search [ana makinenin arama alanı adı gizlendi]/'

  baslik "dig portal.g03.test (client1, users ağı)"
  calistir docker compose exec -T client1 dig portal.g03.test

  baslik "Karşılaştırma: DNS yanıtı vs gerçek konteyner adresi"
  DNS=$(docker compose exec -T client1 dig +short portal.g03.test | tr -d '\r')
  echo "DNS yanıtı (dig +short)            : $DNS"
  echo "proxy'nin users ağındaki gerçek IP'si: $GERCEK  (docker inspect)"
  if [[ "$DNS" == "$GERCEK" ]]; then echo "SONUÇ: ✔ AYNI"; else echo "SONUÇ: ✘ FARKLI"; fi

  baslik "Servis adı da çözülür: dig +short proxy"
  calistir docker compose exec -T client1 dig +short proxy

  baslik "Başka ağdaki servis çözülmez: dig app1 (client1 backend ağında değil)"
  calistir docker compose exec -T client1 dig app1

  baslik "Takma ad yalnız users ağında geçerli: sensor1 (devices) portal.g03.test'i çözemez"
  calistir docker compose exec -T sensor1 python -c "
import socket, sys
try:
    print(socket.gethostbyname('portal.g03.test'))
except Exception as e:
    print('ÇÖZÜLEMEDİ:', e); sys.exit(1)
"
} 2>&1 | tee "$OUT/dns_testi.txt"

echo; echo "Kaydedildi: $OUT/dns_testi.txt"
