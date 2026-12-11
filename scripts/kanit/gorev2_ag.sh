#!/usr/bin/env bash
# Görev 2 kanıtı: ağ inceleme çıktısı, her konteynerin ip addr / ip route çıktısı,
# ana makineye açılan portlar.
#   ./scripts/kanit/gorev2_ag.sh   (sudo şifresi sorabilir: konteyner ağ ad alanına girmek için)
source "$(dirname "$0")/ortak.sh"
OUT=evidence/gorev2
mkdir -p "$OUT"

# 0) Ana makinenin rotaları: 10.77.x.x alt ağlarının VPN/kampüs ağlarıyla çakışmadığını gösterir
{ baslik "Ana makine: ip route"; ip route; } > "$OUT/ana_makine_rotalari.txt"

# 1) Ağların ham inceleme çıktısı (JSON) + okunaklı özet
for net in users devices backend; do
  docker network inspect "akilli-kampus_$net" > "$OUT/network_inspect_$net.json"
done
{
  baslik "Ağ özeti"
  for net in users devices backend; do
    docker network inspect -f \
      '{{.Name}}  internal={{.Internal}}  subnet={{range .IPAM.Config}}{{.Subnet}} gateway={{.Gateway}}{{end}}' \
      "akilli-kampus_$net"
    docker network inspect -f \
      '{{range .Containers}}    {{printf "%-28s" .Name}} {{.IPv4Address}}{{"\n"}}{{end}}' \
      "akilli-kampus_$net"
  done
} > "$OUT/ag_ozeti.txt"

# 2) Her konteynerin arayüzleri ve rotaları.
#    Bazı imajlarda 'ip' komutu yok; bu yüzden host'taki 'ip' ile konteynerin ağ ad alanına girilir.
{
  for svc in proxy app1 app2 broker sensor1 sensor2 collector client1 client2; do
    pid=$(pid_of "$svc")
    baslik "$svc (PID $pid)"
    echo "--- ip -br addr ---"; sudo nsenter -t "$pid" -n ip -br addr
    echo "--- ip route ---";    sudo nsenter -t "$pid" -n ip route
  done
} > "$OUT/ip_addr_route.txt"

# 3) Ana makineye açılan portlar: yalnız proxy, yalnız 127.0.0.1
{
  baslik "docker compose ps (Ports sütunu)"
  docker compose ps --format 'table {{.Service}}\t{{.Ports}}'
  baslik "Ana makinede dinlenen TCP portları (8443 dışında Docker portu olmamalı)"
  sudo ss -tlnp | grep -E 'docker-proxy|State' || true
} > "$OUT/acik_portlar.txt"

cat "$OUT/ana_makine_rotalari.txt" "$OUT/ag_ozeti.txt" "$OUT/ip_addr_route.txt" "$OUT/acik_portlar.txt"
echo; echo "Kaydedildi: $OUT/"
