# Kişi 1 taslağı — Bölüm 2, 3, 4 ve Bölüm 9 için bir örnek

> Görev 1–3 kanıtları 11 Aralık 2026'da alındı; sürüm ve yalıtım kanıtları 1 Ocak 2027'de yenilendi.
> Kanıtlar: `evidence/gorev1/`, `evidence/gorev2/`, `evidence/gorev3/`, `evidence/gorev7/`.
> Kalan boşluk: HTTP/MQTT ölçüm makinesinin sürümleri (3.3).
> Kişi 4 bu metni ana rapora (`rapor_taslak.md`) yerleştirir.

---

## 2. Topoloji, IP planı ve erişim matrisi

### 2.1 Topoloji

Sistem, tek bir Linux ana makinesinde Docker Compose ile çalışan dokuz servisten ve üç ağdan oluşur
(`compose.yaml`). İstemciler `users`, sensörler `devices`, uygulamalar ve collector `backend` ağındadır.
Yalnız proxy ve broker iki ağa bağlıdır.

![Şekil 2.1 — Topoloji](../config/network/topoloji.png)

*Şekil 2.1. Ağlar, sabit adresler, izinli yollar ve yasak erişimler (`config/network/topoloji.png`).*

| Ağ | Alt ağ | Ağ geçidi | `internal` | Üyeler |
|---|---|---|---|---|
| users | 10.77.10.0/24 | 10.77.10.1 | hayır | client1, client2, proxy |
| devices | 10.77.20.0/24 | 10.77.20.1 | hayır | sensor1, sensor2, broker |
| backend | 10.77.30.0/24 | 10.77.30.1 | **evet** | proxy, app1, app2, broker, collector |

Tablo çalışan sistemden alınan ağ özetiyle aynıdır (`evidence/gorev2/ag_ozeti.txt`). Alt ağlar ana makinenin
diğer rotalarıyla çakışmaz (`evidence/gorev2/ana_makine_rotalari.txt`).

### 2.2 Sabit IP planı

| Servis | users | devices | backend | Ana makineye açık port |
|---|---|---|---|---|
| proxy | 10.77.10.10 (`portal.g03.test`) | – | 10.77.30.10 | `127.0.0.1:8443 → 443` |
| app1 | – | – | 10.77.30.21 | yok |
| app2 | – | – | 10.77.30.22 | yok |
| broker | – | 10.77.20.10 | 10.77.30.11 | yok |
| collector | – | – | 10.77.30.31 | yok |
| sensor1 | – | 10.77.20.21 | – | yok |
| sensor2 | – | 10.77.20.22 | – | yok |
| client1 | 10.77.10.21 | – | – | yok |
| client2 | 10.77.10.22 | – | – | yok |

Adresler `compose.yaml` içinde sabitlenmiştir; böylece testler ve paket kayıtları her kurulumda aynı adreslerle
tekrarlanabilir. Docker'ın ana makineye açtığı tek port `127.0.0.1:8443`'tür (`evidence/gorev2/acik_portlar.txt`).

### 2.3 Erişim matrisi ve test sonuçları

| Kaynak → Hedef | Kural | Neden |
|---|---|---|
| client → proxy, TCP 443 | İzinli | Ortak ağ: users |
| proxy → app1/app2, TCP 8080 | İzinli | Ortak ağ: backend |
| sensor → broker, TCP 8883 | İzinli (TLS, parola, ACL) | Ortak ağ: devices |
| collector → broker, TCP 8883 | İzinli (TLS, parola, ACL) | Ortak ağ: backend |
| client → app1/app2 | **Yasak** | Ortak ağ yok |
| sensor → app1/app2 | **Yasak** | Ortak ağ yok |
| client → broker | **Yasak** | Ortak ağ yok |

Matrisin kaynağı `config/network/ip-plani.md` dosyasıdır. Testler konteynerlerin içinden yapıldı; 12 testin
12'si beklenen sonucu verdi (`evidence/gorev2/yalitim_testleri.txt`). Kanıt 1 Ocak 2027'de, `NET_ADMIN` yetkileri
(2.5) ve kapatılmış IP yönlendirme (2.4) etkinken alındı:

