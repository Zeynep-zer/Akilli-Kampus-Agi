# Web uygulaması (app1 / app2) — Kişi 2

Aynı kod iki örnek olarak çalışır. Örneğin kimliği `INSTANCE_ID` ortam değişkeninden gelir.
Sadece Python standart kütüphanesi kullanılır, ek paket kurulmaz.

## Uç noktalar

| Yol | Yanıt | Açıklama |
|---|---|---|
| `GET /` | `200` `{"instance": "app1", "hostname": "...", "time": "..."}` | Hangi örneğin yanıt verdiğini gösterir (yük dağıtımı kanıtı) |
| `GET /health` | `200` `{"status": "ok", "instance": "app1"}` | Caddy sağlık kontrolü bu yolu kullanacak |
| diğer | `404` | |

## Ortam değişkenleri

| Değişken | Varsayılan | Açıklama |
|---|---|---|
| `INSTANCE_ID` | `unknown` | `app1` veya `app2` |
| `PORT` | `8080` | Konteyner içinde dinlenen port |

## Compose'a ekleme (Kişi 1 için)

```yaml
services:
  app1:
    build: ./src/web
    environment:
      INSTANCE_ID: app1
    networks: [backend]
  app2:
    build: ./src/web
    environment:
      INSTANCE_ID: app2
    networks: [backend]
```

- app1/app2 **yalnız `backend` ağında**. `ports:` **yok**; ana makineye açılmazlar.
  Dışarıdan erişim sadece proxy (Caddy) üzerinden olacak. Proxy, `app1:8080` ve `app2:8080` adreslerine bağlanır.
- Her istek zaman damgasıyla stdout'a yazılır: `docker compose logs app1` (kesinti deneyi kanıtı).
- Uygulama SIGTERM'i yakalar, `docker compose stop app1` 1 saniyenin altında durdurur (10 sn beklemez).

## Tek başına deneme (geliştirme için)

```
cd src/web
docker build -t campus-web:0.1 .
docker run -d --name app1 -e INSTANCE_ID=app1 -p 127.0.0.1:8080:8080 campus-web:0.1
curl http://127.0.0.1:8080/
curl http://127.0.0.1:8080/health
docker rm -f app1
```

`-p 127.0.0.1:8080:8080` sadece bu yerel deneme içindir; asıl kurulumda port açılmaz.
