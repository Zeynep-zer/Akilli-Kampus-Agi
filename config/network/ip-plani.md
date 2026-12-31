# Ağ planı, IP planı ve erişim matrisi (Kişi 1)

![Topoloji](topoloji.png)

Kaynak çizim: `topoloji.dot` (Graphviz). Yeniden üretmek için: `dot -Tpng -Gdpi=150 topoloji.dot -o topoloji.png`

## 1. Ağlar

| Ağ | Alt ağ | Ağ geçidi | internal | Üyeler |
|---|---|---|---|---|
| users | 10.77.10.0/24 | 10.77.10.1 | hayır | client1, client2, proxy |
| devices | 10.77.20.0/24 | 10.77.20.1 | hayır | sensor1, sensor2, broker |
| backend | 10.77.30.0/24 | 10.77.30.1 | **evet** | proxy, app1, app2, broker, collector |

- Ödevde önerilen adresler kullanıldı. Ana makinenin rotaları `ip route` ile kontrol edildi
  (`evidence/gorev2/ana_makine_rotalari.txt`); VPN, kampüs veya başka bir Docker ağıyla çakışma
  olmadığı için değiştirilmedi.
- Ağ geçidi adresi (.1), Docker'ın ana makinede oluşturduğu köprü (bridge) arayüzünün adresidir.
- Her servis bağlandığı ağları `compose.yaml` içinde açıkça yazar. Hiçbir servis ek bir ortak/varsayılan
  ağa bağlı değildir; Compose'un `default` ağı oluşmaz.
- `backend` ağı `internal: true`: bu ağdaki konteynerlerin varsayılan rotası yoktur; ana makinenin
  ağına ve internete çıkamazlar, diğer ağlardan da bu ağa yönlendirme yapılmaz.

## 2. Sabit IP planı

| Servis | users | devices | backend | Ana makineye açık port |
|---|---|---|---|---|
| proxy | 10.77.10.10 (`portal.g03.test`) | – | 10.77.30.10 | yalnız `127.0.0.1:8443 → 443` |
| app1 | – | – | 10.77.30.21 | yok |
| app2 | – | – | 10.77.30.22 | yok |
| broker | – | 10.77.20.10 | 10.77.30.11 | yok |
| collector | – | – | 10.77.30.31 | yok |
| sensor1 | – | 10.77.20.21 | – | yok |
| sensor2 | – | 10.77.20.22 | – | yok |
| client1 | 10.77.10.21 | – | – | yok |
| client2 | 10.77.10.22 | – | – | yok |

Sabit IP kullanılmasının nedeni: testlerin, raporun ve PCAP açıklamalarının her temiz kurulumda
aynı adreslerle tekrarlanabilmesi.

## 3. Erişim matrisi

| Kaynak → Hedef | Kural | Neden | Kanıt |
|---|---|---|---|
| client → proxy TCP 443 | İzinli | Aynı ağ (users) | `evidence/gorev2/yalitim_testleri.txt` (HTTPS 200, CA doğrulamalı) |
| client → app IP:8080 | **Engelli** | Client backend ağında değil | `evidence/gorev2/yalitim_testleri.txt` |
| client → app adı | **Engelli** | `app1` adı users ağında çözülmez | `evidence/gorev2/yalitim_testleri.txt`, `evidence/gorev3/dns_testi.txt` |
| client → broker:8883 | **Engelli** | Client devices/backend ağında değil | `evidence/gorev2/yalitim_testleri.txt` |
| proxy → app:8080 | İzinli | İkisi de backend ağında | `evidence/gorev2/yalitim_testleri.txt` (pozitif kontrol) |
| sensor → broker TCP 8883 | İzinli (+ parola, TLS, ACL) | Aynı ağ (devices) | `evidence/gorev2/yalitim_testleri.txt`, Görev 5 (Kişi 3) |
| sensor → app IP:8080 | **Engelli** | Sensör backend ağında değil | `evidence/gorev2/yalitim_testleri.txt` |
| collector → broker TCP 8883 | İzinli (yalnız okuma, ACL) | Aynı ağ (backend) | Görev 5 (Kişi 3) |

Ağ yalıtımı (bu tablo, IP/ağ katmanı) ile MQTT konu tabanlı ACL (uygulama katmanı) farklı katmanlardır
ve ayrı test edilir. ACL testleri Kişi 3'ün `scripts/mqtt_auth_checks.sh` betiğindedir.
Ana makine yöneticisinin erişimi bu istemci politikalarının kapsamı dışındadır.

## 4. Yasak erişim neden çalışmıyor?

1. client1'in tek arayüzü users ağındadır (`eth0`, 10.77.10.21). Yönlendirme tablosunda 10.77.30.0/24 için
   doğrudan bir rota yoktur; paket varsayılan rota ile ağ geçidine (10.77.10.1, ana makine) gider.
