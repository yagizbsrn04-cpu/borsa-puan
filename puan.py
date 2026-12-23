"""100 üzerinden puan ve karne.

Puan, o günkü tüm varlıklar arasındaki göreli sıradır (momentum + yapay zekâ). Olasılık DEĞİLDİR:
80 puan "%80 ihtimalle yükselir" demek değil, "bugünkü varlıkların çoğundan daha güçlü görünüyor" demektir.
"""
import numpy as np
import pandas as pd
import model as md

YUKARI, ASAGI, BELIRSIZ = "Strong", "Weak", "Neutral"
ESKI = {"Yükseliş beklentisi": YUKARI, "Düşüş beklentisi": ASAGI, "Kararsız": BELIRSIZ,
        "Güçlü": YUKARI, "Zayıf": ASAGI, "Nötr": BELIRSIZ}   # önceki sürümün kayıtları


def puan_ver(d: pd.DataFrame, ayar) -> pd.DataFrame:
    a = ayar["puan"]
    d = d.copy()
    d["puan"] = 100 * d.groupby(level=0)["s_karma"].rank(pct=True)
    d.loc[~d["piyasa"].astype(bool), "puan"] *= a["zayif_piyasa_carpani"]
    d["yon"] = np.select([d["puan"] >= a["yukselis"], d["puan"] <= a["dusus"]], [YUKARI, ASAGI], BELIRSIZ)
    return d


def _guc(x: pd.DataFrame) -> tuple[float, float]:
    """Puan sırası ile sonraki getiri sırasının uyumu. Çakışmayan dönemler alınır ki kanıt şişmesin."""
    gunler = x.index.unique().sort_values()[::md.UFUK + 1]
    ic = []
    for t in gunler:
        g = x.loc[[t]]
        if len(g) >= 20:
            ic.append(np.corrcoef(g["s_karma"].rank(), g["ileri"].rank())[0, 1])
    ic = np.array(ic)
    if len(ic) < 5 or ic.std(ddof=1) == 0:
        return 0.0, 0.0
    return float(ic.mean()), float(ic.mean() / ic.std(ddof=1) * np.sqrt(len(ic)))


def karne(d: pd.DataFrame, p: dict) -> dict:
    """Geçmişte, sonucu görmeden verilmiş puanlar tuttu mu?"""
    x = d.dropna(subset=["ileri"])
    z = x.index.unique().sort_values()
    son = x[x.index >= z[int(len(z) * 0.7)]]
    ort, t = _guc(x)
    ort_son, t_son = _guc(son)
    siralama = "Yes" if t >= 3 and t_son >= 1.5 else "Unclear" if t >= 2 and ort_son > 0 else "No"
    satir = []
    for ad, g in [("All assets", son)] + [(y, son[son["yon"] == y]) for y in (YUKARI, BELIRSIZ, ASAGI)]:
        if len(g):
            satir.append(dict(grup=ad, adet=len(g), yukselen=float((g["ileri"] > 0).mean()),
                              ortalama=float(g["ileri"].clip(-0.9, 3).mean()), ortanca=float(g["ileri"].median())))
    # Sıralamanın tutması yetmez: yüksek puanlılar masraf ve faizden sonra da kazandırmış mı?
    esik = p["masraf"] + (1 + p["yillik_faiz"]) ** (md.UFUK / p["yil_gunu"]) - 1
    g = {x["grup"]: x["ortalama"] for x in satir}
    kazanc = "Yes" if g.get(YUKARI, -1) > max(esik, g["All assets"]) else "No"
    if siralama == "No":
        kazanc = "No"
    return dict(siralama=siralama, kazanc=kazanc, esik=esik, t=t, t_son=t_son, satir=satir,
                donem=(str(son.index.min().date()), str(son.index.max().date())))


def neden(r) -> str:
    n = [("above" if r["ema100"] > 0 else "below") + " its 100-day average",
         ("rising" if r["mom"] > 0 else "falling") + " over recent months"]
    if r["rsi"] > 0.7:
        n.append("sharp short-term rise")
    elif r["rsi"] < 0.3:
        n.append("sharp short-term drop")
    if r["zirve"] > -0.03:
        n.append("close to its 120-day high")
    if r["volorani"] > 1.6:
        n.append("swings have grown")
    return ", ".join(n)


def degerlendir(barlar: dict, p: dict, ayar: dict) -> dict:
    t = md.tablo(barlar, p, ayar)
    k = karne(puan_ver(md.ileri_yuruyen(t, p["ilk_egitim"]), ayar), p)
    # Son gün: varlıkların çoğunun verisinin geldiği en yeni tarih
    adet = t.groupby(level=0).size().tail(10)
    gun = adet[adet >= 0.6 * adet.max()].index[-1]
    bugun = puan_ver(md.puanla(md.egit(t[t.index <= gun]), t[t.index == gun]), ayar)
    liste = []
    for r in bugun.sort_values("puan", ascending=False).to_dict("records"):
        s = r["sembol"]
        c = barlar[s].loc[:gun, "close"].tail(40).to_numpy()
        cizgi = np.round((c - c.min()) / ((c.max() - c.min()) or 1) * 99).astype(int).tolist()
        liste.append(dict(sembol=s, puan=round(r["puan"], 1), yon=r["yon"], cizgi=cizgi,
                          ay=float(np.expm1(r["g20"])), neden=neden(r), uyari="" if r["uygun"] else "Thinly traded"))
    return dict(gun=gun, piyasa=bool(bugun["piyasa"].iloc[0]), liste=liste, karne=k)


def kaydet(dosya, sonuc):
    """Bugünkü tahminleri saklar; sonradan değiştirilmez. Asıl karne budur."""
    gun = str(sonuc["gun"].date())
    eski = pd.read_csv(dosya) if dosya.exists() else pd.DataFrame(columns=["gun", "sembol", "puan", "yon"])
    if gun in set(eski["gun"]):
        return
    yeni = pd.DataFrame([dict(gun=gun, sembol=x["sembol"], puan=x["puan"], yon=x["yon"]) for x in sonuc["liste"]])
    dosya.parent.mkdir(exist_ok=True)
    (pd.concat([eski, yeni]) if len(eski) else yeni).to_csv(dosya, index=False)


def canli_karne(dosya, barlar) -> list[dict]:
    """Bu bilgisayarda verilmiş tahminlerden süresi dolanlar."""
    if not dosya.exists():
        return []
    k = pd.read_csv(dosya)
    ileri = []
    for s, g in k.groupby("sembol"):
        if s not in barlar:
            continue
        b = barlar[s]
        yer = {str(t.date()): i for i, t in enumerate(b.index)}
        for r in g.itertuples():
            yon = ESKI.get(r.yon, r.yon)
            i = yer.get(r.gun)
            if i is not None and i + md.UFUK < len(b):
                ileri.append((yon, b["close"].iloc[i + md.UFUK] / b["open"].iloc[i + 1] - 1))
    if not ileri:
        return []
    x = pd.DataFrame(ileri, columns=["yon", "ileri"])
    return [dict(grup=ad, adet=len(g), yukselen=float((g["ileri"] > 0).mean()), ortalama=float(g["ileri"].mean()),
                 ortanca=float(g["ileri"].median()))
            for ad, g in [("All assets", x)] + [(y, x[x["yon"] == y]) for y in (YUKARI, BELIRSIZ, ASAGI)] if len(g)]
