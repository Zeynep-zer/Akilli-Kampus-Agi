"""Kesinti deneyi - ANA MAKİNE tarafı (yönetici). Kişi 2.

Akış (varsayılan):
   0. sn  istemci (client1) saniyede 1 HTTPS isteği göndermeye başlar
  30. sn  app1 durdurulur   (docker compose stop app1)
  60. sn  app1 başlatılır   (docker compose start app1)
  90. sn  deney biter

Zamanlar istemcinin "#START" anına göre ölçülür; böylece ana makine ile konteyner
saatlerinin farkı sonucu etkilemez.

Çıktılar (results/raw/kesinti/<deney_id>/):
  istekler.csv   her istek: zaman, süre, başarı, durum kodu, yanıt veren örnek, hata
  olaylar.csv    stop/start komutlarının zamanları
  proxy.log, app1.log, app2.log   deney süresince konteyner logları
  ozet.json      başarısız istek sayısı, toparlanma süresi vb.

Kullanım (repo kök klasöründen, kurulum çalışırken):
  python scripts/kesinti.py --compose config/caddy/compose.dev.yaml --tekrar 1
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


def compose(args, *komut, **kw):
    return subprocess.run(["docker", "compose", "-f", args.compose, *komut],
                          capture_output=True, text=True, encoding="utf-8", **kw)


def toparlanma_hesapla(istekler, t_stop, ardisik=5):
    """t_stop'tan sonra başlayan isteklerde, art arda `ardisik` başarılı isteğin
    ilkinin başlangıcına kadar geçen süre (sn). Bulunamazsa None."""
    sonra = [r for r in istekler if float(r["baslangic_s"]) >= t_stop]
    for i in range(len(sonra) - ardisik + 1):
        if all(r["basari"] == "1" for r in sonra[i:i + ardisik]):
            return float(sonra[i]["baslangic_s"]) - t_stop
    return None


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

    deney_id = f"kesinti_{datetime.now().strftime('%Y%m%d_%H%M%S')}_t{args.tekrar}"
    klasor = Path(args.cikti) / deney_id
    klasor.mkdir(parents=True, exist_ok=True)
    print(f"Deney: {deney_id}\nÇıktı: {klasor}")

    # 0) Ön kontrol: hedef servis çalışıyor mu?
    r = compose(args, "ps", "--status", "running", "--services")
    if args.hedef not in r.stdout.split():
        sys.exit(f"HATA: {args.hedef} çalışmıyor. Önce kurulumu başlatın (docker compose up -d).")

    # 1) İstemci scriptini konteynere kopyala
    r = compose(args, "cp", str(ISTEMCI_SCRIPT), f"{args.istemci}:/tmp/kesinti_istemci.py")
    if r.returncode != 0:
        sys.exit("HATA: script konteynere kopyalanamadı:\n" + r.stderr)

    log_baslangic = simdi_iso()

    # 2) İstemciyi başlat (konteyner içinde)
    proc = subprocess.Popen(
        ["docker", "compose", "-f", args.compose, "exec", "-T", args.istemci,
         "python", "/tmp/kesinti_istemci.py", "--url", args.url, "--cafile", args.cafile,
         "--sure", str(args.sure)],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8")

    satirlar, basladi = [], threading.Event()
    t0_host = [None]

    def oku():
        for line in proc.stdout:
            line = line.rstrip("\n")
            if line == "#START":
                t0_host[0] = time.monotonic()
                basladi.set()
            elif line == "#END":
                break
            elif line:
                satirlar.append(line)
                if not line.startswith("seq"):
                    s = line.split(",")
                    print(f"  t={float(s[2]):5.1f}s  kod={s[5]:>3}  örnek={s[6] or '-':5}  {s[7]}")

    okuyucu = threading.Thread(target=oku, daemon=True)
    okuyucu.start()
    if not basladi.wait(30):
        proc.kill()
        sys.exit("HATA: istemci başlamadı.\n" + proc.stderr.read())

    def gecen():
        return time.monotonic() - t0_host[0]

    olaylar = []

    def olay(ad, plan, *komut):
        bekle = plan - gecen()
        if bekle > 0:
            time.sleep(bekle)
        t_komut = gecen()
        rr = compose(args, *komut)
        t_bitti = gecen()
        olaylar.append({"olay": ad, "planlanan_s": plan, "komut_s": round(t_komut, 3),
                        "tamamlandi_s": round(t_bitti, 3), "zaman_utc": simdi_iso(),
                        "komut": " ".join(komut), "donus_kodu": rr.returncode})
        print(f">>> {ad}: t={t_komut:.2f}s (tamamlandı {t_bitti:.2f}s)")

    # 3) Olaylar
    olay(f"{args.hedef}_durdur", args.durdur, "stop", args.hedef)
    olay(f"{args.hedef}_baslat", args.baslat, "start", args.hedef)

    proc.wait()
    okuyucu.join(5)

    # 4) Kayıtlar
    (klasor / "istekler.csv").write_text("\n".join(satirlar) + "\n", encoding="utf-8")
    with open(klasor / "olaylar.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(olaylar[0].keys()))
        w.writeheader()
        w.writerows(olaylar)
    for servis in ("proxy", "app1", "app2"):
        r = compose(args, "logs", "--no-color", "--timestamps", "--since", log_baslangic, servis)
        (klasor / f"{servis}.log").write_text(r.stdout + r.stderr, encoding="utf-8")

    # 5) Özet
    istekler = list(csv.DictReader(satirlar))
    t_stop = olaylar[0]["tamamlandi_s"]
    t_start = olaylar[1]["tamamlandi_s"]
    basarisiz = [r for r in istekler if r["basari"] != "1"]
    kesintide = [r for r in istekler if t_stop <= float(r["baslangic_s"]) < t_start]
    toparlanma = toparlanma_hesapla(istekler, olaylar[0]["komut_s"])

    ozet = {
        "deney_id": deney_id,
        "tekrar": args.tekrar,
        "toplam_istek": len(istekler),
        "basarili": len(istekler) - len(basarisiz),
        "basarisiz": len(basarisiz),
        "basarisiz_istek_zamanlari_s": [float(r["baslangic_s"]) for r in basarisiz],
        "kesinti_araliginda_yanit_veren_ornekler": sorted({r["ornek"] for r in kesintide if r["ornek"]}),
        "toparlanma_suresi_s": None if toparlanma is None else round(toparlanma, 3),
        "olaylar": olaylar,
    }
    if not basarisiz:
        ozet["not"] = "Ölçüm çözünürlüğünde kesinti gözlenmedi."
    (klasor / "ozet.json").write_text(json.dumps(ozet, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n=== ÖZET ===")
    print(f"Toplam istek       : {ozet['toplam_istek']}")
    print(f"Başarısız          : {ozet['basarisiz']}  {ozet['basarisiz_istek_zamanlari_s']}")
    print(f"Kesintide yanıtlayan: {ozet['kesinti_araliginda_yanit_veren_ornekler']}")
    print(f"Toparlanma süresi  : {ozet['toparlanma_suresi_s']} sn")
    if "not" in ozet:
        print(ozet["not"])
    print(f"Kayıtlar           : {klasor}")


if __name__ == "__main__":
    main()
