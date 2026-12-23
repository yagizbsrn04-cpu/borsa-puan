"""Piyasa verisi. Emir gönderen hiçbir kod yoktur; hesap ya da API anahtarı istemez."""
import json
import os
import time
from pathlib import Path
import pandas as pd


class Onbellek:
    """İndirilen veriyi 4 saat saklar: aynı veriyle test hep aynı sonucu verir. Proje klasörünün dışında durur."""
    KLASOR = Path(os.getenv("LOCALAPPDATA") or Path.home() / ".cache") / "borsa_puan"

    def tum_barlar(self):
        k = self.KLASOR / self.ad
        k.mkdir(parents=True, exist_ok=True)
        isaret = k / "liste.json"
        if isaret.exists() and time.time() - isaret.stat().st_mtime < 4 * 3600:
            liste = json.loads(isaret.read_text(encoding="utf-8"))
            self.adlar = liste
            return {s: self._oku(k, s) for s in liste}
        adaylar = self.evren()
        print(f"  {self.ad}: {len(adaylar)} varlık bulundu, indiriliyor", flush=True)
        ham = self.coklu(adaylar, self.p["gecmis_bar"], yaz=True)
        son = max((b.index[-1] for b in ham.values() if len(b)), default=None)
        barlar, neden = {}, {"veri alınamadı": len(adaylar) - len(ham), "geçmişi 300 günden kısa": 0, "işlemi durmuş": 0, "verisi hatalı": 0}
        for s, b in ham.items():
            if len(b) < 300:
                neden["geçmişi 300 günden kısa"] += 1
            elif son - b.index[-1] > pd.Timedelta(days=10):
                neden["işlemi durmuş"] += 1
            elif (b[["open", "high", "low", "close"]] <= 0).any().any() or \
                    b["close"].pct_change().abs().max() > self.p.get("azami_sicrama", float("inf")):
                neden["verisi hatalı"] += 1
            else:
                barlar[s] = b
        print(f"  {self.ad}: {len(barlar)} varlık analiz edilecek. Atlanan: " + ", ".join(f"{a} {n}" for a, n in neden.items()), flush=True)
        if len(barlar) < 20 or neden["veri alınamadı"] > 0.4 * len(adaylar):
            raise ValueError(f"{self.ad}: verinin çoğu alınamadı. Veri kaynağı geçici olarak sınırlamış olabilir; bir saat sonra yeniden deneyin.")
        for s, b in barlar.items():
            b.to_csv(k / ("v_" + s.replace("/", "_") + ".csv"), float_format="%.10g")
        self.adlar = {s: getattr(self, "adlar", {}).get(s, "") for s in barlar}
        isaret.write_text(json.dumps(self.adlar, ensure_ascii=False), encoding="utf-8")
        return {s: self._oku(k, s) for s in barlar}

    @staticmethod
    def _oku(k, s):
        df = pd.read_csv(k / ("v_" + s.replace("/", "_") + ".csv"), index_col=0)
        df.index = pd.to_datetime(df.index, utc=True)
        return df


class BinanceVeri(Onbellek):
    ad = "binance"

    def __init__(self, p):
        import ccxt
        self.p = p
        # Veri her modda gerçek piyasadan gelir; anahtar gerekmez.
        self.x = ccxt.binance({"enableRateLimit": True, "options": {
            "defaultType": "spot", "fetchMarkets": {"types": ["spot"]}, "fetchCurrencies": False, "fetchMargins": False}})
        self.sure = self.x.parse_timeframe(p["periyot"]) * 1000

    def evren(self):
        """İşleme açık tüm USDT çiftleri (hacme göre sıralı)."""
        try:
            self.x.load_markets()
        except Exception:      # ana adrese ulaşılamıyorsa Binance'in yalnızca veri sunan adresi
            self.x.urls["api"]["public"] = "https://data-api.binance.vision/api/v3"
            self.x.load_markets()
        t = self.x.fetch_tickers()
        uygun = [m for m in self.x.markets.values()
                 if m.get("spot") and m.get("active") and m["quote"] == "USDT" and m["symbol"] in t
                 and m["base"].isascii() and m["base"].isalnum() and m["base"] not in self.p["haric"]]
        uygun.sort(key=lambda m: -(t[m["symbol"]].get("quoteVolume") or 0))
        return [m["symbol"] for m in uygun[:self.p["varlik_sayisi"] or None]]

    def coklu(self, semboller, adet, yaz=False):
        sonuc = {}
        for i, s in enumerate(semboller, 1):
            for deneme in range(2):
                try:
                    b = self.barlar(s, adet)
                    if len(b):
                        sonuc[s] = b
                    break
                except Exception:
                    time.sleep(1)
            if yaz and (i % 50 == 0 or i == len(semboller)):
                print(f"  {self.ad}: {i}/{len(semboller)}", flush=True)
        return sonuc

    def barlar(self, s, adet):
        simdi = int(time.time() * 1000)
        t, hepsi = simdi - (adet + 1) * self.sure, []
        while t < simdi:
            parca = self.x.fetch_ohlcv(s, self.p["periyot"], since=t, limit=1000)
            if not parca:
                break
            hepsi += parca
            if parca[-1][0] < t:
                break
            t = parca[-1][0] + self.sure
        df = pd.DataFrame(hepsi, columns=["t", "open", "high", "low", "close", "volume"]).drop_duplicates("t")
        df = df[df["t"] + self.sure <= simdi]  # kapanmamış bar kullanılmaz
        df.index = pd.to_datetime(df.pop("t"), unit="ms", utc=True)
        return df.tail(adet)


