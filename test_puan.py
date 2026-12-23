"""Çalıştırma: python -m pytest -q   (internet gerekmez)"""
from pathlib import Path
import numpy as np
import pandas as pd
import pytest
import yaml
import model as md
import puan

AYAR = yaml.safe_load((Path(__file__).parent / "ayarlar.yaml").read_text(encoding="utf-8"))
P = AYAR["piyasalar"]["binance"]


def evren(adet, n, tohum, guc=0.0):
    """guc=0: rastgele fiyatlar. >0: varlıkların kalıcı güçlü/zayıf dönemleri var."""
    r = np.random.default_rng(tohum)
    piyasa, out = r.normal(0.0003, 0.01, n), {}
    for i in range(adet):
        x, e = np.zeros(n), r.normal(0, 1, n)
        for k in range(1, n):
            x[k] = 0.985 * x[k - 1] + 0.1726 * e[k]
        c = 100 * np.exp(np.cumsum(piyasa + guc * 0.02 * x + r.normal(0, 0.02, n)))
        o = np.r_[100, c[:-1]]
        f = np.abs(r.normal(0, 0.006, (2, n)))
        out[f"S{i:03d}"] = pd.DataFrame(dict(open=o, high=np.maximum(o, c) * (1 + f[0]), low=np.minimum(o, c) * (1 - f[1]), close=c,
            volume=r.lognormal(10 + i % 5, .5, n)), index=pd.date_range("2021-01-01", periods=n, freq="D", tz="UTC"))
    return out


def test_gostergeler_gelecegi_gormez():
    b = evren(5, 700, 1)
    k = ["sembol", "piyasa", "uygun", "s_momentum", "atr"] + md.X
    tam, kesik = md.tablo(b, P, AYAR)[k], md.tablo({s: d.iloc[:600] for s, d in b.items()}, P, AYAR)[k]
    pd.testing.assert_frame_equal(tam[tam.index <= kesik.index[-1]], kesik)


@pytest.mark.parametrize("guc,karar", [(0.0, "No"), (0.5, "Yes")])
def test_karne_durust(guc, karar):
    """Rastgele fiyatlarda Hayır, gerçek örüntüde Evet demeli."""
    s = puan.degerlendir(evren(60, 1500, 5, guc), P, AYAR)
    assert s["karne"]["siralama"] == s["karne"]["kazanc"] == karar
    p = [x["puan"] for x in s["liste"]]
    assert len(p) == 60 and p == sorted(p, reverse=True) and 0 <= min(p) and max(p) <= 100


def test_zayif_piyasada_yukselis_denmez():
    g = pd.DatetimeIndex(["2026-01-01"] * 10, tz="UTC")
    d = pd.DataFrame(dict(s_karma=np.arange(10) / 10, piyasa=False), index=g)
    assert puan.YUKARI not in set(puan.puan_ver(d, AYAR)["yon"])
    assert puan.YUKARI in set(puan.puan_ver(d.assign(piyasa=True), AYAR)["yon"])


def test_siralama_tutsa_da_kayip_kazanc_sayilmaz():
    """Herkesin düştüğü piyasada daha az düşeni seçmek kazandırmak değildir."""
    r, n = np.random.default_rng(1), 40
    g = pd.date_range("2024-01-01", periods=600, tz="UTC").repeat(n)
    s = np.tile(np.linspace(0, 1, n), 600)
    d = pd.DataFrame(dict(s_karma=s, piyasa=True, ileri=-0.06 + 0.04 * s + r.normal(0, 0.05, len(s))), index=g)
    k = puan.karne(puan.puan_ver(d, AYAR), P)
    assert (k["siralama"], k["kazanc"]) == ("Yes", "No")


def test_canli_kayit_degismez_ve_olculur(tmp_path):
    b, f = evren(3, 400, 2), tmp_path / "k" / "t.csv"
    gun = b["S000"].index[-md.UFUK - 1]
    s = dict(gun=gun, liste=[dict(sembol="S000", puan=90, yon=puan.YUKARI)])
    puan.kaydet(f, s)
    puan.kaydet(f, {**s, "liste": [dict(sembol="S000", puan=5, yon=puan.ASAGI)]})
    assert pd.read_csv(f)["puan"].tolist() == [90]
    k = puan.canli_karne(f, b)
    bek = b["S000"]["close"].iloc[-1] / b["S000"]["open"].iloc[-md.UFUK] - 1
    assert k[1]["grup"] == puan.YUKARI and k[1]["ortalama"] == pytest.approx(bek)