2. Docker, ana makinede farklı Compose ağlarının köprüleri arasındaki trafiği güvenlik duvarı kurallarıyla
   engeller; ayrıca `backend` ağı `internal` olduğu için dışarıdan bu ağa yönlendirme yapılmaz.
   Paket düşürülür ve bağlantı zaman aşımına uğrar.
3. Hem proxy hem broker iki ağa bağlıdır ama **IP yönlendiricisi değildir**. `compose.yaml` içinde ikisi için
   de `net.ipv4.ip_forward: "0"` ayarlıdır; çekirdekleri paketleri bir ağdan diğerine iletmez
   (`evidence/gorev2/ip_forward.txt`). Hiçbir istemci veya sensörün rotası da onları ağ geçidi olarak
   göstermez (`evidence/gorev2/ip_addr_route.txt`). Proxy yalnız HTTPS isteğini sonlandırıp yeni bir HTTP isteği açar,
   broker yalnız MQTT mesajlarını dağıtır. Bu yüzden client'tan app'e "proxy üzerinden" doğrudan
   IP erişimi de yoktur.
4. Kanıt (`evidence/gorev2/ip_addr_route.txt`): app1, app2 ve collector'ın yönlendirme tablosunda **yalnız**
   `10.77.30.0/24` vardır, varsayılan rota yoktur (`internal: true`). proxy ve broker'ın varsayılan rotası
   internal olmayan ağlarına (users / devices) gider; backend'e yalnız doğrudan bağlı arayüzleriyle erişirler.
5. Testler hedefler **çalışırken** yapılmıştır: aynı anda proxy'den app1/app2'ye yapılan pozitif kontrol
   200 döner. Yani erişim, hedef kapalı olduğu için değil, ağ yalıtımı yüzünden başarısızdır.

## 5. Docker yerleşik DNS'i (Görev 3)

- `portal.g03.test`, `compose.yaml` içinde proxy'nin **yalnız users ağındaki** takma adıdır.
- Konteynerlerin `/etc/resolv.conf` dosyasında `nameserver 127.0.0.11` yazar. Bu adres, Docker'ın her
  kullanıcı tanımlı ağ için sağladığı gömülü DNS çözümleyicisidir. Konteynerin içindeki bir NAT kuralı
  127.0.0.11:53'e giden sorguları dockerd'nin dinlediği iç porta yönlendirir
  (`evidence/gorev3/client1_dns_nat_kurallari.txt`).
- Bu bir **servis keşfi** mekanizmasıdır:
  - **DHCP değildir.** IP adresleri Docker'ın IPAM bileşeni tarafından konteyner oluşturulurken atanır
    (burada `ipv4_address` ile sabit). Ağda DHCP mesajı yoktur.
  - **Bağımsız, yetkili bir DNS sunucusu değildir.** Bir alan adının (zone) sahibi değildir; yalnız aynı ağdaki
    servis adlarını ve takma adları bilir. Bilmediği adları ana makinenin DNS ayarlarına iletir.
    Başka ağdaki servisleri çözmez: client1 `app1` adını çözemez (Docker adı tanımadığı için sorguyu ana makinenin
    çözümleyicisine iletir, o da `SERVFAIL` döner), sensor1 `portal.g03.test` adını çözemez.
  - Kanıt: `evidence/gorev3/dns_testi.txt`, `evidence/gorev3/pcap_aciklama.md`.

## 6. Ağ yönetim yetkisi (NET_ADMIN)

`NET_ADMIN` yalnız üç serviste vardır: **client1**, **sensor1**, **sensor2**.

- **Neden gerekli:** Ölçümlerde gecikme ve paket kaybı `tc netem` ile konteynerin çıkış arayüzüne
  (`eth0`) eklenir. Docker'ın varsayılan yetkileri `tc` ile kural eklemeye izin vermez.
- **Neden yalnız onlarda:** HTTP deneyinin trafiğini client1, MQTT deneyininkini sensor1 ve sensor2 üretir;
  kural yalnız bu kaynaklara uygulanır. proxy, app1, app2, broker, collector ve client2'nin buna ihtiyacı
  yoktur; en az yetki ilkesi gereği verilmez.
- **Kapsamı:** Yetki konteynerin kendi ağ ad alanıyla sınırlıdır; ana makinenin ve diğer konteynerlerin
  arayüzlerini değiştiremez. `privileged` veya `network_mode: host` kullanılmaz.
- Kural konteynerle birlikte silinir. Ölçüm sırasında sensörlerin yeniden oluşturulmaması için
  `compose.deney.yaml` kullanılır.