class YahooVeri(Onbellek):
    """Borsa İstanbul ve ABD hisseleri. Ücretsiz, günlük veri."""
    PARCA = 50

    def __init__(self, ad, p):
        import yfinance
        self.ad, self.p, self.yf = ad, p, yfinance

    def _simdi(self):
        return pd.Timestamp.now(tz=self.p["saat_dilimi"])

    def evren(self):
        """Borsadaki hisselerin güncel listesi, piyasa değerine göre büyükten küçüğe."""
        Q = self.yf.EquityQuery
        borsa = [Q("eq", ["exchange", b]) for b in self.p["borsalar"]]
        kosul = [Q("eq", ["region", self.p["bolge"]]), borsa[0] if len(borsa) == 1 else Q("or", borsa)]
        if self.p["asgari_piyasa_degeri"]:
            kosul.append(Q("gt", ["intradaymarketcap", self.p["asgari_piyasa_degeri"]]))
        sinir, liste, bas = self.p["varlik_sayisi"] or 10 ** 6, [], 0
        self.adlar = {}
        while len(liste) < sinir:
            r = self.yf.screen(Q("and", kosul), offset=bas, size=250, sortField="intradaymarketcap", sortAsc=False)
            q = r.get("quotes") or []
            liste += [x["symbol"] for x in q if x.get("quoteType", "EQUITY") == "EQUITY"]
            self.adlar.update({x["symbol"]: x.get("shortName") or x.get("longName") or "" for x in q})
            bas += len(q)
            if not q or bas >= r.get("total", 0):
                break
            time.sleep(0.5)
        return list(dict.fromkeys(liste))[:sinir]

    def _duzenle(self, df, adet):
        df = df.rename(columns=str.lower)[["open", "high", "low", "close", "volume"]].dropna()
        n = self._simdi()
        if n.hour * 60 + n.minute < self.p["seans"][1] + 40:     # bugünün barı henüz kesinleşmedi
            df = df[df.index.date < n.date()]
        df = df[df["volume"] > 0].tail(adet)
        df.index = pd.to_datetime([str(x) for x in df.index.date], utc=True)
        return df[~df.index.duplicated(keep="last")]

    def coklu(self, semboller, adet, yaz=False):
        sonuc = {}
        bas = (self._simdi() - pd.Timedelta(days=int(adet * 1.5) + 15)).strftime("%Y-%m-%d")
        for tur in range(2):       # ikinci tur yalnızca alınamayanlar için
            kalan = [s for s in semboller if s not in sonuc]
            if tur and kalan:
                time.sleep(20)
            for i in range(0, len(kalan), self.PARCA):
                grup = kalan[i:i + self.PARCA]
                try:
                    d = self.yf.download(grup, start=bas, interval="1d", auto_adjust=True, group_by="ticker",
                                         progress=False, threads=8, timeout=30)
                except Exception as h:
                    print(f"  {self.ad}: bir grup alınamadı ({type(h).__name__})")
                    continue
                for s in grup:
                    if d is not None and len(d) and s in d.columns.get_level_values(0):
                        b = self._duzenle(d[s], adet)
                        if len(b):
                            sonuc[s] = b
                if yaz:
                    print(f"  {self.ad}: {len(sonuc)}/{len(semboller)}", flush=True)
                time.sleep(1)
        return sonuc

    def barlar(self, s, adet):
        return self.coklu([s], adet).get(s, pd.DataFrame(columns=["open", "high", "low", "close", "volume"]))
