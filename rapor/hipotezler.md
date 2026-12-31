# Senaryo ve Hipotezler (deneylerden önce yazıldı)

## Kullanım senaryosu

Sera sıcaklığı izleme. İki sensör (`sensor1`, `sensor2`) her saniye bir sıcaklık değeri (`campus/g03/<sensor>/temperature`) üretir.

## Sentetik veri tasarımı

| Sensör | Değer aralığı | Davranış |
| :--- | :--- | :--- |
| sensor1 | 20–23 °C | Dar aralık, sakin ölçümler |
| sensor2 | 15–27 °C | Geniş aralık, daha oynak ölçümler |

İki sensör aynı sıklıkta ve aynı sayıda mesaj gönderir. Fark yalnızca değerlerin dağılımındadır, bu yüzden ağ ölçümlerini (teslim oranı, gecikme) etkilemez.

## Hipotezler

**H1 (HTTP).** P1 profilinde başarılı isteklerin medyan süresi, P0'a göre en az 50 ms yüksek olacak. P2 profilinde (%1 paket kaybı) başarı oranı P1'e yakın kalacak, ancak p95 süresi P1'den yüksek olacak (TCP yeniden iletimi nedeniyle).

**H2 (MQTT).** P2 profilinde QoS 1'in benzersiz teslim oranı QoS 0'dan düşük olmayacak (eşit veya yüksek olacak). QoS 1'de yinelenen mesajlar görülebilecek ve yinelenme sayısı QoS 0'dan yüksek olma eğiliminde olacak; QoS 1'in gecikmesi (medyan ve p95) QoS 0'dan yüksek olacak.

## Sonuç değerlendirmesi

Bulgular bir hipotezi desteklemezse bu raporda açıkça yazılacak; sonuç beklentiye uydurulmayacak.
