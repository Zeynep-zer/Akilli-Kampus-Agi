# Katkı Kaydı

- **Grup No:** g03
- **Video Bağlantısı:** (Hafta 5'te eklenecek)

## Roller ve Sorumluluklar

| Rol | Ad Soyad | Sorumlu Görevler | Ana Klasörler / Dosyalar |
| :--- | :--- | :--- | :--- |
| Kişi 1 | Azra Taşhan | Altyapı ve ağ (Görev 1, 2, 3) | `compose.yaml`, `config/network/`, `evidence/` |
| Kişi 2 | Ayşegül Karataş | Web, HTTPS, kesinti (Görev 4, 8) | `src/web/`, `config/caddy/` |
| Kişi 3 | Zeynep Özer | MQTT / IoT (Görev 5) | `src/sensor/`, `src/collector/`, `config/mosquitto/` |
| Kişi 4 | Şevval Küçükyılmaz | Ölçüm, analiz, rapor (Görev 6, 7, 9, 10) | `scripts/`, `results/`, `rapor/` |

## Katkı Kayıtları

| Tarih | Kişi | Yapılan İş / Dosya | Yapay Zekâ Desteği | Durum |
| :--- | :--- | :--- | :--- | :--- |
| 2026-12-08 | Kişi 4 - Şevval Küçükyılmaz | `contributions.md` başlatıldı ve 10 bölümlü rapor iskeleti (`rapor/rapor_taslak.md`) oluşturuldu | Taslak düzenleme için kullanıldı | Tamamlandı |
| 2026-12-08 | Kişi 4 - Şevval Küçükyılmaz | HTTP/MQTT hesap formülleri özeti yazıldı (`rapor/formuller.md`) | Formül açıklamalarının düzenlenmesinde kullanıldı | Tamamlandı |
| 2026-12-08 | Kişi 4 - Şevval Küçükyılmaz | HTTP ölçüm scripti yazıldı, zaman damgalı CSV üretir (`scripts/http_olcum.py`) | Kodun ilk taslağı yapay zekâ ile yazıldı, işleyişi öğrenci tarafından incelendi | Tamamlandı |
| 2026-12-08 | Kişi 4 - Şevval Küçükyılmaz | HTTP hesap scripti yazıldı, başarı oranı, medyan, p95 ve 3 tekrarın ortalama/min–maks özeti (`scripts/http_hesapla.py`) | Kodun ilk taslağı yapay zekâ ile yazıldı, işleyişi öğrenci tarafından incelendi | Tamamlandı |
| 2026-12-11 | Kişi 1 - Azra Taşhan | Ubuntu 20.04 → 22.04 yükseltmesi, Docker Engine/Compose ve ağ araçlarının kurulumu; `compose.yaml` (3 ağ, sabit IP'ler, `backend` internal, port yayını yalnız proxy 127.0.0.1), `src/client/Dockerfile`, `scripts/up.sh` / `down.sh` / `clean.sh`, `scripts/kanit/` (Görev 1–3 kanıt betikleri), `config/network/` (topoloji, IP planı, erişim matrisi). Sensör ve collector Dockerfile taslakları entegrasyon için yazıldı, Kişi 3 kontrol edip onayladı. | `compose.yaml`, Dockerfile'lar, betikler ve belgelerin ilk taslağı yapay zekâ ile hazırlandı; öğrenci tarafından incelendi, kendi makinesinde çalıştırılıp test edildi | Tamamlandı |
| 2026-11-28 | Kişi 2 - Ayşegül Karataş | app1/app2 web uygulaması (`/` ve `/health`), Dockerfile ve README (`src/web/`) | Kod yazımında kullanıldı | Tamamlandı |
| 2026-12-08 | Kişi 2 - Ayşegül Karataş | Caddy HTTPS (yerel CA), round robin yük dağıtımı, aktif sağlık kontrolü (`config/caddy/Caddyfile`); kesinti deney betikleri (`scripts/kesinti.py`, `scripts/kesinti_istemci.py`) | Yapılandırma ve betik yazımında kullanıldı | Tamamlandı |
| 2026-12-11 | Kişi 2 - Ayşegül Karataş | Kişi 1'in sabit IP'li compose'u ile entegrasyon, test adresleri güncellendi, deneme kurulumu kaldırıldı | Entegrasyon kontrolünde kullanıldı | Tamamlandı |
| 2026-12-12 | Kişi 2 - Ayşegül Karataş | HTTPS kanıt betiği (`scripts/kanit/gorev4_https.sh`) ve Linux'ta kanıt çıktısı (`evidence/gorev4/https_testleri.txt`, 5/5 test geçti) | Betik yazımında kullanıldı | Tamamlandı |
| 2026-12-12 | Kişi 2 - Ayşegül Karataş | Kesinti deneyi 3 tekrar (`results/raw/kesinti/`); geçersiz bir tekrar tespit edildi, betik düzeltildi, tekrar yeniden yapıldı (`NOTLAR.md`) | Hata analizi ve betik düzeltmesinde kullanıldı | Tamamlandı |
| 2026-12-12 | Kişi 2 - Ayşegül Karataş | Rapor Bölüm 8 (kesinti analizi) ve HTTPS kısmı taslağı (`rapor/kisi2_bolum8_https_taslak.md`) | Metin taslağında kullanıldı | Tamamlandı |
| 2027-01-01 | Kişi 1 - Azra Taşhan | Ölçüm altyapısı (`compose.deney.yaml`, `NET_ADMIN`, deney değişkenleri; proxy ve broker'da IP yönlendirme kapatıldı), yenilenen sürüm ve yalıtım kanıtları, rapor Bölüm 2-3-4 taslağı (`rapor/kisi1_bolum2_3_4_taslak.md`), README güncellemesi, teslim zip betiği (`scripts/zip_hazirla.sh`) | Yapılandırma değişikliklerinin, zip betiğinin, README'nin ve rapor taslağının yazılmasında, testlerin çalıştırılmasında ve metnin kanıtlarla karşılaştırılmasında yapay zekâ kullanıldı | Rapor taslağında ölçüm makinesi bilgisi bekleniyor |

## Kişi 3 Zeynep — MQTT / IoT (Görev 5 ve Ortak Hazırlıklar)

### Geçen Hafta Yapılanlar (Hafta 1–2 MQTT ve Ortam Hazırlığı)
- Mosquitto'nun TLS, parola dosyası ve ACL desteği araştırıldı; sabit sürümlü `eclipse-mosquitto:2.0.20` imajı ve `acl_file` yaklaşımı seçilerek dokümante edildi[cite: 3, 7].
- `config/mosquitto/mosquitto.conf` taslağı oluşturuldu (anonim erişim kapalı, MQTT 5.0, TLS portu 8883) ve `config/mosquitto/acl` ile en az yetki kuralları (`sensor1`/`sensor2` kendi konularına yazma, `collector` iki konuyu okuma) tanımlandı[cite: 3, 7].
- `src/sensor/sensor.py` yazıldı; her saniye JSON formatında `sensor_id`, `seq`, `sent_at` ve `value` alanlarını üretecek şekilde düzenlendi (`MAX_MESSAGES` desteği ile)[cite: 3, 7].
- `src/collector/collector.py` yazıldı; iki sensör konusuna abone olup mesajları alınma zamanıyla (`received_at`) birlikte CSV dosyasına kaydedecek ve `repeat`/`profile`/`run_id` alanlarını taşıyacak şekilde kurgulandı[cite: 3, 5, 7].
- `scripts/setup.sh` içerisinde `sensor1`, `sensor2` ve `collector` için rastgele parola üretimi ve parola dosyası kurulumu eklendi; `.env.example`, `.gitignore` ve `.gitattributes` (`.sh` için LF satır sonu) düzenlemeleri yapıldı.
- `src/sensor/requirements.txt` ve `src/collector/requirements.txt` içinde `paho-mqtt` sürümü sabitlendi[cite: 8].

### Bugün Yapılanlar (2026-12-09 — Hafta 3 Hazırlık ve Güncellemeler)
- Kodlar ve yapılandırmalar ödev metnine göre tekrar kontrol edildi; istemcilerde CA ve sunucu adı doğrulaması, `clean_start=True`, `retain=False` ve güvenli kapanış kurgusu netleştirildi[cite: 3, 5, 7].
- `scripts/setup.sh` içinde yerel TLS CA ve broker sertifikalarının (`SAN: DNS:broker,DNS:localhost`) üretilmesi ve `mosquitto.conf` TLS satırlarının aktif edilmesi için hazırlık yapıldı[cite: 3, 7].
- `scripts/mqtt_auth_checks.sh` yetkilendirme/güvenlik test betiği taslağı, Rapor Bölüm 5 taslağı ve sera sıcaklığı senaryosuna yönelik Görev 9 hipotez taslakları hazırlandı[cite: 3, 4, 7].
