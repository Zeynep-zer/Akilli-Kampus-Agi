"""Kesinti deneyi - İSTEMCİ tarafı (client konteynerinin İÇİNDE çalışır). Kişi 2.

Saniyede 1 HTTPS isteği gönderir, her isteğin sonucunu stdout'a CSV satırı olarak yazar.
Sadece Python standart kütüphanesi kullanır.

  - Her istek YENİ bir TLS bağlantısıyla yapılır (bağlantı yeniden kullanımı yok).
  - HTTP/1.1, sadece CA sertifikası ile doğrulama (-k yok).
  - Zaman aşımı: soket işlemi başına 1 sn.
  - Zamanlar, scriptin başladığı ana (t0) göre saniye cinsinden.

Bu dosyayı doğrudan çalıştırmayın; ana makinedeki kesinti.py onu konteynere kopyalayıp çalıştırır.
"""
import argparse
import http.client
import json
import ssl
import sys
import time
from urllib.parse import urlparse

ALANLAR = ["seq", "planlanan_s", "baslangic_s", "sure_ms", "basari", "durum_kodu", "ornek", "hata"]


def tek_istek(host, port, path, ctx, timeout):
    """Bir istek gönderir; (durum_kodu, ornek, hata) döndürür."""
    conn = http.client.HTTPSConnection(host, port, context=ctx, timeout=timeout)
    try:
        conn.request("GET", path, headers={"Connection": "close"})
        resp = conn.getresponse()
        govde = resp.read()
        ornek = ""
        try:
            ornek = json.loads(govde).get("instance", "")
        except ValueError:
            pass
        return resp.status, ornek, ""
    except Exception as e:  # zaman aşımı, bağlantı reddi, TLS hatası...
        return 0, "", type(e).__name__ + ": " + str(e).replace(",", ";")[:120]
    finally:
        conn.close()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--url", required=True)
    p.add_argument("--cafile", required=True)
    p.add_argument("--sure", type=float, default=90, help="toplam süre (sn)")
    p.add_argument("--aralik", type=float, default=1.0, help="istekler arası (sn)")
    p.add_argument("--timeout", type=float, default=1.0)
    a = p.parse_args()

    u = urlparse(a.url)
    ctx = ssl.create_default_context(cafile=a.cafile)  # sunucu adı + CA doğrulaması açık
    ctx.set_alpn_protocols(["http/1.1"])

    n = int(a.sure / a.aralik)
    print(",".join(ALANLAR), flush=True)
    t0 = time.monotonic()
    print("#START", flush=True)  # ana makinedeki script zamanlamayı buna göre yapar

    for i in range(n):
        planlanan = i * a.aralik
        bekle = t0 + planlanan - time.monotonic()
        if bekle > 0:
            time.sleep(bekle)
        bas = time.monotonic()
        kod, ornek, hata = tek_istek(u.hostname, u.port or 443, u.path or "/", ctx, a.timeout)
        bit = time.monotonic()
        satir = [i + 1, f"{planlanan:.3f}", f"{bas - t0:.3f}", f"{(bit - bas) * 1000:.1f}",
                 1 if kod == 200 else 0, kod, ornek, hata]
        print(",".join(str(x) for x in satir), flush=True)

    print("#END", flush=True)


if __name__ == "__main__":
    sys.exit(main())
