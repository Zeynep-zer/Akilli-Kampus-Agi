## 5. Güvenlik, Kimlik Doğrulama ve Ağ Yalıtımı (Görev 5)

### 5.1 TLS / CA ve SAN Doğrulaması
- Broker 8883 portunda TLS ile çalışır; istemciler CA sertifikası (`ca.crt`) ile broker kimliğini doğrular.
- Yerel Windows ortamında `config/mosquitto/certs/` altında `ca.crt`, `server.crt` ve `server.key` bulunmadığından uçtan uca doğrulama Linux ortamında tamamlanacaktır.

### 5.2 Kimlik Doğrulama ve ACL Kuralları
- `allow_anonymous false` ile anonim bağlantılar kapalıdır; hesaplar `passwd` ile doğrulanır.
- `acl` kuralları `collector`, `sensor1` ve `sensor2` için konu bazlı okuma/yazma sınırları uygular.
- `scripts/mqtt_auth_checks.sh` komutları `-V mqttv5 -q 1` ve `--cafile "$CA_CERT"` ile güncellenmiştir.

### 5.3 Ağ Yalıtımı vs. ACL
- **Ağ yalıtımı:** Hangi konteynerlerin hangi IP/porta erişebileceğini ağ katmanında sınırlar; erişim yoksa bağlantı kurulmaz.
- **ACL:** Kimliği doğrulanmış istemcinin hangi MQTT konularına yayın/abonelik yapabileceğini belirler; ihlalde broker `Not authorized` üretir.

### 5.4 Kanıt Dosyaları (`evidence/gorev5/`)
- `evidence/gorev5/mqtt_auth_checks.log` (Linux'ta 3 test sonrası eklenecek)
- `evidence/gorev5/mqtt_collector_60s.log` (en az 60 sn `ABONE_OLDU:` ve akış kaydı)
- `results/raw/mqtt_log.csv` (60 sn ham veri)
