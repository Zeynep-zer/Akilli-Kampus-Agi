# Mosquitto notları

## Sürüm
eclipse-mosquitto:2.0.20 (sabit etiket, latest kullanılmadı)
sha256:21421af7b32bf9ce508e9090c8eb13bb81f410ca778dc205506180a6f862d0eb

## ACL yöntemi
Kullanılan yöntem: acl_file (config/mosquitto/acl)
Neden: Kurallar sabit; düz metin dosyası Git'te tutulur ve temiz kurulumda aynı şekilde yeniden gelir.
Bu sürüm destekliyor mu: acl_file, Mosquitto'nun mosquitto.conf man sayfasında "General Options" altında tanımlı (kaynak: mosquitto.org/man/mosquitto-conf-5.html). Güncel sayfa eklenti kullanımını öneriyor; biz yerleşik acl_file ile eclipse-mosquitto:2.0.20 üzerinde çalıştık. Çalıştığı Görev 5 testlerinde doğrulanacak.

## Yetki mantığı (en az yetki)
- Sensörler yalnız kendi konularına yazar, hiçbir şey okuyamaz.
- Collector yalnız iki sensör konusunu okur, yazamaz. Böylece ele geçirilse bile sensör verisi sahte yazılamaz.

## Kurallar
- sensor1: sadece campus/g03/sensor1/temperature konusuna yazar
- sensor2: sadece campus/g03/sensor2/temperature konusuna yazar
- collector:  campus/g03/sensor1/temperature konusunu ve campus/g03/sensor2/temperature konusunu okur

## Parola dosyası
Yöntem: mosquitto_passwd; parolalar setup.sh ile rastgele üretilir.

## TLS
Port 8883; broker için ca.crt, server.crt, server.key gerekir. (Henüz aktif değil.)
## TLS sürümü
tls_version ayarı verilmedi, Mosquitto'nun varsayılanı kullanıldı. Ödev sürüm belirtmiyor. RFC 9431 (MQTT için ACE profili) TLS 1.3'ü önerir, bu bir ödev kuralı değil tavsiyedir. Gerçekte müzakere edilen sürüm TLS açılınca paket yakalama ya da openssl s_client çıktısıyla belirlenecek. (TODO)