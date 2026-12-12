# Kişi 2 taslağı — HTTPS kısmı ve Bölüm 8 (Kesinti analizi)

> Sonuçlar 12 Aralık 2026'da Linux ölçüm makinesinde alınan verilerle dolduruldu. Kalan tek boşluk:
> kesinti grafiğinin şekil numarası (8.6; Kişi 4 grafiği çizince).
> Kanıtlar: `evidence/gorev4/https_testleri.txt` (HTTPS), `results/raw/kesinti/` (kesinti; geçerli
> koşuların listesi `results/raw/kesinti/NOTLAR.md`'de).
> Kişi 4 bu metni ana rapora (`rapor_taslak.md`) yerleştirir.

---

## HTTPS ve yük dağıtımı (Bölüm 2–3 içine ya da Bölüm 8 öncesine)

**Mimari.** İstemciler (`client1`, `client2`) yalnız `users` ağındadır ve web hizmetine yalnız
`https://portal.g03.test/` adresinden, proxy (Caddy) üzerinden ulaşır. Proxy hem `users` hem
`backend` ağına bağlıdır; IP yönlendiricisi değildir, yalnız HTTP isteklerini iletir. `app1` ve
`app2` aynı kodun iki örneğidir (`src/web/app.py`), yalnız `backend` ağındadır ve ana makineye
port açmaz. Örneğin kimliği `INSTANCE_ID` ortam değişkeninden gelir; `GET /` kimliği, `GET /health`
200 döndürür.

**Sertifika.** Caddy kendi yerel sertifika otoritesini (`tls internal`) kullanır: bir kök (root)
ve bir ara (intermediate) sertifika üretir, `portal.g03.test` için kısa ömürlü sunucu sertifikasını
bu ara sertifikayla imzalar ve süresi dolmadan kendisi yeniler. Ölçümde kök sertifika
("Caddy Local Authority - 2026 ECC Root") 10 yıl, sunucu sertifikası ise yalnız 12 saat geçerliydi. İstemcilere **yalnız kök
sertifika** (`root.crt`) verilir; CA'nın özel anahtarı proxy'nin `caddy_data` volume'unda kalır
ve hiçbir istemciye ya da repoya girmez (`config/caddy/certs/` `.gitignore`'dadır).

**Doğrulama.** Bağlantılar `curl --cacert /certs/root.crt` ile, sertifika doğrulaması **açıkken**
test edildi; `-k` kullanılmadı. Kanıtta (`evidence/gorev4/https_testleri.txt`):

| Test | Beklenen | Sonuç |
|---|---|---|
| CA vermeden HTTPS | Reddedilir (yerel CA tanınmaz) | ✔ `curl: (60) unable to get local issuer certificate` |
| Ad yerine proxy IP'si (`10.77.10.10`) ile HTTPS | Reddedilir | ✔ `curl: (35) tlsv1 alert internal error` |
| Yalnız `root.crt` ile HTTPS | 200, HTTP/1.1, doğrulama = 0 | ✔ HTTP 200, HTTP/1.1, `ssl_verify_result=0` |
| `/health` proxy üzerinden | 200 | ✔ HTTP 200, `{"status": "ok"}` |
| 10 ardışık istek | app1 ve app2 sırayla | ✔ app1: 5, app2: 5 (app2, app1, app2, ...) |

IP ile bağlanma denemesinde reddi istemci değil sunucu yapar: Caddy yalnız `portal.g03.test` adı
için sertifika sunar; IP ile (SNI'da bu ad olmadan) gelen TLS bağlantısına sertifika sunmaz ve el
sıkışmayı hata uyarısıyla keser. İstemcide (`client1`) `/certs` içinde yalnız `root.crt` vardır.

Bağlantı TLSv1.3 (`TLS_AES_128_GCM_SHA256`) ile kuruldu; sunucu sertifikasının yayıncısı
"Caddy Local Authority - ECC Intermediate", alternatif adı `DNS:portal.g03.test`. Caddy'nin aktif
sağlık kontrolü logunda iki arka uç için de her 2 sn'de `"host is up"` görülür.

**Sınırlılık.** Dış bağlantı (istemci → proxy) TLS ile korunur. Proxy → app1/app2 arası `backend`
ağında **düz HTTP**'dir, yani iç trafik şifreli değildir. `backend` ağı `internal: true` olduğu ve
istemciler bu ağa bağlı olmadığı için bu trafiğe yalnız backend'deki servisler erişebilir. Daha güçlü
bir kurulumda proxy ile uygulamalar arasında da TLS (ya da karşılıklı TLS) kullanılabilir.

---

## 8. Kesinti analizi

### 8.1 Amaç ve mekanizma

Bu deney, bir web sunucusu (`app1`) durduğunda hizmetin `app2` üzerinden sürüp sürmediğini ve
kesintinin istemciye ne kadar yansıdığını ölçer. Mekanizma **"ikinci sunucuya yönlendirme" değildir**:
Caddy her iki arka ucu düzenli olarak `/health` ile yoklar (aktif sağlık kontrolü) ve istekleri
yalnız sağlıklı arka uçlar arasında dağıtır (yük dağıtımı). Başarısız bir istek diğer sunucuda
**yeniden denenmez**; bu bilinçli bir seçimdir, aksi hâlde kesinti istemciden gizlenir ve ölçülemezdi.

### 8.2 Yapılandırma (`config/caddy/Caddyfile`)

| Ayar | Değer | Anlamı |
|---|---|---|
| `lb_policy` | `round_robin` | Sağlıklı arka uçlar arasında sırayla |
| `health_uri` | `/health` | Yoklanan yol |
| `health_interval` | 2 sn | Yoklama aralığı |
| `health_timeout` | 1 sn | Bu sürede yanıt yoksa başarısız |
| `health_status` | 200 | Yalnız 200 sağlıklı sayılır |
| `lb_try_duration` | yok (0) | Yeniden deneme yok |

### 8.3 Yöntem (`scripts/kesinti.py`)

- İstekler `client1` konteynerinden gönderilir (`scripts/kesinti_istemci.py`): saniyede 1 istek,
  her istek **yeni bir TLS bağlantısı**, HTTP/1.1, 1 sn zaman aşımı, yalnız CA ile doğrulama.
- Ana makinedeki betik deney süresini yönetir: 30. sn'de `docker compose stop app1`,
  60. sn'de `docker compose start app1`, 90. sn'de deney biter (toplam 90 istek).
- Tüm zamanlar, istemcinin başladığı ana (t = 0) göre aynı ana makinenin monoton saatiyle ölçülür;
  konteyner ve ana makine saatleri arasındaki fark sonucu etkilemez.
- Her istek için kaydedilir: sıra no, planlanan ve gerçek başlangıç zamanı, süre, başarı,
  durum kodu, yanıt veren örnek (`app1`/`app2`), hata. Olayların komut ve tamamlanma zamanları,
  proxy/app1/app2 logları ayrıca saklanır.
- Deney 3 kez tekrarlandı (`--tekrar 1, 2, 3`), 12 Aralık 2026'da aynı Linux makinesinde,
  başka ağır iş çalışmadan. Makine: Ubuntu 20.04 (dual boot), Caddy v2.8.4,
  Docker 28.1.1, Docker Compose v2.35.1. Bir tekrar geçersiz sayılıp yeniden yapıldı (bkz. Bölüm 9).
- Sağlık kontrolünün tepki süresi, proxy logundaki ilk başarısız ve sonraki ilk başarılı
  `app1` sağlık kontrolü satırlarının, durdurma/başlatma komutlarının bitiş zamanına göre farkıyla ölçüldü.

### 8.4 Metrikler

- **Başarısız istek sayısı** (zaman aşımı ve hata dahil; hiçbir istek silinmez).
- **Kesinti aralığında (30–60 sn) yanıt veren örnekler** — beklenen: yalnız `app2`.
- **Toparlanma süresi:** `app1` durdurma komutundan sonra, ardışık 5 başarılı isteğin ilkinin
  başlangıcına kadar geçen süre. Hiç başarısız istek yoksa sonuç
  *"ölçüm çözünürlüğünde kesinti gözlenmedi"* olarak raporlanır.

### 8.5 Beklenti

`app1` durduğu an ile sağlık kontrolünün bunu fark ettiği an arasında en fazla
yaklaşık `health_interval + health_timeout` ≈ 3 sn geçer. Bu pencerede round robin isteklerin
yaklaşık yarısını `app1`'e gönderir; saniyede 1 istekle **0–2 başarısız istek** beklenir.
Ölçüm çözünürlüğü 1 sn olduğundan, 1 sn'den kısa bir kesinti hiç görünmeyebilir.
`app1` yeniden başladığında, sağlık kontrolü onu sağlıklı işaretleyene kadar ona trafik gitmez;
bu nedenle yeniden başlatmada başarısız istek beklenmez.

### 8.6 Sonuçlar

| Tekrar | Toplam istek | Başarısız | Başarısız istek | 30–60 sn yanıt veren | Toparlanma (sn) | app1 sağlıksız işaretlendi | app1 yeniden sağlıklı |
|---|---|---|---|---|---|---|---|
| 1 | 90 | 1 | 31. sn, zaman aşımı | yalnız app2 | 1,977 | +1,41 sn | +0,41 sn |
| 2 | 90 | 1 | 31. sn, zaman aşımı | yalnız app2 | 1,977 | +2,13 sn | +1,16 sn |
| 3 | 90 | 1 | 31. sn, zaman aşımı | yalnız app2 | 1,978 | +1,49 sn | +0,51 sn |
| **Ortalama (min–maks)** | 90 | **1 (1–1)** | | | **1,98 (1,977–1,978)** | **+1,68 (1,41–2,13) sn** | **+0,69 (0,41–1,16) sn** |

Son iki sütun: proxy logunda `app1` için ilk `"HTTP request failed"` satırının durdurma komutunun
bitişine, sonraki ilk `"host is up"` satırının başlatma komutunun bitişine göre gecikmesi.

Üç tekrarda da başarı oranı %98,9 (89/90). Yeniden başlatmada (60. sn ve sonrası) hiç başarısız
istek olmadı; `app1` ilk kez 61. ya da 62. sn'deki istekte yeniden yanıt verdi.

Saniyelik başarı durumu grafiği: Şekil ⟨n⟩ (Kişi 4, `results/figures/`).

### 8.7 Yorum ve sınırlılıklar

- **Sonuç beklentiyle uyumlu.** Her tekrarda tam 1 istek başarısız oldu (beklenti 0–2). `app1`
  30,3. sn'de durdu; 31. sn'deki istek round robin sırasıyla `app1`'e düştü. Sağlık kontrolü
  `app1`'i henüz işaretlememişti (işaretleme durdurmadan 1,4–2,1 sn sonra), bu yüzden Caddy isteği
  artık var olmayan `app1`'e iletmeye çalıştı ve istemci 1 sn sonra zaman aşımıyla vazgeçti.
  Hata kodu değil zaman aşımı görülmesinin nedeni budur: Caddy durmuş konteynere bağlanmayı
  beklerken istemcinin 1 sn'lik süresi doldu. Proxy logu bunu doğrular: bu istek üç tekrarda da
  Caddy'de durum kodu 0 ve 1,002 sn süreyle kayıtlıdır (istemci bağlantıyı kapattığında Caddy
  hâlâ yanıt bekliyordu).
- 32. sn'den itibaren tüm istekleri `app2` yanıtladı; kesinti aralığında (30–60 sn) `app1`'den
  hiç yanıt gelmedi. Böylece hizmet, tek sunucu durduğunda kullanıcıya en fazla bir isteklik
  (≈1 sn) kesintiyle sürdü. Toparlanma süresi (≈1,98 sn) tanım gereği durdurma komutundan
  32. sn'deki isteğe kadar geçen süredir ve ölçüm çözünürlüğüne (1 sn) bağlıdır.
- Sağlık kontrolünün tepki süresi (+1,41 – +2,13 sn), `health_interval` (2 sn) ile tutarlıdır:
  durdurma, iki yoklama arasında rastgele bir ana denk gelir. En kötü durumda bu süre ≈ 3 sn
  (2 sn aralık + 1 sn zaman aşımı) olur ve o zaman 2 istek başarısız olabilir.
- Başarısız istek sayısı round robin sırasına bağlıdır: üç tekrarda da istekler `app2` ile başladı,
  bu yüzden durdurmadan sonraki ilk istek (31. sn) her seferinde `app1`'e denk geldi. Sıra öbür
  türlü olsaydı bu istek `app2`'ye gider ve hiç başarısız istek görülmeyebilirdi. Yani "1 başarısız
  istek" bu kurulum için tipik bir değerdir, kesin bir sabit değildir.
- Tek istemci ve saniyede 1 istek: kısa kesintiler kaçabilir; daha sık istek ya da daha kısa
  `health_interval` daha ince çözünürlük verir, ama sağlık kontrolü yükünü artırır.
- Yeniden deneme kapalı olduğu için ölçülen kesinti istemcinin gerçekten gördüğü kesintidir.
  `lb_try_duration` açılsaydı başarısız istekler büyük olasılıkla `app2`'de tamamlanır ve kesinti
  gizlenirdi.
- `app1` SIGTERM'i yakalayıp hemen kapanır; aksi hâlde `docker stop` 10 sn bekler ve
  durma anı kayardı.

---

## Bölüm 9 ve 10 için Kişi 2 notları

**Bölüm 9 (hatalı deneme ve düzeltme) — ana örnek: kesilen deneme sonraki tekrarı bozdu.**
- *Ne oldu:* Bir kesinti denemesi Ctrl+C ile durduruldu. Ctrl+C yalnız ana makinedeki
  `kesinti.py`'yi durdurdu; `client1` içindeki istemci 90 sn dolana kadar istek göndermeye devam
  etti. ~13 sn sonra başlatılan 2. tekrar boyunca iki istemci aynı anda çalıştı.
- *Nasıl fark edildi:* Proxy logunda bu tekrarda `client1`'den 165 istek vardı (istemci 90
  gönderdi; geçerli tekrarlarda proxy de 90 görüyor). Round robin iki istemci arasında paylaşıldığı
  için bu tekrarın istekleri ilk 30 sn hep `app1`'e gitti.
- *Düzeltme:* `kesinti.py` artık (1) başlamadan önce `client1`'de kalmış istemciyi arar ve durdurur,
  (2) Ctrl+C'de konteynerdeki istemciyi de durdurur, `app1` durdurulmuş kaldıysa başlatır,
  (3) sonda proxy'nin gördüğü istek sayısını istemcininkiyle karşılaştırır, farklıysa koşuyu
  geçersiz ilan eder. Bozuk koşu silinmedi (`results/raw/kesinti/kesinti_20261212_214819_t2`,
  ayrıntı `NOTLAR.md`); 2. tekrar düzeltilmiş betikle yeniden yapıldı (`..._221947_t2`).

**Bölüm 9 — diğer notlar ve sınırlılıklar:**
- Ölçüm makinesi dual boot olduğu için Linux açılışta saati 3 saat ileri gösterdi ve internetten
  düzeltilince geri atladı. Kesinti sonuçlarını etkilemedi (süreler monoton saatle ölçülür; atlama
  deneyden önceydi), ama zaman damgasına dayanan ölçümler (MQTT gecikmesi) için risk olduğundan
  `timedatectl set-local-rtc 1` ile düzeltildi ve her ölçümden önce saat eşzamanlaması kontrol edildi.
- Asıl `compose.yaml` gelmeden önce kesinti ve HTTPS denemeleri ayrı bir deneme kurulumunda yapıldı;
  orada app'lerin IP'si dinamikti (ör. `10.77.30.2`). Kişi 1 sabit IP'lere geçince (`10.77.30.21/22`)
  test adresleri güncellendi, deneme kurulumu silindi. Rapordaki tüm sonuçlar Linux ölçüm makinesindendir.

**Bölüm 10 (katkılar, yapay zekâ):**
- Kişi 2: web uygulaması (`src/web/`), Caddy HTTPS/yük dağıtımı/sağlık kontrolü (`config/caddy/`),
  kesinti betikleri (`scripts/kesinti.py`, `scripts/kesinti_istemci.py`), HTTPS kanıt betiği
  (`scripts/kanit/gorev4_https.sh`), HTTPS kanıtları ve kesinti deneyi (3 tekrar) Linux ölçüm
  makinesinde, bu bölümler.
- Yapay zekâ desteği: kod ve bu taslak Claude (Claude Code) yardımıyla yazıldı; yapılandırma
  seçimleri ve sonuçlar Kişi 2 tarafından denendi ve doğrulandı.
