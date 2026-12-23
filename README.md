# Borsa Puan

Scores Turkish stocks, large US stocks and Binance USDT coins out of 100 every day, and **publishes whether those scores held up**. It does not trade.

## What it does
- **Scoring:** 15 price and volume indicators, momentum, and a scikit-learn model
- **Honest track record:** the model scores each past day using only data available up to that day. Two separate questions are asked: did the ranking hold up, and did high scorers make money after costs and interest?
- **Permanent log:** each day's scores are written to `kayit/` and never changed afterwards
- **Site:** plain HTML, CSS and JavaScript with no framework; works on phones and in dark mode
- **Automation:** a GitHub Actions workflow runs the tests, refreshes the scores and publishes the site daily

## What I learned
Earlier versions traded automatically on paper. On US stocks, the momentum method appeared to earn 25.8% a year in the selection period, then lost 31.7% in a period it had never seen (January to December 2026), while buy and hold gained 10.4%. With $1,000 of capital, a $1.50 fee per order caused more than half of the loss. So the project dropped trading and became a tool that tests its own scores in public.

## Run it
```
pip install -r requirements.txt
python bot.py          # score everything and open the site
python -m pytest -q    # tests, no internet needed
```
Developed on Python 3.13. At least 4 GB of free memory is recommended.

## Structure
| Path | Purpose |
|---|---|
| `veri.py` | Data from Yahoo Finance and Binance |
| `model.py` | Indicators and walk-forward training |
| `puan.py` | Scores and track record |
| `bot.py` | Runs everything and writes `docs/veri` |
| `docs/` | The published site |
| `.github/workflows/site.yml` | Daily refresh and publishing |

Code comments are in Turkish.

## Limits
Failed and delisted companies are missing from the data, which makes past results look better than they were. News and earnings are not used.
