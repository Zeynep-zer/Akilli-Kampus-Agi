#!/usr/bin/env bash
# Görev 1 kanıtı: sürüm listesi, Compose yapılandırma kontrolü, çalışan servis listesi.
#   ./scripts/kanit/gorev1_ortam.sh   (sistem ./scripts/up.sh ile açıkken)
source "$(dirname "$0")/ortak.sh"
OUT=evidence/gorev1
mkdir -p "$OUT"

{
  baslik "Tarih"; date -Is
  baslik "İşletim sistemi"; grep -E '^(PRETTY_NAME|VERSION_ID)=' /etc/os-release; uname -a
  baslik "Docker"; docker --version; docker compose version
  docker info --format 'Server: {{.ServerVersion}}  Storage: {{.Driver}}  Cgroup: {{.CgroupVersion}}'
  baslik "Ağ araçları (ana makine)"
  tcpdump --version 2>&1 | head -1
  tshark --version 2>/dev/null | head -1
  dig -v 2>&1 | head -1
  tc -V 2>&1 | head -1
} > "$OUT/surumler.txt"

{
  baslik "compose.yaml içindeki hazır imajlar (sürüm etiketi + digest, latest yok)"
  grep -E '^\s+image:' compose.yaml | sed 's/^ *//'
  baslik "Derlenen imajların temel imajları (Dockerfile FROM satırları)"
  grep -H '^FROM' src/*/Dockerfile
  baslik "Yerel imaj deposundaki digest'ler (doğrulama)"
  for img in caddy:2.8.4 eclipse-mosquitto:2.0.20; do
    printf '%-28s %s\n' "$img" "$(docker image inspect --format '{{index .RepoDigests 0}}' "$img" 2>/dev/null || echo 'yerelde yok')"
  done
  echo "Not: python temel imajları BuildKit önbelleğinde tutulur; digest'leri derleme çıktısında görünür."
} > "$OUT/imaj_surumleri.txt"

{
  baslik "docker compose config --quiet"
  # Not: tam 'config' çıktısı .env'deki parolaları gösterdiği için kaydedilmez.
  if docker compose config --quiet; then echo "SONUÇ: compose.yaml GEÇERLİ"; else echo "SONUÇ: HATA"; fi
  baslik "Tanımlı servisler"; docker compose config --services
  baslik "Tanımlı ağlar"; docker compose config --networks
} > "$OUT/compose_config_kontrol.txt" 2>&1

{
  baslik "Çalışan servisler (docker compose ps)"
  docker compose ps --format 'table {{.Service}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}'
} > "$OUT/calisan_servisler.txt"

cat "$OUT"/*.txt
echo; echo "Kaydedildi: $OUT/"
