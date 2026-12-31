# Görev 3 — PCAP açıklamaları (Kişi 1)

Yakalama betiği: `scripts/kanit/gorev3_pcap.sh` · Paket listesi: `pcap_ozet.txt` · Tarih: 2026-12-11

Her iki kayıt da **client1'in ağ ad alanında** alındı (host'tan `nsenter` ile; konteynere ek yetki verilmedi).
client1 = `10.77.10.21` (MAC `e6:6b:6c:8e:4a:a7`), proxy = `10.77.10.10` (MAC `ee:81:ef:76:32:1c`), ikisi de **users** ağında.

---

## PCAP 1 — `pcap1_dns_any.pcap` (arayüz: `any`, loopback dahil)

İstemcide `dig portal.g03.test` ve `dig proxy` çalıştırıldı.

| No | Kaynak → Hedef | Açıklama |
|---|---|---|
| 1 | 127.0.0.1 → 127.0.0.11 | **DNS sorgusu**: `portal.g03.test` için A kaydı (ID 0x410a) |
| 2 | 127.0.0.11 → 127.0.0.1 | **DNS yanıtı**: `portal.g03.test A 10.77.10.10` |
| 3 | 127.0.0.1 → 127.0.0.11 | DNS sorgusu: servis adı `proxy` (ID 0x58bb) |
| 4 | 127.0.0.11 → 127.0.0.1 | DNS yanıtı: `proxy A 10.77.10.10` |

**Yorum**

- Yanıttaki adres (10.77.10.10), `docker inspect` ile okunan proxy'nin users ağındaki gerçek adresiyle aynıdır
  (`dns_testi.txt`: "SONUÇ: ✔ AYNI"). Takma ad ve servis adı aynı konteyneri gösterir.
- Paketler `eth0`'da değil **loopback**'te görünür: konteynerin DNS sunucusu `127.0.0.11`'dir (`/etc/resolv.conf`).
  Bu yüzden yakalama `any` arayüzünde yapıldı.
- Sorgular 53. porta gönderilir ama konteynerin içindeki NAT kuralı onları dockerd'nin dinlediği iç porta
  (`127.0.0.11:36365/udp`) yönlendirir (`client1_dns_nat_kurallari.txt`). Kayıtta bu yüzden port 53 değil 36365 görünür;
  çözümlemede bu port "DNS" olarak tanıtıldı (Wireshark: *Analyze → Decode As → UDP 36365 → DNS*).
- Bu, Docker'ın **gömülü servis keşfi** mekanizmasıdır: ayrı bir DHCP veya bağımsız yetkili DNS sunucusu yoktur
  (açıklama: `config/network/ip-plani.md`, bölüm 5).

---

## PCAP 2 — `pcap2_arp_tcp_tls_eth0.pcap` (arayüz: `eth0`)

Yakalamadan önce client1'in ARP önbelleği boşaltıldı (`ip neigh flush all`), ardından
`curl --http1.1 --cacert /certs/root.crt https://portal.g03.test/` çalıştırıldı (sonuç: HTTP 200).

### ARP (aynı ağda MAC adresi çözümleme)

| No | Açıklama |
|---|---|
| 1 | client1 yayın (broadcast) yapar: **"Who has 10.77.10.10? Tell 10.77.10.21"** |
| 2 | proxy tek noktaya yanıt verir: **"10.77.10.10 is at ee:81:ef:76:32:1c"** |

İki konteyner aynı L2 ağında (users köprüsü) olduğu için IP paketi göndermeden önce hedefin MAC adresi
ARP ile öğrenilir. Ağ geçidine (10.77.10.1) gidilmez; hedef doğrudan aynı alt ağdadır.

### TCP üçlü el sıkışması (istemci portu 40280 → 443)

| No | Bayraklar | Açıklama |
|---|---|---|
| 3 | **SYN** | client1 bağlantı ister, Seq=0 (göreli), MSS=1460, pencere ölçekleme ve SACK önerir |
| 4 | **SYN, ACK** | proxy kabul eder, kendi Seq=0, Ack=1 |
| 5 | **ACK** | client1 onaylar, Ack=1 → bağlantı kuruldu |

### TLS el sıkışması (TLS 1.3)

| No | İçerik | Açıklama |
|---|---|---|
| 6 | **Client Hello** | SNI = `portal.g03.test`, ALPN = `http/1.1`, desteklenen sürümler TLS 1.3 ve 1.2. Wireshark özet sütununda "TLSv1" yazması, kayıt katmanındaki geriye uyumluluk sürüm alanından (0x0301) kaynaklanır |
| 7 | TCP ACK | proxy Client Hello'yu onaylar |
| 8 | **Server Hello** + Change Cipher Spec + şifreli kayıtlar | Seçilen sürüm **TLS 1.3** (supported_versions = 0x0304), şifre takımı **TLS_AES_128_GCM_SHA256**. TLS 1.3'te sunucunun sertifikası, Certificate Verify ve Finished mesajları **şifreli** gönderilir; bu yüzden "Application Data" olarak görünürler |
| 9 | TCP ACK | client1, 8. paketi onaylar (Ack=1435) |
| 10 | Change Cipher Spec + Application Data | İstemcinin şifreli **Finished** mesajı → el sıkışma tamamlandı |
| 11 | Application Data | Şifreli HTTP/1.1 isteği (`GET /`) |
| 12 | TCP ACK | proxy, 10. ve 11. paketleri onaylar (Ack=683) |
| 13 | Application Data | Şifreli HTTP yanıtı (200, app1/app2 kimliği) |
| 14–15 | Application Data | Şifreli kapanış / oturum mesajları |
| 16–17 | FIN, ACK / RST, ACK | Bağlantının kapatılması |

**Yorum**

- İstemci sunucu sertifikasını **yalnız Caddy'nin yerel CA sertifikasıyla** (`--cacert /certs/root.crt`) doğruladı;
  `-k` kullanılmadı (`yalitim_testleri.txt`: `sertifika_doğrulama=0`, yani doğrulama başarılı).
- Kayıtta HTTP içeriği görünmez: dış bağlantı (client → proxy) **TLS ile korunur**.
- Proxy → app1/app2 bağlantısı backend ağında **düz HTTP**'dir, yani iç trafik şifreli değildir (Kişi 2, Görev 4).