| Test | Beklenen | Sonuç |
|---|---|---|
| proxy → app1 ve app2 `/health` (2 test) | Başarılı | ✔ `{"status": "ok", "instance": "app1"}` ve `{"status": "ok", "instance": "app2"}` |
| client1 → proxy HTTPS | Başarılı | ✔ HTTP 200, sertifika doğrulandı |
| sensor1 → broker:8883 | Başarılı | ✔ TCP bağlantısı kuruldu |
| client1 → app1, client1 → app2, client2 → app1 (IP ile, 3 test) | Engelli | ✔ `curl: (28)`, 3 sn'de zaman aşımı |
| client1 → `app1` (ad ile) | Engelli | ✔ `curl: (6) Could not resolve host` |
| sensor1 → app1, sensor2 → app2 (2 test) | Engelli | ✔ `TimeoutError` |
| client1 → broker:8883 (devices ve backend IP'si, 2 test) | Engelli | ✔ `TimeoutError` |

Yasak erişimler, hedefler **çalışırken** denendi: aynı koşuda proxy her iki uygulamadan yanıt aldı ve
testlerden sonra app1, app2 ve broker hâlâ ayaktaydı (`evidence/gorev2/yalitim_testleri.txt`). Başarısızlığın
nedeni bu yüzden kapalı bir hedef değil, ağ yalıtımıdır. collector → broker yolu bu 12 testin içinde değildir;
Bölüm 5'te (Kişi 3) ele alınır.

### 2.4 Yasak erişim neden çalışmıyor?

Yönlendirme tabloları (`evidence/gorev2/ip_addr_route.txt`) nedeni gösterir:

```
client1:  default via 10.77.10.1 dev eth0
          10.77.10.0/24 dev eth0 ... src 10.77.10.21
app1:     10.77.30.0/24 dev eth0 ... src 10.77.30.21      (varsayılan rota yok)
```

client1'in 10.77.30.0/24 için özel bir rotası yoktur; paket varsayılan rotayla ana makineye (10.77.10.1) gider.
Docker, farklı köprü ağları arasındaki trafiği ana makinede engeller (`config/network/ip-plani.md`, bölüm 4).
Bağlantının reddedilmeyip zaman aşımına uğraması, paketin sessizce düşürülmesiyle uyumludur. `backend` ağı
`internal: true` olduğundan app1, app2 ve collector'ın varsayılan rotası da yoktur.

**Proxy ve broker IP yönlendiricisi değildir.** İkisinin de iki arayüzü vardır, ama paket iletimi `compose.yaml`
içinde kapatılmıştır; çalışan konteynerlerde `ip_forward` değeri 0'dır (`evidence/gorev2/ip_forward.txt`). Hiçbir
istemci veya sensörün rotası da onları ağ geçidi olarak göstermez (`evidence/gorev2/ip_addr_route.txt`). İki ağı
uygulama katmanında bağlarlar: proxy, istemcinin TLS bağlantısını sonlandırıp uygulamaya ayrı bir HTTP bağlantısı açar; broker ise
yalnız MQTT mesajlarını dağıtır (`config/network/ip-plani.md`, bölüm 4).

**Ağ yalıtımı ile MQTT ACL'i farklı katmanlardadır.** Ağ yalıtımı, bir konteynerin broker'a ulaşıp
ulaşamayacağını belirler. ACL ise bağlanıp kimliğini doğrulamış bir kullanıcının hangi konuya yazabileceğini veya
hangisini okuyabileceğini belirler (`config/mosquitto/acl`). Biri diğerinin yerine geçmez; ACL testleri Bölüm 5'tedir.

### 2.5 Ağ yönetim yetkisi (`NET_ADMIN`)

`NET_ADMIN` yalnız client1, sensor1 ve sensor2'dedir; diğer altı serviste ek yetki yoktur
(`evidence/gorev7/net_admin_yetkileri.txt`). Gecikme ve paket kaybı `tc netem` ile deney trafiğini üreten
konteynerin çıkış arayüzüne eklenir ve bu işlem `NET_ADMIN` gerektirir. HTTP trafiğini client1, MQTT trafiğini
sensörler ürettiği için yetki en az yetki ilkesine göre yalnız onlara verildi. Yetki konteynerin kendi ağ ad
alanıyla sınırlıdır (`config/network/ip-plani.md`, bölüm 6).

---

## 3. Kurulum ve sürümler

### 3.1 Kurulum, durdurma ve temizleme

| İşlem | Komut | Etkisi |
|---|---|---|
| Başlatma | `./scripts/up.sh` | Eksik parola ve sertifikaları üretir, imajları derler, 9 servisi başlatır |
| Durdurma | `./scripts/down.sh` | Konteyner ve ağları kaldırır; Caddy CA'sı ve parolalar kalır |
| Temizleme | `./scripts/clean.sh` | Ek olarak volume'ları ve yerel imajları siler |
| Tam temizleme | `./scripts/clean.sh --hepsi` | Ek olarak üretilen parola ve sertifikaları siler |

Temizleme betikleri `results/` ve `evidence/` klasörlerine dokunmaz (`README.md`). İlk kurulumda imajların
indirilmesi **internet gerektirir** (`README.md`). Compose yapılandırması geçerlidir
(`evidence/gorev1/compose_config_kontrol.txt`) ve dokuz servis de çalışır durumdadır
(`evidence/gorev1/calisan_servisler.txt`).

**Temiz kurulum testi.** Tek `up.sh` komutu parolaları ve sertifikaları yeniden üretti, ağları ve volume'ları
oluşturdu, dokuz servisi başlattı (`evidence/gorev1/temiz_kurulum.txt`). Kayıttaki derleme katmanları `CACHED`
görünür; yani test, imajların internetten ilk kez indirilmesini kapsamaz.

**Gizli bilgiler.** Parolalar, sertifikalar ve özel anahtarlar kurulumda yerelde üretilir (`scripts/setup.sh`).
`.env`, `passwd`, `*.key`, `*.pem` ve `certs/` repoya girmez (`.gitignore`); repoda yalnız örnek değerler vardır
(`.env.example`). İstemcilere Caddy CA'sının yalnız sertifikası verilir, özel anahtarı verilmez (`scripts/up.sh`).

**Deney modu.** netem kuralı çalışan konteynerin ağ ad alanında durur. Ortam değişkeni değişip `up -d` denirse
konteyner yeniden oluşturulur ve kural silinir. Bu yüzden `compose.deney.yaml` sensör konteynerlerini boşta
bekletir (`sleep infinity`); sensör programı koşu ayarlarıyla aynı konteynerin içinde `docker compose exec -e ...`
ile başlatılır. Mod şöyle açılır: `COMPOSE_FILE=compose.yaml:compose.deney.yaml ./scripts/up.sh`
(`compose.deney.yaml`).

### 3.2 İmajlar

`compose.yaml` ve Dockerfile'lardaki imajlar hem etiket hem digest ile sabittir; `latest` kullanılmaz
(`evidence/gorev1/imaj_surumleri.txt`):

| İmaj | Kullanan | Digest (ilk 12 hane) |
|---|---|---|
| `caddy:2.8.4` | proxy | `226d1f059b75` |
| `eclipse-mosquitto:2.0.20` | broker | `21421af7b32b` |
| `python:3.12.7-slim` | app1, app2, sensor1, sensor2, collector | `60d9996b6a8a` |
| `python:3.12.7-alpine` | client1, client2 | `5049c050bdc6` |

**Sınırlılık.** İmajlara `apt` ve `apk` ile kurulan ağ araçlarının sürümleri sabit değildir
(`src/sensor/Dockerfile`, `src/client/Dockerfile`). Kurulum betiklerindeki yardımcı Mosquitto konteynerleri de
yalnız etiketle çağrılır (`scripts/setup.sh`, `scripts/up.sh`).

### 3.3 Makineler ve sürümler

| Bileşen | Kişi 1'in makinesi (Görev 1–3) | Kesinti deneyinin makinesi (Bölüm 8) | HTTP/MQTT ölçüm makinesi |
|---|---|---|---|
| İşletim sistemi | Ubuntu 22.04.5 LTS | Ubuntu 20.04 | (TODO: ölçüm makinesi) |
| Çekirdek | 6.8.0-163-generic | kayıtta yok | (TODO: ölçüm makinesi) |
| Docker Engine | 29.10.2 | 28.1.1 | (TODO: ölçüm makinesi) |
| Docker Compose | v5.8.1 | v2.35.1 | (TODO: ölçüm makinesi) |
| tcpdump | 4.99.1 | kayıtta yok | (TODO: ölçüm makinesi) |
| TShark | 3.6.2 | kayıtta yok | (TODO: ölçüm makinesi) |
| dig | 9.18.39 | kayıtta yok | (TODO: ölçüm makinesi) |
| tc (iproute2) | 5.15.0 | kayıtta yok | (TODO: ölçüm makinesi) |

Kaynaklar: ilk sütun `evidence/gorev1/surumler.txt`; ikinci sütun `results/raw/kesinti/NOTLAR.md` ve
`rapor/kisi2_bolum8_https_taslak.md` (8.3). Ağ özeti, yönlendirme tabloları ve paket kayıtları alındığında çekirdek 6.8.0-149-generic idi
(`evidence/gorev1/surumler.txt`, 11 Aralık 2026 sürümü, commit `3fcbba4`); tablo 1 Ocak 2027 değerini gösterir.

---

## 4. DNS/TCP/TLS paket açıklamaları

İki kayıt da client1'in ağ ad alanında alındı: client1 `10.77.10.21`, proxy `10.77.10.10`
(`evidence/gorev3/pcap_aciklama.md`). Paket numaraları `evidence/gorev3/pcap_ozet.txt` dosyasındaki numaralardır.

### 4.1 Docker'ın gömülü DNS'i

client1'in DNS sunucusu `127.0.0.11`'dir; `portal.g03.test` sorgusuna `10.77.10.10` yanıtı döner
(`evidence/gorev3/dns_testi.txt`). Bu bir servis keşfi mekanizmasıdır:

- **DHCP değildir.** Adresleri DNS dağıtmaz; `compose.yaml` içindeki `ipv4_address` değerleriyle konteyner
  oluşturulurken atanır (`config/network/ip-plani.md`, bölüm 5).
- **Bağımsız, yetkili bir DNS sunucusu değildir.** Bir alan adının sahibi değildir; konteynerin bağlı olduğu
  ağlardaki adları çözer (`config/network/ip-plani.md`, bölüm 5). Bu yüzden client1 `app1` için `SERVFAIL` alır,
  sensor1 de `portal.g03.test` adını çözemez (`evidence/gorev3/dns_testi.txt`).

| Karşılaştırma | Adres |
|---|---|
| DNS yanıtı (`dig +short portal.g03.test`) | 10.77.10.10 |
| Proxy'nin users ağındaki gerçek adresi (`docker inspect`) | 10.77.10.10 |

İki adres aynıdır (`evidence/gorev3/dns_testi.txt`).

### 4.2 PCAP 1 — DNS (`evidence/gorev3/pcap1_dns_any.pcap`)

| No | Kaynak → Hedef | Açıklama |
|---|---|---|
| 1 | 127.0.0.1 → 127.0.0.11 | Sorgu: `portal.g03.test`, A kaydı (ID 0x410a) |
| 2 | 127.0.0.11 → 127.0.0.1 | Yanıt: `10.77.10.10` (aynı ID) |
| 3 | 127.0.0.1 → 127.0.0.11 | Sorgu: `proxy`, A kaydı (ID 0x58bb) |
| 4 | 127.0.0.11 → 127.0.0.1 | Yanıt: `10.77.10.10` (aynı ID) |

DNS trafiği `eth0`'da değil loopback'tedir; bu yüzden kayıt `any` arayüzünde alındı. Kayıtta 53 yerine 36365
portunun görünmesinin nedeni, konteynerdeki NAT kuralının sorguyu Docker'ın dinlediği iç porta yönlendirmesidir
(`evidence/gorev3/client1_dns_nat_kurallari.txt`).

### 4.3 PCAP 2 — ARP, TCP ve TLS (`evidence/gorev3/pcap2_arp_tcp_tls_eth0.pcap`)

ARP önbelleği boşaltıldıktan sonra client1'den `https://portal.g03.test/` adresine bir istek gönderildi
(`evidence/gorev3/pcap_aciklama.md`). Kayıt 17 pakettir:

| No | Yön | Paket | Açıklama |
|---|---|---|---|
| 1 | client1 → yayın | ARP isteği | "Who has 10.77.10.10? Tell 10.77.10.21" |
| 2 | proxy → client1 | ARP yanıtı | "10.77.10.10 is at ee:81:ef:76:32:1c" |
| 3 | client1 → proxy | TCP SYN | 40280 → 443, Seq=0 |
| 4 | proxy → client1 | TCP SYN, ACK | Seq=0, Ack=1 |
| 5 | client1 → proxy | TCP ACK | Ack=1; üçlü el sıkışma tamamlandı |
| 6 | client1 → proxy | Client Hello | SNI `portal.g03.test`, ALPN `http/1.1`; TLS 1.3 ve 1.2 önerilir |
| 7 | proxy → client1 | TCP ACK | Client Hello onaylandı |
| 8 | proxy → client1 | Server Hello + şifreli kayıtlar | TLS 1.3 ve `TLS_AES_128_GCM_SHA256` seçildi |
| 9 | client1 → proxy | TCP ACK | 8. paket onaylandı |
| 10 | client1 → proxy | Change Cipher Spec + şifreli kayıt | İstemcinin Finished mesajı; TLS el sıkışması tamamlandı |
| 11 | client1 → proxy | Application Data | Şifreli HTTP isteği |
| 12 | proxy → client1 | TCP ACK | İstek onaylandı |
| 13 | proxy → client1 | Application Data | Şifreli HTTP yanıtı |
| 14–15 | iki yön | Application Data | Bağlantı sonundaki kısa şifreli kayıtlar |
| 16 | proxy → client1 | FIN, ACK | Proxy bağlantıyı kapatır |
| 17 | client1 → proxy | RST, ACK | client1 bağlantıyı sonlandırır |

**ARP.** İki uç aynı alt ağda olduğundan client1, ağ geçidinin değil doğrudan proxy'nin MAC adresini sorar (1–2).

**TLS.** 6. paketin özette "TLSv1" görünmesi, kayıt katmanındaki geriye uyumluluk alanından kaynaklanır; seçilen
sürüm 8. pakette TLS 1.3'tür (`evidence/gorev3/pcap_aciklama.md`). TLS 1.3'te sunucu sertifikası Server Hello'dan
sonra şifreli gönderildiği için kayıtta açık okunmaz. 10, 11 ve 13. paketlerin içeriği de şifrelidir; bunların
açıklaması protokol sırasına ve gönderilen isteğe dayanır. Sertifika doğrulaması açıkken aynı yolda HTTP 200 alındı
(`evidence/gorev2/yalitim_testleri.txt`).

**Sınırlılık.** TLS yalnız istemci–proxy arasını korur; proxy ile uygulamalar arası düz HTTP'dir
(`evidence/gorev3/pcap_aciklama.md`).

---

## Bölüm 9 için Kişi 1 notu

**Hatalı deneme ve düzeltme — Linux'ta dosya sahipliği.** *Belirti:* Temiz klondan ilk `up.sh` çalıştırmasında
`setup.sh`, `certs` klasörünü oluştururken "Permission denied" hatasıyla durdu; `config/mosquitto` klasörünün sahibi
UID 1883 olmuştu. *Neden:* Parola dosyasını üreten Mosquitto konteyneri root olarak başlıyor, imajın giriş betiği de
bağlanan klasörü Mosquitto kullanıcısına devrediyordu. Betik Windows'ta geliştirildiği için sorun daha önce
görülmemişti. *Düzeltme:* Klasörün sahipliği geri alındı, `docker run` komutlarına `--user "$(id -u):$(id -g)"`
eklendi, broker ve collector da ana makine kullanıcısıyla çalıştırıldı. *Sonuç:* İkinci denemede tek komut dokuz
servisi başlattı ve collector mesajları aldı. Kalan sınırlılık: Mosquitto 2.0.20, `passwd` dosyasının sahibi root
olmadığında uyarı verir; bu sürümde çalışmayı engellemez (`evidence/gorev1/hatali_deneme_ve_duzeltme.md`).
