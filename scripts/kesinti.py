"""Kesinti deneyi - ANA MAKİNE tarafı (yönetici). Kişi 2.

Akış (varsayılan):
   0. sn  istemci (client1) saniyede 1 HTTPS isteği göndermeye başlar
  30. sn  app1 durdurulur   (docker compose stop app1)
  60. sn  app1 başlatılır   (docker compose start app1)
  90. sn  deney biter

Zamanlar istemcinin "#START" anına göre ölçülür; böylece ana makine ile konteyner
saatlerinin farkı sonucu etkilemez.

Güvenlik önlemleri (12 Ara hatalı denemesinden sonra eklendi, bkz. results/raw/kesinti/NOTLAR.md):
  - Başlamadan önce istemci konteynerinde önceki bir deneyden kalan istemci varsa durdurulur.
  - Ctrl+C ile kesilirse konteynerdeki istemci de durdurulur; app1 durdurulmuş kaldıysa
    yeniden başlatılır; yarım deney kaydedilmez.
  - Sonda proxy logundaki istek sayısı istemcinin gönderdiğiyle karşılaştırılır;
    farklıysa (aynı anda başka trafik varsa) özette UYARI verilir.

Çıktılar (results/raw/kesinti/<deney_id>/):
  istekler.csv   her istek: zaman, süre, başarı, durum kodu, yanıt veren örnek, hata
  olaylar.csv    stop/start komutlarının zamanları
  proxy.log, app1.log, app2.log   deney süresince konteyner logları
  ozet.json      başarısız istek sayısı, toparlanma süresi vb.

Kullanım (repo kök klasöründen, ./scripts/up.sh ile kurulum çalışırken):
  python3 scripts/kesinti.py --tekrar 1
"""
import argparse
import csv
import json
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

ISTEMCI_SCRIPT = Path(__file__).with_name("kesinti_istemci.py")


def simdi_iso():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def compose(args, *komut):
    return subprocess.run(["docker", "compose", "-f", args.compose, *komut],
                          capture_output=True, text=True, encoding="utf-8")


def calisan_istemciler(args):
    """İstemci konteynerinde hâlâ çalışan kesinti_istemci.py süreçlerinin PID listesi."""
    r = compose(args, "exec", "-T", args.istemci, "pgrep", "-f", "kesinti_istemci.py")
    return r.stdout.split()


def istemcileri_durdur(args):
    """İstemci konteynerindeki tüm kesinti_istemci.py süreçlerini sonlandırır."""
    compose(args, "exec", "-T", args.istemci, "pkill", "-f", "kesinti_istemci.py")


def toparlanma_hesapla(istekler, t_stop, ardisik=5):
    """t_stop'tan sonra başlayan isteklerde, art arda `ardisik` başarılı isteğin
    ilkinin başlangıcına kadar geçen süre (sn). Bulunamazsa None."""
    sonra = [r for r in istekler if float(r["baslangic_s"]) >= t_stop]
    for i in range(len(sonra) - ardisik + 1):
        if all(r["basari"] == "1" for r in sonra[i:i + ardisik]):
            return float(sonra[i]["baslangic_s"]) - t_stop
    return None


