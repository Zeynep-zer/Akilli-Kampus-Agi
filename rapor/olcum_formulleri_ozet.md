# Hesap Formülleri Özeti

## HTTP

- *Başarı oranı* = beklenen başarılı yanıt sayısı / toplam deneme sayısı × 100
- *Medyan ve p95:* yalnızca başarılı isteklerin toplam süresi üzerinden hesaplanır.
- *p95:* n başarılı ölçüm küçükten büyüğe sıralanır, ceil(0.95 × n). sıradaki değer alınır (nearest-rank yöntemi). Örnek: n = 100 ise 95. değer.
- *Timeout ve başarısızlıklar* ayrıca sayılır, sessizce veri dışına atılmaz.
- HTTP sürümü HTTP/1.1 olarak sabittir, istek timeout değeri 5 saniyedir.

## MQTT

- *Benzersiz teslim oranı* = alınan benzersiz (deney, sensor_id, seq) sayısı / üretilen mesaj sayısı × 100
- *Yinelenme sayısı* ayrıca verilir (QoS 1'de tekrar olabilir).
- *Gecikme* = alım zamanı − gönderim zamanı. Tüm konteynerler aynı Linux ana makinesinde çalıştığı için saat farkı yoktur.

## Tekrarlar

- Her tekrarın sonucu ayrı gösterilir.
- Ardından 3 tekrarın ortalaması ve min–maks aralığı verilir.

## Kesinti

- *Toparlanma süresi* = app1 durdurulduktan sonraki ilk 5 ardışık başarılı isteğin başlangıcına kadar geçen süre.
- Başarısız istek yoksa: "ölçüm çözünürlüğünde kesinti gözlenmedi".
