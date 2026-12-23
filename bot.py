"""Hisse ve coinleri 100 üzerinden puanlar, siteyi (docs klasörü) günceller. Alım satım yapmaz.

  python bot.py            puanla ve siteyi aç
  python bot.py --sessiz   tarayıcı açmadan (GitHub Actions kullanır)
"""
import argparse
import json
import logging
import os
import sys
import time
import webbrowser
from pathlib import Path
sys.dont_write_bytecode = True   # klasör GitHub'a olduğu gibi yüklenebilsin
import yaml
import puan
from veri import BinanceVeri, YahooVeri

KOK = Path(__file__).parent
BASLIK = dict(binance="Crypto", bist="Borsa Istanbul", abd="US stocks")


def veri_ac(ad, p):
    return BinanceVeri(p) if ad == "binance" else YahooVeri(ad, p)


def yaz(yol, metin):
    g = yol.with_suffix(".tmp")
    g.write_text(metin, encoding="utf-8")
    os.replace(g, yol)


def piyasa(ad, p, ayar):
    print(f"\n{BASLIK.get(ad, ad)} hazırlanıyor...", flush=True)
    v = veri_ac(ad, p)
    barlar = v.tum_barlar()
    print("  puanlanıyor (birkaç dakika sürebilir)...", flush=True)
    s = puan.degerlendir(barlar, p, ayar)
    dosya = KOK / "kayit" / f"tahmin_{ad}.csv"
    puan.kaydet(dosya, s)
    for x in s["liste"]:
        x["isim"] = v.adlar.get(x["sembol"]) or ""
        x["sembol"] = x["sembol"].removesuffix(".IS").removesuffix("/USDT")
    k = s["karne"]
    print(f"  {len(s['liste'])} varlık puanlandı. Sıralama tuttu mu: {k['siralama']}. Yüksek puanlılar kazandırdı mı: {k['kazanc']}")
    for g in k["satir"]:
        print(f"    {g['grup']:22s} yükselen %{100 * g['yukselen']:.0f}, ortalama getiri %{100 * g['ortalama']:.1f}")
    print("  En yüksek 5:", ", ".join(f"{x['sembol']} ({x['puan']})" for x in s["liste"][:5]))
    print("  En düşük 5: ", ", ".join(f"{x['sembol']} ({x['puan']})" for x in s["liste"][-5:]))
    gunler = len(set(l.split(",")[0] for l in dosya.read_text(encoding="utf-8").splitlines()[1:]))
    return dict(ad=ad, baslik=BASLIK.get(ad, ad), gun=str(s["gun"].date()), zaman=time.strftime("%Y-%m-%d %H:%M", time.gmtime()), piyasa=s["piyasa"],
                liste=s["liste"], karne=k, canli=puan.canli_karne(dosya, barlar), kayitli_gun=gunler)


def calis(ayar):
    basarili = 0
    for ad, p in ayar["piyasalar"].items():
        if not p["acik"]:
            continue
        try:                       # bir piyasa alınamazsa sitede eski verisi kalır
            s = json.dumps(piyasa(ad, p, ayar), ensure_ascii=False, allow_nan=False, separators=(",", ":"))
            yaz(KOK / "docs" / "veri" / f"{ad}.js", f"(window.BP=window.BP||{{}}).{ad}={s};\n")
            basarili += 1
        except Exception as h:
            print(f"  Yapılamadı, eski veri korunuyor: {type(h).__name__}: {h}")
    print(f"\nBitti, {basarili} piyasa güncellendi.")
    return basarili


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    logging.getLogger("yfinance").setLevel(logging.CRITICAL)
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--sessiz", action="store_true")
    a = a.parse_args()
    try:
        n = calis(yaml.safe_load((KOK / "ayarlar.yaml").read_text(encoding="utf-8")))
    except KeyboardInterrupt:
        sys.exit("\nDurduruldu.")
    if not n:
        sys.exit("Hiçbir piyasa güncellenemedi.")
    if not a.sessiz:
        webbrowser.open((KOK / "docs" / "index.html").as_uri())
