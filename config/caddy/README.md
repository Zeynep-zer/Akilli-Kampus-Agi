# Proxy (Caddy) — HTTPS ve yük dağıtımı — Kişi 2

- Adres: `https://portal.g03.test/` (yalnız `users` ağından erişilir)
- TLS: Caddy'nin yerel CA'sı (`tls internal`). İstemciye **yalnız** `root.crt` verilir; CA anahtarı proxy'nin `/data` volume'unda kalır.
- Yük dağıtımı: `round_robin` → app1, app2, app1, ...
- Proxy iki ağa bağlı: `users` (istemciler) ve `backend` (app1/app2). Yönlendirici (router) değildir; sadece HTTP isteklerini iletir.
- **Not (rapor):** Dış bağlantı TLS ile korunur. Proxy → app1/app2 arası düz HTTP'dir, yani backend içindeki trafik şifreli değildir.

## Dosyalar

| Dosya | Açıklama |
|---|---|
| `Caddyfile` | Proxy yapılandırması (asıl kurulumda da bu kullanılacak) |
| `compose.dev.yaml` | **Sadece geliştirme denemesi.** Asıl `compose.yaml`'ı Kişi 1 yazar |
| `dev-client/Dockerfile` | Deneme kurulumundaki client1: curl + python |
| `../../scripts/kesinti.py`, `kesinti_istemci.py` | Kesinti deneyi |
| `certs/root.crt` | Çalıştırınca proxy'den kopyalanır; `.gitignore`'da, repoya girmez |

## Deneme (repo kök klasöründen, PowerShell)

```
docker compose -f config/caddy/compose.dev.yaml up -d --build
docker compose -f config/caddy/compose.dev.yaml cp proxy:/data/caddy/pki/authorities/local/root.crt config/caddy/certs/root.crt
```

Testler (hepsi **client1 konteynerinden**):

```
# 1) CA vermeden -> hata vermeli (curl: (60) SSL certificate problem)
docker compose -f config/caddy/compose.dev.yaml exec client1 curl --http1.1 https://portal.g03.test/

# 2) Sadece CA sertifikasıyla -> 200
docker compose -f config/caddy/compose.dev.yaml exec client1 curl --http1.1 --cacert /certs/root.crt https://portal.g03.test/

# 3) /health -> 200
docker compose -f config/caddy/compose.dev.yaml exec client1 curl --http1.1 --cacert /certs/root.crt https://portal.g03.test/health

# 4) client -> app1 doğrudan -> zaman aşımı (client backend ağında değil)
docker compose -f config/caddy/compose.dev.yaml exec client1 curl --max-time 3 http://10.77.30.2:8080/
```

2 numaralı komutu birkaç kez çalıştırınca `"instance"` sırayla `app1` / `app2` gelir.

Kapatma: `docker compose -f config/caddy/compose.dev.yaml down` (CA'yı da silmek için `down -v`).

## Yük dağıtımı ve sağlık kontrolü politikası

| Ayar | Değer | Anlamı |
|---|---|---|
| `lb_policy` | `round_robin` | Sağlıklı arka uçlar arasında sırayla dağıt |
| `health_uri` | `/health` | Caddy her arka uca bu yolu sorar |
| `health_interval` | `2s` | Her 2 saniyede bir kontrol |
| `health_timeout` | `1s` | 1 sn içinde yanıt yoksa başarısız |
| `health_status` | `200` | Sadece 200 sağlıklı sayılır |
| `lb_try_duration` | verilmedi (0) | Başarısız istek diğer sunucuda **yeniden denenmez** |

- Bir arka uç sağlık kontrolünde başarısız olursa, tekrar başarılı olana kadar ona istek gönderilmez.
- Bu **"ikinci sunucuya yönlendirme" değildir**: Caddy, sağlık kontrolü sonucuna göre sağlıklı arka uçlar arasında yük dağıtır.
- app1 durduğu an ile sağlık kontrolünün bunu fark ettiği an arasında (en fazla ~2 sn + 1 sn timeout) app1'e düşen istekler başarısız olabilir. Bu pencere kesinti deneyinde ölçülür.
- Proxy logunda: `"host is up"` = kontrol başarılı, `"HTTP request failed" ... app1:8080` = app1 sağlıksız.

## Kesinti deneyi (`scripts/kesinti.py`)

Kurulum çalışırken, repo kök klasöründen:

```
python scripts/kesinti.py --compose config/caddy/compose.dev.yaml --tekrar 1
```

- Saniyede 1 istek, 1 sn timeout. İstekler **client1 konteynerinden** gider (`scripts/kesinti_istemci.py` konteynere kopyalanıp orada çalışır).
- 30. sn `docker compose stop app1`, 60. sn `docker compose start app1`, 90. sn biter.
- Kayıtlar `results/raw/kesinti/<deney_id>/` altına: `istekler.csv`, `olaylar.csv`, `proxy.log`, `app1.log`, `app2.log`, `ozet.json`.
- Toparlanma süresi = app1 durdurma komutundan sonraki ilk 5 ardışık başarılı isteğin başlangıcına kadar geçen süre. Başarısız istek yoksa özet "Ölçüm çözünürlüğünde kesinti gözlenmedi." der.
- Asıl deneyde (Hafta 4) 3 tekrar: `--tekrar 1`, `--tekrar 2`, `--tekrar 3`. Asıl compose ile çalıştırırken `--compose compose.yaml` verin.
- İstemci konteynerinde `python3` olmalı (deneme kurulumunda `dev-client/Dockerfile` bunu sağlar).