def deneyi_calistir(args, durum):
    """İstemciyi başlatır, olayları zamanında uygular. Sonuçları `durum`a yazar."""
    proc = subprocess.Popen(
        ["docker", "compose", "-f", args.compose, "exec", "-T", args.istemci,
         "python", "/tmp/kesinti_istemci.py", "--url", args.url, "--cafile", args.cafile,
         "--sure", str(args.sure)],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8")
    durum["proc"] = proc

    basladi = threading.Event()
    t0 = [None]

    def oku():
        for line in proc.stdout:
            line = line.rstrip("\n")
            if line == "#START":
                t0[0] = time.monotonic()
                basladi.set()
            elif line == "#END":
                break
            elif line:
                durum["satirlar"].append(line)
                if not line.startswith("seq"):
                    s = line.split(",")
                    print(f"  t={float(s[2]):5.1f}s  kod={s[5]:>3}  örnek={s[6] or '-':5}  {s[7]}")

    okuyucu = threading.Thread(target=oku, daemon=True)
    okuyucu.start()
    if not basladi.wait(30):
        proc.kill()
        sys.exit("HATA: istemci başlamadı.\n" + proc.stderr.read())

    def gecen():
        return time.monotonic() - t0[0]

    def olay(ad, plan, *komut):
        bekle = plan - gecen()
        if bekle > 0:
            time.sleep(bekle)
        t_komut = gecen()
        rr = compose(args, *komut)
        t_bitti = gecen()
        durum["olaylar"].append({"olay": ad, "planlanan_s": plan, "komut_s": round(t_komut, 3),
                                 "tamamlandi_s": round(t_bitti, 3), "zaman_utc": simdi_iso(),
                                 "komut": " ".join(komut), "donus_kodu": rr.returncode})
        print(f">>> {ad}: t={t_komut:.2f}s (tamamlandı {t_bitti:.2f}s)")

    olay(f"{args.hedef}_durdur", args.durdur, "stop", args.hedef)
    olay(f"{args.hedef}_baslat", args.baslat, "start", args.hedef)

    proc.wait()
    okuyucu.join(5)


def yarida_kesildi(args, durum, klasor):
    """Ctrl+C sonrası temizlik: istemciyi durdur, hedef durdurulmuş kaldıysa başlat."""
    print("\nDeney yarıda kesildi (Ctrl+C). Temizleniyor...")
    if durum.get("proc"):
        durum["proc"].kill()
    istemcileri_durdur(args)
    print(f"  {args.istemci} içindeki istemci durduruldu.")
    yapilan = [o["olay"] for o in durum["olaylar"]]
    if f"{args.hedef}_durdur" in yapilan and f"{args.hedef}_baslat" not in yapilan:
        compose(args, "start", args.hedef)
        print(f"  {args.hedef} durdurulmuş kalmıştı, yeniden başlatıldı.")
    try:
        klasor.rmdir()  # yarım deneyin boş klasörünü bırakma
    except OSError:
        pass
    sys.exit("Deney geçersiz; kayıt yapılmadı. Aynı --tekrar numarasıyla yeniden çalıştırın.")


def kaydet_ve_ozetle(args, deney_id, klasor, log_baslangic, durum, onceki_temizlendi):
    satirlar, olaylar = durum["satirlar"], durum["olaylar"]

    # Kayıtlar
    (klasor / "istekler.csv").write_text("\n".join(satirlar) + "\n", encoding="utf-8")
    with open(klasor / "olaylar.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(olaylar[0].keys()))
        w.writeheader()
        w.writerows(olaylar)
    loglar = {}
    for servis in ("proxy", "app1", "app2"):
        r = compose(args, "logs", "--no-color", "--timestamps", "--since", log_baslangic, servis)
        loglar[servis] = r.stdout + r.stderr
        (klasor / f"{servis}.log").write_text(loglar[servis], encoding="utf-8")

    # Özet
    istekler = list(csv.DictReader(satirlar))
    t_stop = olaylar[0]["tamamlandi_s"]
    t_start = olaylar[1]["tamamlandi_s"]
    basarisiz = [r for r in istekler if r["basari"] != "1"]
    kesintide = [r for r in istekler if t_stop <= float(r["baslangic_s"]) < t_start]
    toparlanma = toparlanma_hesapla(istekler, olaylar[0]["komut_s"])
    # Proxy'nin bu sürede gördüğü "GET /" sayısı: istemcinin gönderdiğine eşit olmalı.
    proxy_istek = sum(1 for l in loglar["proxy"].splitlines()
                      if '"handled request"' in l and '"uri":"/"' in l)

    ozet = {
        "deney_id": deney_id,
        "tekrar": args.tekrar,
        "toplam_istek": len(istekler),
        "basarili": len(istekler) - len(basarisiz),
        "basarisiz": len(basarisiz),
        "basarisiz_istek_zamanlari_s": [float(r["baslangic_s"]) for r in basarisiz],
        "kesinti_araliginda_yanit_veren_ornekler": sorted({r["ornek"] for r in kesintide if r["ornek"]}),
        "toparlanma_suresi_s": None if toparlanma is None else round(toparlanma, 3),
        "proxy_gordugu_istek": proxy_istek,
        "onceki_istemci_temizlendi": onceki_temizlendi,
        "olaylar": olaylar,
    }
    if not basarisiz:
        ozet["not"] = "Ölçüm çözünürlüğünde kesinti gözlenmedi."
    if proxy_istek != len(istekler):
        ozet["uyari"] = (f"Proxy {proxy_istek} istek gördü, istemci {len(istekler)} gönderdi: "
                         "deney sırasında başka trafik vardı. Bu tekrar GEÇERSİZ, yeniden çalıştırın.")
    (klasor / "ozet.json").write_text(json.dumps(ozet, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n=== ÖZET ===")
    print(f"Toplam istek        : {ozet['toplam_istek']}  (proxy'nin gördüğü: {proxy_istek})")
    print(f"Başarısız           : {ozet['basarisiz']}  {ozet['basarisiz_istek_zamanlari_s']}")
    print(f"Kesintide yanıtlayan: {ozet['kesinti_araliginda_yanit_veren_ornekler']}")
    print(f"Toparlanma süresi   : {ozet['toparlanma_suresi_s']} sn")
    if "not" in ozet:
        print(ozet["not"])
    if "uyari" in ozet:
        print("UYARI: " + ozet["uyari"])
    print(f"Kayıtlar            : {klasor}")


def main():
    p = argparse.ArgumentParser(description="app1 kesinti deneyi")
    p.add_argument("--compose", default="compose.yaml", help="compose dosyası")
    p.add_argument("--istemci", default="client1")
    p.add_argument("--hedef", default="app1", help="durdurulacak servis")
    p.add_argument("--url", default="https://portal.g03.test/")
    p.add_argument("--cafile", default="/certs/root.crt", help="CA yolu (istemci konteynerinde)")
    p.add_argument("--durdur", type=float, default=30)
    p.add_argument("--baslat", type=float, default=60)
    p.add_argument("--sure", type=float, default=90)
    p.add_argument("--tekrar", type=int, default=1, help="tekrar numarası (1, 2, 3)")
    p.add_argument("--cikti", default="results/raw/kesinti")
    args = p.parse_args()

    # Ön kontrol 1: hedef servis çalışıyor mu?
    r = compose(args, "ps", "--status", "running", "--services")
    if args.hedef not in r.stdout.split():
        sys.exit(f"HATA: {args.hedef} çalışmıyor. Önce kurulumu başlatın (./scripts/up.sh).")

    # Ön kontrol 2: önceki (ör. Ctrl+C ile kesilmiş) bir deneyden kalan istemci var mı?
    # Varsa aynı anda iki istemci istek gönderir ve deney geçersiz olur.
    onceki_temizlendi = False
    eski = calisan_istemciler(args)
    if eski:
        print(f"UYARI: {args.istemci} içinde önceki deneyden kalan istemci çalışıyor "
              f"(PID {' '.join(eski)}). Durduruluyor...")
        istemcileri_durdur(args)
        time.sleep(1)
        if calisan_istemciler(args):
            sys.exit("HATA: eski istemci durdurulamadı. Elle durdurun: "
                     f"docker compose exec {args.istemci} pkill -f kesinti_istemci.py")
        onceki_temizlendi = True
        print("Eski istemci durduruldu.")

    deney_id = f"kesinti_{datetime.now().strftime('%Y%m%d_%H%M%S')}_t{args.tekrar}"
    klasor = Path(args.cikti) / deney_id
    klasor.mkdir(parents=True, exist_ok=True)
    print(f"Deney: {deney_id}\nÇıktı: {klasor}")

    # İstemci scriptini konteynere kopyala
    r = compose(args, "cp", str(ISTEMCI_SCRIPT), f"{args.istemci}:/tmp/kesinti_istemci.py")
    if r.returncode != 0:
        klasor.rmdir()
        sys.exit("HATA: script konteynere kopyalanamadı:\n" + r.stderr)

    log_baslangic = simdi_iso()
    durum = {"satirlar": [], "olaylar": [], "proc": None}
    try:
        deneyi_calistir(args, durum)
    except KeyboardInterrupt:
        yarida_kesildi(args, durum, klasor)

    kaydet_ve_ozetle(args, deney_id, klasor, log_baslangic, durum, onceki_temizlendi)


if __name__ == "__main__":
    main()
