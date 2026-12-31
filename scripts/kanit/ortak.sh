# Kanıt betiklerinin ortak yardımcıları (doğrudan çalıştırılmaz; diğer betikler "source" eder).
set -uo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../.."

# Bir servisin konteyner PID'i (ağ ad alanına host'tan girmek için)
pid_of() {
  docker inspect -f '{{.State.Pid}}' "$(docker compose ps -q "$1")"
}

# Bir servisin belirli bir ağdaki IP adresi (örn. ip_of proxy users)
ip_of() {
  docker inspect -f "{{(index .NetworkSettings.Networks \"akilli-kampus_$2\").IPAddress}}" \
    "$(docker compose ps -q "$1")"
}

baslik() { printf '\n========== %s ==========\n' "$*"; }

# Komutu ekrana yazar, çalıştırır, çıkış kodunu gösterir.
calistir() {
  printf '$ %s\n' "$*"
  "$@" 2>&1
  local kod=$?
  printf '[çıkış kodu: %s]\n' "$kod"
  return $kod
}

# Engellenmesi BEKLENEN erişim: komut başarısız olursa test geçer.
negatif_test() {
  local ad="$1"; shift
  baslik "NEGATİF TEST: $ad (beklenen: bağlantı BAŞARISIZ)"
  if calistir "$@"; then
    echo "SONUÇ: ✘ HATA - bağlantı kuruldu, yasak çalışmıyor!"
  else
    echo "SONUÇ: ✔ GEÇTİ - erişim engellendi"
  fi
}

# İzin verilen erişim: komut başarılı olursa test geçer.
pozitif_test() {
  local ad="$1"; shift
  baslik "POZİTİF TEST: $ad (beklenen: BAŞARILI)"
  if calistir "$@"; then
    echo "SONUÇ: ✔ GEÇTİ"
  else
    echo "SONUÇ: ✘ HATA - izinli erişim çalışmadı"
  fi
}
