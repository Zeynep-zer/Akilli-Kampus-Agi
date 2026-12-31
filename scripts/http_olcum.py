#!/usr/bin/env python3
"""HTTP ölçüm scripti.

Bir profil için TEK tekrar çalıştırır:
  - warmup kadar ısınma isteği (kaydedilmez)
  - count kadar ölçüm isteği, aralarında interval saniye bekler
  - her ölçümü CSV'ye satır olarak ekler

Her istekte yeni TCP/TLS bağlantısı açılır, bu yüzden ölçülen süre
DNS/TCP/TLS maliyetini de içerir. Bütün profillerde aynı yöntem kullanılır.
HTTP sürümü HTTP/1.1 olarak sabittir (http.client yalnızca HTTP/1.1 konuşur).

Örnek:
  python3 scripts/http_olcum.py --url https://portal.g03.test/ \
      --cacert ca.crt --profile P0 --repeat 1
"""
import argparse
import csv
import http.client
import os
import ssl
import time
from datetime import datetime, timezone
from urllib.parse import urlparse

ALANLAR = [
    "timestamp_utc", "experiment_id", "repeat", "profile", "seq",
    "success", "duration_ms", "status_code", "http_version",
    "timeout_s", "response_bytes", "error",
]


def tek_istek(url, timeout, ctx):
    """Tek istek atar. (basari, sure_ms, durum_kodu, surum, bayt, hata) döner."""
    u = urlparse(url)
    yol = u.path or "/"
    if u.query:
        yol += "?" + u.query

    baslangic = time.perf_counter()
    conn = None
    try:
        if u.scheme == "https":
            conn = http.client.HTTPSConnection(
                u.hostname, u.port or 443, timeout=timeout, context=ctx)
        else:
            conn = http.client.HTTPConnection(
                u.hostname, u.port or 80, timeout=timeout)
        conn.request("GET", yol, headers={"Connection": "close"})
        yanit = conn.getresponse()
        govde = yanit.read()
        sure = (time.perf_counter() - baslangic) * 1000
        surum = "HTTP/1.1" if yanit.version == 11 else "HTTP/1.0"
        basari = 1 if yanit.status == 200 else 0
        return basari, sure, yanit.status, surum, len(govde), ""
    except (TimeoutError, ssl.SSLError) as e:
        sure = (time.perf_counter() - baslangic) * 1000
        hata = "timeout" if isinstance(e, TimeoutError) or "timed out" in str(e) else "ssl:" + str(e)
        return 0, sure, "", "HTTP/1.1", 0, hata
    except OSError as e:
        sure = (time.perf_counter() - baslangic) * 1000
        hata = "timeout" if "timed out" in str(e) else type(e).__name__ + ":" + str(e)
        return 0, sure, "", "HTTP/1.1", 0, hata
    finally:
        if conn is not None:
            conn.close()


def main():
    p = argparse.ArgumentParser(description="HTTP ölçüm scripti")
    p.add_argument("--url", required=True, help="Hedef adres, örn. https://portal.g03.test/")
    p.add_argument("--profile", required=True, choices=["P0", "P1", "P2"])
    p.add_argument("--repeat", type=int, required=True, help="Tekrar numarası (1, 2, 3)")
    p.add_argument("--experiment-id", default=None, help="Boşsa otomatik üretilir")
    p.add_argument("--cacert", default=None, help="CA sertifikası (https için)")
    p.add_argument("--warmup", type=int, default=10)
    p.add_argument("--count", type=int, default=100)
    p.add_argument("--interval", type=float, default=0.2, help="İstekler arası bekleme (sn)")
    p.add_argument("--timeout", type=float, default=5.0)
    p.add_argument("--out", default="results/raw/http_olcum.csv")
    a = p.parse_args()

    deney_id = a.experiment_id or (
        "http_%s_r%d_%s" % (a.profile, a.repeat,
                            datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")))

    ctx = None
    if a.url.startswith("https"):
        # Sertifika doğrulaması AÇIK kalır; yalnızca verilen CA güvenilir sayılır.
        ctx = ssl.create_default_context(cafile=a.cacert)

    # Isınma: sonuçlar kaydedilmez
    for _ in range(a.warmup):
        tek_istek(a.url, a.timeout, ctx)
        time.sleep(a.interval)

    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    yeni_dosya = not os.path.exists(a.out)
    with open(a.out, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if yeni_dosya:
            w.writerow(ALANLAR)
        for seq in range(1, a.count + 1):
            zaman = datetime.now(timezone.utc).isoformat()
            basari, sure, kod, surum, bayt, hata = tek_istek(a.url, a.timeout, ctx)
            w.writerow([zaman, deney_id, a.repeat, a.profile, seq, basari,
                        "%.3f" % sure, kod, surum, a.timeout, bayt, hata])
            f.flush()
            time.sleep(a.interval)

    print("Bitti: %s (%d ölçüm) -> %s" % (deney_id, a.count, a.out))


if __name__ == "__main__":
    main()
