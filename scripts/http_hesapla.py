#!/usr/bin/env python3
"""HTTP ölçüm CSV'sinden özet metrikleri hesaplar.

Girdi : http_olcum.py'nin ürettiği CSV (varsayılan results/raw/http_olcum.csv)
Çıktı : results/http_tekrar_ozet.csv  -> her (profil, tekrar) için ayrı satır
        results/http_profil_ozet.csv  -> her profil için 3 tekrarın ort./min/maks

Tanımlar (raporda aynen yazılacak):
  başarı oranı = başarılı yanıt sayısı / toplam deneme sayısı x 100
                 (başarılı = HTTP 200 alınan istek)
  medyan, p95  = yalnızca başarılı isteklerin toplam süresi (ms) üzerinden
  p95          = sıralı n ölçümde ceil(0.95 x n). sıradaki değer (nearest-rank)
  timeout ve diğer başarısızlıklar ayrıca sayılır, veri dışına atılmaz.
"""
import argparse
import csv
import os
import statistics
from collections import defaultdict


def p95_nearest_rank(degerler):
    """ceil(0.95 x n). sıradaki değer. Float hatası olmasın diye tam sayı işlemi."""
    if not degerler:
        return None
    sirali = sorted(degerler)
    n = len(sirali)
    sira = (95 * n + 99) // 100  # = ceil(0.95 * n)
    return sirali[sira - 1]


def oku(yol):
    with open(yol, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def tekrar_ozeti(satirlar):
    gruplar = defaultdict(list)
    for s in satirlar:
        gruplar[(s["profile"], int(s["repeat"]))].append(s)

    sonuc = []
    for (profil, tekrar), grup in sorted(gruplar.items()):
        toplam = len(grup)
        basarili = [float(s["duration_ms"]) for s in grup if s["success"] == "1"]
        timeout = sum(1 for s in grup if s["error"] == "timeout")
        diger = sum(1 for s in grup if s["success"] != "1" and s["error"] != "timeout")
        sonuc.append({
            "profile": profil,
            "repeat": tekrar,
            "total": toplam,
            "success_count": len(basarili),
            "success_rate": round(len(basarili) / toplam * 100, 2),
            "timeout_count": timeout,
            "other_fail_count": diger,
            "median_ms": round(statistics.median(basarili), 3) if basarili else "",
            "p95_ms": round(p95_nearest_rank(basarili), 3) if basarili else "",
        })
    return sonuc


def profil_ozeti(tekrarlar):
    gruplar = defaultdict(list)
    for t in tekrarlar:
        gruplar[t["profile"]].append(t)

    sonuc = []
    for profil, grup in sorted(gruplar.items()):
        satir = {"profile": profil, "repeats": len(grup)}
        for metrik in ("success_rate", "median_ms", "p95_ms"):
            v = [g[metrik] for g in grup if g[metrik] != ""]
            if v:
                satir[metrik + "_mean"] = round(statistics.mean(v), 3)
                satir[metrik + "_min"] = min(v)
                satir[metrik + "_max"] = max(v)
            else:
                satir[metrik + "_mean"] = satir[metrik + "_min"] = satir[metrik + "_max"] = ""
        sonuc.append(satir)
    return sonuc


def yaz(yol, satirlar):
    os.makedirs(os.path.dirname(yol) or ".", exist_ok=True)
    with open(yol, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(satirlar[0].keys()))
        w.writeheader()
        w.writerows(satirlar)


def main():
    p = argparse.ArgumentParser(description="HTTP ölçüm özetleyici")
    p.add_argument("--in", dest="girdi", default="results/raw/http_olcum.csv")
    p.add_argument("--outdir", default="results")
    a = p.parse_args()

    satirlar = oku(a.girdi)
    tekrarlar = tekrar_ozeti(satirlar)
    profiller = profil_ozeti(tekrarlar)

    yaz(os.path.join(a.outdir, "http_tekrar_ozet.csv"), tekrarlar)
    yaz(os.path.join(a.outdir, "http_profil_ozet.csv"), profiller)

    print("Tekrar bazında sonuçlar:")
    for t in tekrarlar:
        print("  %s tekrar %d: başarı %%%s, medyan %s ms, p95 %s ms, timeout %d, diğer hata %d"
              % (t["profile"], t["repeat"], t["success_rate"], t["median_ms"],
                 t["p95_ms"], t["timeout_count"], t["other_fail_count"]))
    print("Dosyalar: %s/http_tekrar_ozet.csv, %s/http_profil_ozet.csv" % (a.outdir, a.outdir))


if __name__ == "__main__":
    main()
