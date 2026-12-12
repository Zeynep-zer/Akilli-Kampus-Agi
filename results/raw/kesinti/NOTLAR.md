# Kesinti deneyi — koşu notları (Kişi 2)

Ölçüm makinesi: Ubuntu 20.04 (dual boot), tüm koşular aynı makinede.
Deney: `scripts/kesinti.py` — saniyede 1 istek, 30. sn `app1` durdur, 60. sn başlat, 90. sn bitir.

| Klasör | Tekrar | Durum |
|---|---|---|
| `kesinti_20261212_214615_t1` | 1 | ✔ Geçerli |
| `kesinti_20261212_214819_t2` | 2 | ✘ **GEÇERSİZ** — aşağıya bakın. Analize ve grafiklere katılmaz. |
| `kesinti_20261212_215035_t3` | 3 | ✔ Geçerli |
| `kesinti_20261212_221947_t2` | 2 | ✔ Geçerli — düzeltilmiş betikle yeniden yapılan 2. tekrar (proxy 90 / istemci 90) |

**Analizde kullanılan üç tekrar:** `..._214615_t1`, `..._221947_t2`, `..._215035_t3`.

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

2. tekrar düzeltilmiş betikle yeniden koşuldu: `kesinti_20261212_221947_t2`
(uyarı yok, proxy 90 / istemci 90, `onceki_istemci_temizlendi: false`).

## Not: ölçüm makinesinin saati (dual boot)

`kesinti_20261212_221947_t2` koşusundan önce Linux açıldığında sistem saati 3 saat ileriydi
(Windows donanım saatini yerel saat, Linux UTC olarak okuyor). Konteynerler bu yanlış saatle başladı;
saat internetten düzeltilince 22:11:59 → 19:12:00 (UTC) geri atladı. Bu, deneyden ~7 dakika önce
oldu; deney süresince saat atlamadı.

- **Sonuca etkisi yok:** `kesinti.py` süreleri sistem saatinden bağımsız (monoton saat) ölçer.
- **Tek etkisi:** `docker compose logs --since` deney başlangıcından önceki (yanlış zaman damgalı)
  satırları da aldı; bu koşunun `proxy.log`, `app1.log`, `app2.log` dosyaları bu yüzden uzundur.
  Analizde yalnız deney penceresindeki satırlar kullanıldı.
- **Önlem:** Linux'ta `sudo timedatectl set-local-rtc 1 --adjust-system-clock`; her ölçümden önce
  `timedatectl` çıktısında `System clock synchronized: yes` kontrol edilir. Bu özellikle MQTT gecikme
  ölçümü (alınma − gönderme zamanı) için önemlidir.

## Sonuç özeti (üç geçerli tekrar)

| Tekrar | Başarısız | Başarısız istek | 30–60 sn yanıt veren | Toparlanma (sn) | app1 sağlıksız işaretlendi | app1 yeniden sağlıklı |
|---|---|---|---|---|---|---|
| 1 | 1 / 90 | 31. sn (1 sn zaman aşımı) | app2 | 1,977 | durdurmadan +1,41 sn | başlatmadan +0,41 sn |
| 2 | 1 / 90 | 31. sn (1 sn zaman aşımı) | app2 | 1,977 | +2,13 sn | +1,16 sn |
| 3 | 1 / 90 | 31. sn (1 sn zaman aşımı) | app2 | 1,978 | +1,49 sn | +0,51 sn |

Sağlık kontrolü zamanları `proxy.log`'daki ilk `"HTTP request failed" app1:8080` ve sonraki ilk
`"host is up" app1:8080` satırlarının, `olaylar.csv`'deki komut bitiş zamanına (`zaman_utc`) göre farkıdır.
