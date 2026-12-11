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
- `openssl` (MQTT sertifikaları için, `scripts/setup.sh`)
- Kanıt betikleri için ana makinede: `sudo`, `tcpdump`, `tshark` (Wireshark), `iproute2`
- İlk kurulumda imajların indirilmesi **internet gerektirir**.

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
