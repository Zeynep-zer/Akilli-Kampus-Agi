# Kişi 2 taslağı — HTTPS kısmı ve Bölüm 8 (Kesinti analizi)

> Taslak. `⟨...⟩` ile işaretli yerler Linux ölçüm makinesindeki asıl deneyden sonra doldurulacak.
> Kanıtlar: `evidence/gorev4/https_testleri.txt` (HTTPS), `results/raw/kesinti/<deney_id>/` (kesinti).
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
bu ara sertifikayla imzalar ve süresi dolmadan kendisi yeniler. İstemcilere **yalnız kök
sertifika** (`root.crt`) verilir; CA'nın özel anahtarı proxy'nin `caddy_data` volume'unda kalır
ve hiçbir istemciye ya da repoya girmez (`config/caddy/certs/` `.gitignore`'dadır).

**Doğrulama.** Bağlantılar `curl --cacert /certs/root.crt` ile, sertifika doğrulaması **açıkken**
test edildi; `-k` kullanılmadı. Kanıtta (`evidence/gorev4/https_testleri.txt`):

| Test | Beklenen | Sonuç |
|---|---|---|
| CA vermeden HTTPS | Reddedilir (yerel CA tanınmaz) | ⟨✔ / curl hata kodu⟩ |
| Ad yerine proxy IP'si ile HTTPS | Reddedilir (ad doğrulaması) | ⟨✔⟩ |
| Yalnız `root.crt` ile HTTPS | 200, HTTP/1.1, doğrulama = 0 | ⟨✔⟩ |
| `/health` proxy üzerinden | 200 | ⟨✔⟩ |
| 10 ardışık istek | app1 ve app2 sırayla | ⟨app1: 5, app2: 5⟩ |

TLS sürümü ⟨TLSv1.3⟩, sunucu sertifikasının yayıncısı ⟨Caddy Local Authority - ECC Intermediate⟩.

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
- Deney 3 kez tekrarlandı (`--tekrar 1, 2, 3`), aynı Linux makinesinde, başka ağır iş çalışmadan.
  ⟨Makine: Ubuntu 20.04, Docker ⟨sürüm⟩, Compose ⟨sürüm⟩⟩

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

| Tekrar | Toplam istek | Başarısız | Başarısız istek zamanları (sn) | 30–60 sn yanıt veren | Toparlanma (sn) |
|---|---|---|---|---|---|
| 1 | ⟨90⟩ | ⟨⟩ | ⟨⟩ | ⟨app2⟩ | ⟨⟩ |
| 2 | ⟨90⟩ | ⟨⟩ | ⟨⟩ | ⟨app2⟩ | ⟨⟩ |
| 3 | ⟨90⟩ | ⟨⟩ | ⟨⟩ | ⟨app2⟩ | ⟨⟩ |
| Ortalama (min–maks) | | ⟨⟩ | | | ⟨⟩ |

Proxy logunda `app1` için ilk başarısız sağlık kontrolü, durdurmadan ⟨x⟩ sn sonra görüldü
(`"HTTP request failed" ... app1:8080`); yeniden başlatmadan ⟨y⟩ sn sonra `"host is up"`.

Saniyelik başarı durumu grafiği: Şekil ⟨n⟩ (Kişi 4, `results/figures/`).

### 8.7 Yorum ve sınırlılıklar

- ⟨Sonuçların beklentiyle karşılaştırılması: başarısız istek oldu mu, kaç tane, neden.⟩
- Tek istemci ve saniyede 1 istek: kısa kesintiler kaçabilir; daha sık istek ya da daha kısa
  `health_interval` daha ince çözünürlük verir, ama sağlık kontrolü yükünü artırır.
- Yeniden deneme kapalı olduğu için ölçülen kesinti istemcinin gerçekten gördüğü kesintidir.
  `lb_try_duration` açılsaydı başarısız istekler büyük olasılıkla `app2`'de tamamlanır ve kesinti
  gizlenirdi.
- `app1` SIGTERM'i yakalayıp hemen kapanır; aksi hâlde `docker stop` 10 sn bekler ve
  durma anı kayardı.

---

## Bölüm 9 ve 10 için Kişi 2 notları

**Bölüm 9 (hatalı deneme ve düzeltme) adayları:**
- Asıl `compose.yaml` gelmeden önce kesinti ve HTTPS denemeleri ayrı bir deneme kurulumunda yapıldı;
  orada app'lerin IP'si dinamikti (ör. `10.77.30.2`). Kişi 1 sabit IP'lere geçince (`10.77.30.21/22`)
  test adresleri güncellendi, deneme kurulumu silindi.
- ⟨Asıl deneyde başka bir sorun çıkarsa buraya.⟩

**Bölüm 10 (katkılar, yapay zekâ):**
- Kişi 2: web uygulaması (`src/web/`), Caddy HTTPS/yük dağıtımı/sağlık kontrolü (`config/caddy/`),
  kesinti betikleri (`scripts/kesinti.py`, `scripts/kesinti_istemci.py`), HTTPS kanıt betiği
  (`scripts/kanit/gorev4_https.sh`), bu bölümler.
- Yapay zekâ desteği: kod ve bu taslak Claude (Claude Code) yardımıyla yazıldı; yapılandırma
  seçimleri ve sonuçlar Kişi 2 tarafından denendi ve doğrulandı.
