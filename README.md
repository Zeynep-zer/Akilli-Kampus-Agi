# Akıllı Kampüs Ağı (Grup g03)

## Ortak isimler
- Grup no: g03
- Ağlar: users, devices, backend
- Alt ağlar: 10.77.10.0/24, 10.77.20.0/24, 10.77.30.0/24
- Servisler: proxy, app1, app2, broker, sensor1, sensor2, collector, client1, client2
- MQTT konu deseni: campus/g03/sensor1/temperature
- Final ölçüm makinesi: (TODO)

Ağ planı, sabit IP'ler, erişim matrisi ve topoloji: [`config/network/ip-plani.md`](config/network/ip-plani.md)

## Gereksinimler
- Linux (test edilen: Ubuntu 22.04) veya Linux sanal makinesi. Windows/macOS'ta Docker Desktop yerine Linux VM kullanın.
- Docker Engine ve Docker Compose v2 (`docker compose version`)
- `git`, `openssl` (MQTT sertifikaları için, `scripts/setup.sh`)
- Ölçüm ve hesap betikleri için ana makinede: `python3`; netem için çekirdekte `sch_netem` modülü (`modinfo sch_netem`)
- Kanıt betikleri için ana makinede: `sudo`, `tcpdump`, `tshark` (Wireshark), `iproute2`, `dig`
- Teslim zip'i için: `unzip`
- İlk kurulumda imajların indirilmesi **internet gerektirir**.

## Kurulum

```bash
git clone <repo adresi>
cd Akilli-Kampus-Agi
```
Elle ayar gerekmez; parolalar ve sertifikalar ilk `./scripts/up.sh` çalıştırmasında üretilir.

## Çalıştırma

```bash
./scripts/up.sh
```

Bu tek komut:
1. `.env`, MQTT parola dosyası ve sertifikalar yoksa `scripts/setup.sh` ile **yerelde** üretir
   (gizli bilgiler repoya girmez, `.gitignore`'dadır; örnek değişkenler `.env.example`'da),
2. imajları derleyip tüm servisleri başlatır (`docker compose up -d --build`),
3. Caddy'nin yerel CA'sının yalnız **sertifikasını** (`root.crt`) istemcilere verir. CA özel anahtarı proxy'nin volume'unda kalır.

Hızlı kontrol:
```bash
docker compose ps
docker compose exec client1 curl --http1.1 --cacert /certs/root.crt https://portal.g03.test/
```

İsteğe bağlı tarayıcı gösterimi: proxy yalnız `127.0.0.1:8443` üzerinde yayınlanır.
`/etc/hosts` dosyasına `127.0.0.1 portal.g03.test` ekleyip `https://portal.g03.test:8443/` açılabilir
(tarayıcıya `config/caddy/certs/root.crt` güvenilir CA olarak tanıtılmalıdır).

## Durdurma ve temizleme

```bash
./scripts/down.sh            # durdur (CA ve parolalar korunur)
./scripts/clean.sh           # konteyner, ağ, volume ve yerel imajları sil
./scripts/clean.sh --hepsi   # + üretilen parola ve sertifikaları da sil (tam temiz durum)
```
`results/` ve `evidence/` klasörlerine temizleme betikleri dokunmaz.

## Deney modu

netem kuralı konteyner yeniden oluşturulunca silinir. Bu yüzden ölçümlerde sensörler boşta bekletilir
(`compose.deney.yaml`), sensör programı aynı konteynerin içinde `exec` ile başlatılır:

```bash
export COMPOSE_FILE=compose.yaml:compose.deney.yaml     # deney boyunca aynı terminalde kalsın
./scripts/up.sh
# Koşu bilgileri collector'a ayrıca verilir (yalnız collector yeniden oluşturulur)
RUN_ID=deneme1 REPEAT=1 PROFILE=P1 COLLECTOR_OUT=/data/mqtt/deneme1.csv docker compose up -d --no-deps collector
bash scripts/netem_profil.sh P1 sensor1 sensor2
docker compose exec -T -e RUN_ID=deneme1 -e MQTT_QOS=1 -e MAX_MESSAGES=60 sensor1 python sensor.py
bash scripts/netem_profil.sh P0 sensor1 sensor2         # kuralı kaldırır
unset COMPOSE_FILE && ./scripts/up.sh                   # normal moda dönüş
```
Değişkenlerin açıklaması `.env.example` dosyasındadır. Örnekteki değerler yalnız gösterim içindir.

## Kanıt betikleri (Kişi 1 — Görev 1, 2, 3)

Sistem `./scripts/up.sh` ile açıkken çalıştırılır; çıktılar `evidence/` altına kaydedilir.

| Betik | Görev | Çıktı |
|---|---|---|
| `scripts/kanit/gorev1_ortam.sh` | Sürümler, compose kontrolü, çalışan servisler | `evidence/gorev1/` |
| `scripts/kanit/gorev2_ag.sh` | Ağ inceleme, `ip addr` / `ip route`, açık portlar | `evidence/gorev2/` |
| `scripts/kanit/gorev2_yalitim.sh` | client→app ve sensor→app yasak testleri | `evidence/gorev2/yalitim_testleri.txt` |
| `scripts/kanit/gorev3_dns.sh` | `portal.g03.test` DNS çözümlemesi ve karşılaştırma | `evidence/gorev3/dns_testi.txt` |
| `scripts/kanit/gorev3_pcap.sh` | DNS, ARP, TCP ve TLS el sıkışma PCAP'leri | `evidence/gorev3/*.pcap`, `pcap_ozet.txt` |

Servis adı veya ağ değiştirildiğinde ilgili betik yeniden çalıştırılarak test canlı tekrarlanabilir.

## Ekip betikleri

| Betik | Kişi | Ne yapar | Çalıştırma |
|---|---|---|---|
| `scripts/kanit/gorev4_https.sh` | 2 | HTTPS, yük dağıtımı ve sağlık kontrolü kanıtı | `./scripts/kanit/gorev4_https.sh` |
| `scripts/kesinti.py` | 2 | Kesinti deneyi (app1 durdur/başlat, 90 sn) | `python3 scripts/kesinti.py --tekrar 1` |
| `scripts/mqtt_auth_checks.sh` | 3 | Yanlış parola ve ACL testleri | `bash scripts/mqtt_auth_checks.sh` (`mosquitto_pub` ve broker'a erişim gerekir) |
| `scripts/netem_profil.sh` | 4 | P0/P1/P2 ağ profilini uygular | `bash scripts/netem_profil.sh P1 client1` |
| `scripts/http_olcum.py` | 4 | HTTP ölçümü, ham CSV üretir | `docker compose exec -T client1 python3 /opt/scripts/http_olcum.py --url https://portal.g03.test/ --cacert /certs/root.crt --profile P0 --repeat 1 --out /results/raw/http_olcum.csv` |
| `scripts/http_hesapla.py` | 4 | HTTP özet metrikleri | `python3 scripts/http_hesapla.py` |
| `scripts/mqtt_hesapla.py` | 4 | MQTT özet metrikleri | `python3 scripts/mqtt_hesapla.py --help` |
| `scripts/zip_hazirla.sh` | 1 | Teslim zip'ini üst klasörde üretir, eksikleri listeler | `./scripts/zip_hazirla.sh` |
