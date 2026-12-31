# Hatalı deneme ve düzeltme (Kişi 1) — rapor Bölüm 9 için

**Tarih:** 2026-12-11 · **Ortam:** Ubuntu 22.04.5, Docker Engine (Linux)

## Belirti
Temiz klondan ilk `./scripts/up.sh` çalıştırmasında `scripts/setup.sh` yarıda kaldı:

```
Warning: File /mosquitto/config/passwd owner is not root. ...
mkdir: cannot create directory '.../config/mosquitto/certs': Permission denied
```

`ls -ld config/mosquitto` çıktısı klasörün sahibinin kullanıcı değil `1883 1883` olduğunu gösterdi.

## Neden
`setup.sh`, parola dosyasını üretmek için `eclipse-mosquitto` imajını **root** olarak çalıştırıp
`config/mosquitto` klasörünü `/mosquitto/config` yoluna bağlıyordu. İmajın giriş betiği root olarak
başladığında `/mosquitto` altını Mosquitto kullanıcısına (UID 1883) devrediyor; bağlanan ana makine
klasörü de bu yüzden UID 1883'e geçti ve betik `certs/` klasörünü oluşturamadı.
Betik Windows'ta (Docker Desktop) geliştirildiği için sorun orada görünmemişti; Linux'ta ortaya çıktı.

## Düzeltme
1. Klasörün sahipliği geri alındı: `sudo chown -R $USER:$USER config/mosquitto`
2. `setup.sh` içindeki `docker run` komutlarına `--user "$(id -u):$(id -g)"` eklendi. Konteyner ana makine
   kullanıcısıyla çalıştığı için sahiplik devri adımı hiç çalışmıyor.
3. Broker ve collector da `compose.yaml` içinde aynı kullanıcıyla çalışacak şekilde ayarlandı
   (`user: "${HOST_UID}:${HOST_GID}"`), böylece 600 izinli `server.key` / `passwd` dosyalarını okuyabiliyorlar.

## Sonuç
İkinci denemede `./scripts/up.sh` tek komutla 9 servisi başlattı; sensörler TLS ve parola ile broker'a bağlandı,
collector mesajları aldı. Sonraki temiz kurulum testi: `evidence/gorev1/temiz_kurulum.txt`.

## Kalan sınırlılık
Mosquitto 2.0.20, `passwd` dosyasının sahibi root olmadığında "gelecek sürümler bu dosyayı reddedecek"
uyarısı veriyor. Bu sürümde yalnız uyarıdır; ileride broker root olarak başlatılıp dosyalar
`root:mosquitto` sahipliğine alınabilir.
