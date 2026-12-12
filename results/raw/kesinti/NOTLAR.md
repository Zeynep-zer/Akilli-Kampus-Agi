# Kesinti deneyi — koşu notları (Kişi 2)

Ölçüm makinesi: Ubuntu 20.04 (dual boot), tüm koşular aynı makinede.
Deney: `scripts/kesinti.py` — saniyede 1 istek, 30. sn `app1` durdur, 60. sn başlat, 90. sn bitir.

| Klasör | Tekrar | Durum |
|---|---|---|
| `kesinti_20261212_214615_t1` | 1 | ✔ Geçerli |
| `kesinti_20261212_214819_t2` | 2 | ✘ **GEÇERSİZ** — aşağıya bakın. Analize ve grafiklere katılmaz. |
| `kesinti_20261212_215035_t3` | 3 | ✔ Geçerli |
| ⟨yeniden yapılan 2. tekrar⟩ | 2 | ⟨yeniden koşulduktan sonra eklenecek⟩ |

## Geçersiz koşu: `kesinti_20261212_214819_t2` (hatalı deneme ve düzeltme)

**Ne oldu:** 2. tekrardan yaklaşık 13 sn önce başlatılan bir deneme Ctrl+C ile kesildi.
Ctrl+C yalnız ana makinedeki `kesinti.py`'yi durdurdu; `client1` konteynerinin içinde çalışan
`kesinti_istemci.py` durmadı ve 90 sn'lik süresi dolana kadar saniyede 1 istek göndermeye devam etti.
Hemen ardından başlatılan 2. tekrar boyunca **iki istemci aynı anda** istek gönderdi.

**Nasıl fark edildi:**
- Proxy logunda bu koşu süresince `client1`'den **165** istek var; istemci 90 gönderdi
  (geçerli koşularda proxy de 90 görüyor).
- Round robin iki istemci arasında paylaşıldığı için bu koşunun isteklerinin ilk 30 sn'si hep
  `app1`'e gitti (`111111...`); geçerli koşularda `2121...` diye sırayla gidiyor.
  Aynı sürede `app2.log`'da saniyede bir başka istek görünüyor.

**Etkisi:** Başarısız istek sayısı (1) ve toparlanma süresi (1,98 sn) diğer koşularla aynı çıktı,
ama deney koşulu (tek istemci, saniyede 1 istek, başka trafik yok) sağlanmadığı için koşu geçersiz
sayıldı ve silinmeden burada bırakıldı.

**Düzeltme (`scripts/kesinti.py`):**
1. Başlamadan önce `client1`'de çalışan eski `kesinti_istemci.py` aranır (`pgrep`), varsa durdurulur.
2. Ctrl+C ile kesilirse konteynerdeki istemci de durdurulur (`pkill`); `app1` durdurulmuş kaldıysa
   yeniden başlatılır; yarım deneyin klasörü silinir.
3. Sonda proxy logundaki `GET /` sayısı istemcinin gönderdiğiyle karşılaştırılır; farklıysa
   `ozet.json`'a "uyari" yazılır ve koşu geçersiz sayılır. (Bu kontrol eski üç koşuya uygulandığında
   yalnız bu koşuyu yakalıyor: t1 90/90, t2 90/165, t3 90/90.)

2. tekrar düzeltilmiş betikle yeniden koşuldu: ⟨klasör adı⟩.
