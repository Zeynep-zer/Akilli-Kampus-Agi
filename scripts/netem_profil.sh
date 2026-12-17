#!/usr/bin/env bash
# tc netem profil scripti.
#
# Kullanım (repo kökünden, compose.yaml'ın olduğu yerden):
#   scripts/netem_profil.sh <P0|P1|P2> <servis> [<servis> ...]
#
# Örnekler:
#   scripts/netem_profil.sh P1 client1              # HTTP deneyi için
#   scripts/netem_profil.sh P2 sensor1 sensor2      # MQTT deneyi için
#   scripts/netem_profil.sh P0 client1              # kuralı kaldırır (referans)
#
# Profiller (deney matrisi):
#   P0 : ek gecikme yok, paket kaybı yok  (referans)
#   P1 : 50 ms ek çıkış gecikmesi, %0 kayıp
#   P2 : 50 ms ek çıkış gecikmesi, %1 paket kaybı
#
# Kurallar:
#   - Kural yalnızca verilen servisin (deney istemcisi veya sensör) ÇIKIŞ
#     arayüzüne eklenir; ana makineye ve diğer konteynerlere dokunulmaz.
#   - Her profilden önce eski kural kaldırılır.
#   - Uygulamadan önce ve sonra kısa ping + qdisc çıktısı kaydedilir.
#   - Ping yalnızca ağ kontrolüdür; uygulama ölçümleri ayrı yapılır.
#
# Ortam değişkenleri (hepsi isteğe bağlı):
#   IFACE        konteynerdeki çıkış arayüzü            (varsayılan: eth0)
#   PING_TARGET  ping atılacak servis adı               (client* -> proxy, sensor* -> broker)
#   PING_COUNT   ping sayısı                            (varsayılan: 5)
#   EVIDENCE_DIR kanıtların yazılacağı klasör           (varsayılan: evidence/netem)
#   COMPOSE      compose komutu                         (varsayılan: docker compose)

set -u -o pipefail

PROFIL="${1:-}"
if [ -z "$PROFIL" ] || [ "$#" -lt 2 ]; then
    sed -n '2,19p' "$0" | sed 's/^# \{0,1\}//'
    exit 1
fi
shift
SERVISLER=("$@")

IFACE="${IFACE:-eth0}"
PING_COUNT="${PING_COUNT:-5}"
EVIDENCE_DIR="${EVIDENCE_DIR:-evidence/netem}"
COMPOSE="${COMPOSE:-docker compose}"

case "$PROFIL" in
    P0) NETEM_ARGS="" ;;
    P1) NETEM_ARGS="delay 50ms" ;;
    P2) NETEM_ARGS="delay 50ms loss 1%" ;;
    *)  echo "Geçersiz profil: $PROFIL (P0, P1 veya P2 olmalı)" >&2; exit 1 ;;
esac

# Konteynerin içinde root olarak komut çalıştırır
kos() {
    local servis="$1"; shift
    $COMPOSE exec -T -u root "$servis" "$@"
}

hedef_bul() {
    case "$1" in
        client*) echo "proxy" ;;
        sensor*) echo "broker" ;;
        *)       echo "${PING_TARGET:-}" ;;
    esac
}

hata=0
for SERVIS in "${SERVISLER[@]}"; do
    HEDEF="${PING_TARGET:-$(hedef_bul "$SERVIS")}"
    KLASOR="$EVIDENCE_DIR/${PROFIL}_${SERVIS}_$(date -u +%Y%m%dT%H%M%SZ)"
    mkdir -p "$KLASOR"
    echo "== $SERVIS: profil $PROFIL ($IFACE) -> $KLASOR"

    if ! kos "$SERVIS" ip link show "$IFACE" > "$KLASOR/arayuz.txt" 2>&1; then
        echo "HATA: $SERVIS içinde '$IFACE' arayüzü yok. IFACE=... ile doğru adı ver." >&2
        hata=1; continue
    fi

    # 1) Eski kuralı kaldır (yoksa hata vermesi normal)
    kos "$SERVIS" tc qdisc del dev "$IFACE" root > "$KLASOR/eski_kural_silme.txt" 2>&1 || true

    # 2) Uygulamadan ÖNCE: qdisc + ping
    kos "$SERVIS" tc qdisc show dev "$IFACE" > "$KLASOR/qdisc_once.txt" 2>&1
    if [ -n "$HEDEF" ]; then
        kos "$SERVIS" ping -c "$PING_COUNT" "$HEDEF" > "$KLASOR/ping_once.txt" 2>&1 \
            || echo "UYARI: ping_once başarısız (ping yüklü mü? hedef: $HEDEF)" >&2
    fi

    # 3) Profili uygula (P0'da kural eklenmez)
    if [ -n "$NETEM_ARGS" ]; then
        if ! kos "$SERVIS" tc qdisc add dev "$IFACE" root netem $NETEM_ARGS > "$KLASOR/uygula.txt" 2>&1; then
            echo "HATA: netem uygulanamadı (NET_ADMIN ve iproute2 var mı?):" >&2
            cat "$KLASOR/uygula.txt" >&2
            hata=1; continue
        fi
    fi

    # 4) Uygulamadan SONRA: qdisc + ping
    kos "$SERVIS" tc qdisc show dev "$IFACE" > "$KLASOR/qdisc_sonra.txt" 2>&1
    if [ -n "$HEDEF" ]; then
        kos "$SERVIS" ping -c "$PING_COUNT" "$HEDEF" > "$KLASOR/ping_sonra.txt" 2>&1 \
            || echo "UYARI: ping_sonra başarısız" >&2
    fi

    # 5) Doğrulama: kural beklendiği gibi mi?
    if [ -n "$NETEM_ARGS" ]; then
        if grep -q "netem" "$KLASOR/qdisc_sonra.txt"; then
            echo "TAMAM: $SERVIS -> $(grep netem "$KLASOR/qdisc_sonra.txt")"
        else
            echo "HATA: $SERVIS içinde netem kuralı görünmüyor" >&2; hata=1
        fi
    else
        if grep -q "netem" "$KLASOR/qdisc_sonra.txt"; then
            echo "HATA: P0 için kural kalmamalıydı" >&2; hata=1
        else
            echo "TAMAM: $SERVIS -> netem kuralı yok (referans)"
        fi
    fi
done

exit "$hata"
