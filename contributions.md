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