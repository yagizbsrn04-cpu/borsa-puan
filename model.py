"""Sıralama: momentum (güçlü olan güçlü kalır mı?) ve makine öğrenmesi puanları."""
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier

OZELLIKLER = ["g5", "g10", "g20", "g60", "g120", "ema20", "ema50", "ema100", "rsi", "atrp",
              "volorani", "hacim", "zirve", "mom", "vol"]
ADAYLAR = ["momentum", "yapay_zeka", "karma"]
UFUK = 10


def gostergeler(df: pd.DataFrame, pencereler) -> pd.DataFrame:
    """t satırı yalnızca t ve öncesindeki barları kullanır."""
    c, d = df["close"], pd.DataFrame(index=df.index)
    gunluk = np.log(c).diff()
    d["vol"] = gunluk.rolling(60).std()
    for n in (5, 10, 20, 60, 120):
        d[f"g{n}"] = np.log(c / c.shift(n))
    # Dalgalanmaya bölünür: sakin yükselen, çılgın sıçrayandan üstün sayılır.
    d["mom"] = sum(np.log(c / c.shift(n)) / np.sqrt(n) for n in pencereler) / len(pencereler) / d["vol"]
    o = c.shift()
    tr = pd.concat([df["high"] - df["low"], (df["high"] - o).abs(), (df["low"] - o).abs()], axis=1).max(axis=1)
    d["atr"] = tr.ewm(alpha=1 / 14, min_periods=14).mean()
    d["atrp"] = d["atr"] / c
    for n in (20, 50, 100):
        d[f"ema{n}"] = (c - c.ewm(span=n, min_periods=n).mean()) / d["atr"]
    art = c.diff().clip(lower=0).ewm(alpha=1 / 14, min_periods=14).mean()
    eks = (-c.diff().clip(upper=0)).ewm(alpha=1 / 14, min_periods=14).mean()
    d["rsi"] = art / (art + eks)
    d["volorani"] = gunluk.rolling(10).std() / d["vol"]
    lh = np.log1p(df["volume"] * c)
    d["hacim"] = lh.rolling(5).mean() - lh.rolling(60).mean()
    d["zirve"] = c / df["high"].rolling(120).max() - 1
    d["islem_tutari"] = (df["volume"] * c).rolling(30).median()
    d["gunluk"] = c.pct_change()
    # Yalnızca eğitim etiketi için: kararı izleyen açılıştan UFUK bar sonraki kapanışa.
    d["ileri"] = c.shift(-UFUK) / df["open"].shift(-1) - 1
    d["bitis"] = pd.Series(df.index, index=df.index).shift(-UFUK)
    d = d.replace([np.inf, -np.inf], np.nan)
    k = [x for x in d.columns if x != "bitis"]
    return d.astype(dict.fromkeys(k, "float32"))      # bellek: binlerce varlık var


def tablo(barlar: dict, p: dict, ayar: dict) -> pd.DataFrame:
    """Tüm varlıklar tek tabloda; her gün kendi içinde sıralanır (0..1)."""
    parca = []
    for s, df in barlar.items():
        d = gostergeler(df, p["momentum"])
        d["sembol"] = s
        parca.append(d)
    d = pd.concat(parca)
    d.index.name = "t"
    # Eşit ağırlıklı piyasa endeksi ortalamasının üstünde mi?
    endeks = (1 + d.groupby(level=0)["gunluk"].mean().clip(-0.5, 0.5).fillna(0)).cumprod()
    n = ayar["strateji"]["endeks_ortalama"]
    d["piyasa"] = (endeks > endeks.rolling(n, min_periods=n).mean()).reindex(d.index).to_numpy()
    d = d.dropna(subset=OZELLIKLER + ["atr", "islem_tutari"]).sort_index(kind="stable")
    if d.empty:
        raise ValueError("Yeterli geçmişi olan varlık yok")
    g = d.groupby(level=0)
    # O gün az işlem görenler ve neredeyse hiç oynamayanlar (sabit coin) elenir.
    d["uygun"] = (g["islem_tutari"].rank(pct=True) > 1 - p["likidite_dilimi"]) & (d["vol"] > 0.005)
    d["s_momentum"] = g["mom"].rank(pct=True)
    for k in OZELLIKLER:
        d["x_" + k] = g[k].rank(pct=True).astype("float32")
    # Etiket: o günün varlıklarının ortancasından iyi mi gitti?
    d["y"] = np.where(d["ileri"].isna(), np.nan, (d["ileri"] > g["ileri"].transform("median")).astype(float))
    return d


X = ["x_" + k for k in OZELLIKLER]


def egit(d: pd.DataFrame):
    e = d.dropna(subset=["y", "bitis"])
    if len(e) < 1000 or e["y"].nunique() < 2:
        raise ValueError(f"Eğitim için veri yetersiz ({len(e)} satır)")
    if len(e) > 400_000:
        e = e.sample(400_000, random_state=7)
    return HistGradientBoostingClassifier(max_iter=100, learning_rate=0.04, max_leaf_nodes=8, min_samples_leaf=300,
                                          l2_regularization=10.0, random_state=7).fit(e[X], e["y"])


def _karma(d):
    d["s_yapay_zeka"] = d["ham"].groupby(level=0).rank(pct=True)
    d["s_karma"] = (d["s_momentum"] + d["s_yapay_zeka"]) / 2
    return d


def puanla(m, d: pd.DataFrame) -> pd.DataFrame:
    d = d.copy()
    d["ham"] = m.predict_proba(d[X])[:, 1]
    return _karma(d)


def ileri_yuruyen(d: pd.DataFrame, ilk: int, adim: int = 120) -> pd.DataFrame:
    """Her dönem, yalnızca o güne dek sonucu belli olmuş verilerle eğitilen modelle puanlanır."""
    z = d.index.unique().sort_values()
    if len(z) < ilk + 300:
        raise ValueError(f"Geçmiş yetersiz: {len(z)} gün var, en az {ilk + 300} gerekli")
    cikti = []
    for i in range(ilk, len(z), adim):
        t = d[(d.index >= z[i]) & (d.index <= z[min(i + adim, len(z)) - 1])].copy()
        t["ham"] = egit(d[d["bitis"] < z[i]]).predict_proba(t[X])[:, 1]
        cikti.append(t)
    return _karma(pd.concat(cikti))
