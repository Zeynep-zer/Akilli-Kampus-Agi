#!/usr/bin/env python3
"""MQTT collector CSV'sinden özet metrikleri hesaplar.

Girdi : collector.py'nin yazdığı CSV (varsayılan results/raw/mqtt_log.csv)
        Sütunlar: run_id, repeat, profile, topic, qos, sensor_id, seq,
                  sent_at, received_at, value
Çıktı : results/mqtt_kosu_ozet.csv   -> her koşu (run_id) için ayrı satır
        results/mqtt_profil_ozet.csv -> her (profil, QoS) için tekrarların ort./min/maks

Tanımlar (raporda aynen yazılacak):
  benzersiz teslim oranı = alınan benzersiz (deney, sensor_id, seq) sayısı
                           / üretilen mesaj sayısı x 100
  yinelenme sayısı       = toplam alınan satır - benzersiz mesaj sayısı
  gecikme                = alım zamanı - gönderim zamanı (ms). Bir mesaj birden
                           fazla kez geldiyse ilk alımı kullanılır.
  medyan / p95           = benzersiz mesajların gecikmeleri üzerinden;
                           p95 = sıralı n değerde ceil(0.95 x n). sıradaki değer.
Tüm konteynerler aynı Linux ana makinesinde çalıştığı için saat farkı yoktur.
"""
import argparse
import csv
import os
import statistics
from collections import defaultdict
from datetime import datetime, timezone

from http_hesapla import p95_nearest_rank, yaz


def zaman_oku(metin):
    """Epoch saniyesi (sayı) veya ISO-8601 metnini UTC datetime'a çevirir."""
    metin = str(metin).strip()
    if not metin:
        return None
    try:
        return datetime.fromtimestamp(float(metin), tz=timezone.utc)
    except ValueError:
        pass
    try:
        d = datetime.fromisoformat(metin.replace("Z", "+00:00"))
    except ValueError:
        return None
    if d.tzinfo is None:  # saat dilimi yoksa UTC varsay
        d = d.replace(tzinfo=timezone.utc)
    return d


def oku(yol):
    with open(yol, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def kosu_ozeti(satirlar, uretilen):
    kosular = defaultdict(list)
    for s in satirlar:
        kosular[s["run_id"]].append(s)

    sonuc = []
    for run_id, grup in sorted(kosular.items()):
        bozuk = 0                # JSON olmayan / sensor_id veya seq boş satırlar
        gecerli_satir = 0
        ilk_alim = {}            # (run_id, sensor_id, seq) -> gecikme_ms (ilk alım)
        for s in grup:
            if s["sensor_id"] == "" or s["seq"] == "":
                bozuk += 1
                continue
            gecerli_satir += 1
            anahtar = (run_id, s["sensor_id"], s["seq"])
            if anahtar in ilk_alim:
                continue
            gonderim = zaman_oku(s["sent_at"])
            alim = zaman_oku(s["received_at"])
            if gonderim is None or alim is None:
                ilk_alim[anahtar] = None
            else:
                ilk_alim[anahtar] = (alim - gonderim).total_seconds() * 1000

        benzersiz = len(ilk_alim)
        gecikmeler = [g for g in ilk_alim.values() if g is not None]
        sonuc.append({
            "run_id": run_id,
            "repeat": grup[0]["repeat"],
            "profile": grup[0]["profile"],
            "qos": grup[0]["qos"],
            "produced": uretilen,
            "received_rows": gecerli_satir,
            "unique_received": benzersiz,
            "delivery_rate": round(benzersiz / uretilen * 100, 2),
            "duplicate_count": gecerli_satir - benzersiz,
            "malformed_rows": bozuk,
            "latency_median_ms": round(statistics.median(gecikmeler), 3) if gecikmeler else "",
            "latency_p95_ms": round(p95_nearest_rank(gecikmeler), 3) if gecikmeler else "",
        })
    return sonuc


def profil_ozeti(kosular):
    gruplar = defaultdict(list)
    for k in kosular:
        gruplar[(k["profile"], k["qos"])].append(k)

    sonuc = []
    for (profil, qos), grup in sorted(gruplar.items()):
        satir = {"profile": profil, "qos": qos, "repeats": len(grup)}
        for metrik in ("delivery_rate", "duplicate_count",
                       "latency_median_ms", "latency_p95_ms"):
            v = [g[metrik] for g in grup if g[metrik] != ""]
            if v:
                satir[metrik + "_mean"] = round(statistics.mean(v), 3)
                satir[metrik + "_min"] = min(v)
                satir[metrik + "_max"] = max(v)
            else:
                satir[metrik + "_mean"] = satir[metrik + "_min"] = satir[metrik + "_max"] = ""
        sonuc.append(satir)
    return sonuc


def main():
    p = argparse.ArgumentParser(description="MQTT ölçüm özetleyici")
    p.add_argument("--in", dest="girdi", default="results/raw/mqtt_log.csv")
    p.add_argument("--outdir", default="results")
    p.add_argument("--produced", type=int, default=240,
                   help="Koşu başına üretilen mesaj sayısı (2 sensör x 120 = 240)")
    a = p.parse_args()

    kosular = kosu_ozeti(oku(a.girdi), a.produced)
    profiller = profil_ozeti(kosular)

    yaz(os.path.join(a.outdir, "mqtt_kosu_ozet.csv"), kosular)
    yaz(os.path.join(a.outdir, "mqtt_profil_ozet.csv"), profiller)

    print("Koşu bazında sonuçlar:")
    for k in kosular:
        print("  %s (%s, QoS %s, tekrar %s): teslim %%%s, yinelenen %d, "
              "gecikme medyan %s ms, p95 %s ms, bozuk satır %d"
              % (k["run_id"], k["profile"], k["qos"], k["repeat"],
                 k["delivery_rate"], k["duplicate_count"],
                 k["latency_median_ms"], k["latency_p95_ms"], k["malformed_rows"]))
    print("Dosyalar: %s/mqtt_kosu_ozet.csv, %s/mqtt_profil_ozet.csv" % (a.outdir, a.outdir))


if __name__ == "__main__":
    main()
