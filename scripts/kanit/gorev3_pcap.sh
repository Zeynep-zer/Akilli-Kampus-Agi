#!/usr/bin/env bash
# Görev 3 kanıtı (paket yakalama): client1'in ağ ad alanında iki kısa PCAP.
#   PCAP 1 (any arayüzü, loopback dahil): Docker yerleşik DNS sorgu/yanıtı
#   PCAP 2 (eth0)                       : ARP, TCP üçlü el sıkışma, TLS el sıkışma (HTTPS)
# Yakalama host'tan, client1'in ağ ad alanına girilerek yapılır (konteynere ek yetki gerekmez).
#   ./scripts/kanit/gorev3_pcap.sh   (sudo şifresi sorar; tcpdump ve tshark host'ta kurulu olmalı)
source "$(dirname "$0")/ortak.sh"
OUT=evidence/gorev3
mkdir -p "$OUT"
sudo -v   # şifreyi baştan sor

PID=$(pid_of client1)
P1="$OUT/pcap1_dns_any.pcap"
P2="$OUT/pcap2_arp_tcp_tls_eth0.pcap"
echo "client1 PID=$PID"

# Docker'ın gömülü DNS'i: 127.0.0.11:53'e giden sorgular konteynerin içindeki NAT kuralıyla
# dockerd'nin dinlediği rastgele bir porta yönlendirilir. Bu kuralı kanıt olarak kaydediyoruz
# ve PCAP'i çözümlerken bu portu "DNS" olarak tanıtıyoruz.
sudo nsenter -t "$PID" -n iptables -t nat -S > "$OUT/client1_dns_nat_kurallari.txt" 2>&1
DNS_UDP_PORT=$(grep -oP 'udp.*--to-destination 127\.0\.0\.11:\K[0-9]+' "$OUT/client1_dns_nat_kurallari.txt" | head -1)
echo "Docker DNS iç UDP portu: ${DNS_UDP_PORT:-bulunamadı}"

# ---------------- PCAP 1: DNS (any) ----------------
echo "[pcap1] DNS yakalanıyor..."
sudo timeout 6 nsenter -t "$PID" -n tcpdump -i any -U -Z root -w "$P1" 'host 127.0.0.11' 2>/dev/null &
sleep 1.5
docker compose exec -T client1 dig portal.g03.test > /dev/null
docker compose exec -T client1 dig proxy > /dev/null
wait

# ---------------- PCAP 2: ARP + TCP + TLS (eth0) ----------------
echo "[pcap2] ARP + TCP + TLS yakalanıyor..."
sudo nsenter -t "$PID" -n ip neigh flush all          # ARP önbelleğini boşalt: ARP yeniden görünsün
sudo timeout 6 nsenter -t "$PID" -n tcpdump -i eth0 -U -Z root -w "$P2" 'arp or tcp port 443' 2>/dev/null &
sleep 1.5
docker compose exec -T client1 curl -sS --http1.1 --cacert /certs/root.crt \
  -o /dev/null -w 'HTTP %{http_code}  sürüm %{http_version}\n' https://portal.g03.test/
wait

sudo chown "$(id -u):$(id -g)" "$P1" "$P2"

# ---------------- Paket numaralı özet ----------------
DECODE=()
[[ -n "${DNS_UDP_PORT:-}" ]] && DECODE=(-d "udp.port==$DNS_UDP_PORT,dns")
{
  baslik "PCAP 1: $P1  (any arayüzü, Docker DNS iç portu: ${DNS_UDP_PORT:-?})"
  tshark -r "$P1" "${DECODE[@]}"
  baslik "PCAP 2: $P2  (eth0)"
  tshark -r "$P2"
  baslik "PCAP 2 - yalnız ARP, SYN/SYN-ACK ve TLS el sıkışma paketleri"
  tshark -r "$P2" -Y 'arp || tcp.flags.syn==1 || tls.handshake'
  baslik "IP / MAC eşleştirmesi"
  echo "client1 users IP: $(ip_of client1 users)   proxy users IP: $(ip_of proxy users)"
  sudo nsenter -t "$PID" -n ip neigh
} 2>&1 | tee "$OUT/pcap_ozet.txt"

echo
echo "Kaydedildi: $P1, $P2, $OUT/pcap_ozet.txt"
echo "Wireshark'ta PCAP 1'i açınca DNS görünmezse: Analyze > Decode As > UDP port ${DNS_UDP_PORT:-?} -> DNS"
