#!/usr/bin/env bash
# Teslim zip'ini hazırlar (Kişi 1).
#   ./scripts/zip_hazirla.sh
# - Yalnız COMMIT EDİLMİŞ dosyalar girer (git archive HEAD).
# - Çıktı: repo dışındaki üst klasörde BA_2026_2027_g03.zip (varsa yenilenir).
# - Zip'te gizli dosya varsa HATA verir (çıkış kodu 1) ve zip oluşturulmaz.
# - Eksik teslim parçalarını listeler; eksik olması zip'i engellemez (çıkış kodu 0).
set -euo pipefail
cd "$(dirname "$0")/.."

AD=BA_2026_2027_g03.zip
HEDEF="$(cd .. && pwd)/$AD"
GECICI="$(mktemp -d)"
trap 'rm -rf "$GECICI"' EXIT

if [[ -n "$(git status --porcelain)" ]]; then
  echo "[zip] UYARI: commit edilmemiş değişiklikler var; bunlar zip'e GİRMEZ."
fi

git archive --format=zip -o "$GECICI/$AD" HEAD
# Zip'in kendi içeriği denetlenir (klasör satırları hariç)
unzip -Z1 "$GECICI/$AD" | grep -v '/$' > "$GECICI/liste.txt"

# --- 1) Gizli dosya kontrolü ---
gizli=$(grep -E '(^|/)\.env($|\.)|\.(key|pem)$|(^|/)passwd$|(^|/)certs/' "$GECICI/liste.txt" \
  | grep -vE '(^|/)\.env\.example$' || true)
if [[ -n "$gizli" ]]; then
  echo "[zip] HATA: zip'e girmemesi gereken dosyalar commit edilmiş:" >&2
  sed 's/^/  - /' <<< "$gizli" >&2
  exit 1
fi
echo "[zip] Gizli dosya kontrolü: temiz"

# --- 2) Teslim parçaları ---
eksik=0
say() { grep -ciE "$1" "$GECICI/liste.txt" || true; }
kontrol() {  # kontrol <açıklama> <bulunan> <gereken en az>
  if (( $2 >= $3 )); then
    echo "  tamam  $1 ($2)"
  else
    echo "  EKSİK  $1 (bulunan: $2, gereken: en az $3)"
    eksik=$((eksik + 1))
  fi
}
# Aynı grafiğin png/svg/pdf kopyaları tek grafik sayılır
grafik=$( { grep -iE '^results/figures/.*\.(png|svg|pdf|jpe?g)$' "$GECICI/liste.txt" || true; } \
  | sed 's/\.[^.]*$//' | sort -u | wc -l)
video=$(git show HEAD:contributions.md | grep 'Video Bağlantısı' | grep -cE 'https?://' || true)

echo "[zip] Teslim parçaları:"
kontrol "HTTP ham CSV (results/raw/)"            "$(say '^results/raw/.*http.*\.csv$')" 1
kontrol "MQTT ham CSV (results/raw/)"            "$(say '^results/raw/.*mqtt.*\.csv$')" 1
kontrol "Grafikler (results/figures/)"           "$grafik" 3
kontrol "Görev 5 kanıtları (evidence/gorev5/)"   "$(say '^evidence/gorev5/.*[^/.][^/]*\.[a-z0-9]+$')" 1
kontrol "PCAP dosyaları"                         "$(say '\.pcap(ng)?$')" 2
kontrol "rapor.pdf (kökte)"                      "$(say '^rapor\.pdf$')" 1
kontrol "Video bağlantısı (contributions.md)"    "$video" 1

mv -f "$GECICI/$AD" "$HEDEF"
echo "[zip] Oluşturuldu: $HEDEF"
echo "[zip] Dosya sayısı: $(wc -l < "$GECICI/liste.txt"), boyut: $(du -h --apparent-size "$HEDEF" | cut -f1)"
if (( eksik > 0 )); then
  echo "[zip] SONUÇ: $eksik parça EKSİK, henüz teslime hazır değil."
else
  echo "[zip] SONUÇ: tüm parçalar var."
fi
