# Techno-economic modelling of a battery storage system in the German power market

**Deutsche Fassung:** [readme.md](readme.md)

**Question:** How much does a 1 MW / 2 MWh battery earn in German day-ahead trading if it bids using forecasts only and prices in its own degradation?

**Result:** With the best forecast (gradient boosting with weather forecasts), the battery earns around 63,700 € per MW after degradation costs in 2025 and around 86,500 € in 2026 (annualised). That is 86 % and 84 % of what perfect foresight would allow; simple forecasts based on the previous day or week reach 73 to 82 %. Only the weather forecast gives a clear advantage over simple forecasts: around 3,000 € per MW more in 2025 and around 2,000 € in 2026 than the best strategy without weather. A gradient boosting model without weather is more accurate than the simple forecasts but does not earn systematically more.

![Capture rate of all strategies](abbildungen/prognose_quote_strategien.png)

Charts are labelled in German.

## Results

Profit after degradation costs in € per MW and year, capture rate in brackets (share of the profit under perfect foresight):

| Year | Perfect foresight | Naive D-1 | Naive D-7 | GBM without weather | GBM with weather |
| --- | --- | --- | --- | --- | --- |
| 2023 | 51,192 | 37,241 (72.7 %) | 39,581 (77.3 %) | – | – |
| 2024 | 61,775 | 46,599 (75.4 %) | 48,742 (78.9 %) | 48,194 (78.0 %) | – |
| 2025 | 74,329 | 58,443 (78.6 %) | 59,949 (80.7 %) | 60,664 (81.6 %) | 63,660 (85.6 %) |
| 2026* | 103,120 | 84,439 (81.9 %) | 83,495 (81.0 %) | 83,605 (81.1 %) | 86,468 (83.9 %) |

Profit = day-ahead revenue minus degradation costs, i.e. a contribution margin before grid fees, operation and maintenance, trading costs and investment. Comparison period 08.01.2023–31.10.2026. *2026: January to October, scaled to 365 days; as November and December are missing, the scaling may be seasonally biased. Naive D-1 / D-7: price at the same time of day on the previous day or one week earlier. GBM: gradient boosting (gradient boosting machine), tested from 2024 without weather and from 2025 with weather.

### More accurate does not mean more profitable

Mean absolute error (MAE, €/MWh) / rank correlation ρ (Spearman, computed per day and averaged):

| Year | D-1 | D-7 | GBM without weather | GBM with weather |
| --- | --- | --- | --- | --- |
| 2023 | 26.7 / 0.71 | 32.8 / 0.76 | – | – |
| 2024 | 27.8 / 0.72 | 32.8 / 0.76 | 23.3 / 0.77 | – |
| 2025 | 26.1 / 0.77 | 33.0 / 0.78 | 22.9 / 0.83 | 17.5 / 0.88 |
| 2026* | 33.2 / 0.81 | 42.6 / 0.82 | 30.6 / 0.84 | 25.3 / 0.88 |

- **D-1 vs. D-7:** D-1 has the smaller error but earns less in 2023–2025. On Mondays (forecast from Sunday) D-1 reaches only 57.5 % of the possible profit, on Saturdays (from Friday) 70.4 %.
- **Gradient boosting without weather** has the smallest error and the best rank correlation of the strategies without weather in every year. It only earns more than the best naive forecast in 2025 (+715 €) and less in 2024 (−548 €) and 2026 (−834 €), and it is better on about half of the days. So there is no systematic advantage. A plausible explanation: the model is trained for a small average error and smooths out price peaks. For a two-hour battery, however, the few cheapest and most expensive quarter-hours of the day matter most, and neither MAE nor ρ measures them.
- **Gradient boosting with weather** earns around 3,000 € per MW more in 2025 and around 2,000 € more in 2026 than the best strategy without weather, and in 2026 with the fewest full cycles of all strategies (574). The added value lies in the information about wind and sun. It is supported by 22 test months.

![Forecast error vs. capture rate](abbildungen/prognose_fehler_gegen_quote.png)

### Degradation and warranty

The model plans with different degradation costs k; every run is evaluated with the actual cost of 15.04 €/MWh (perfect foresight):

| Planned k in €/MWh | Full cycles per year | Profit after actual degradation costs |
| --- | --- | --- |
| 0 | 863 | 65,605 € |
| 15.04 (datasheet) | 578 | 71,211 € |
| 60 | 267 | 59,454 € |

- Planning with the actual cost gives the highest profit. The optimum is flat: between k = 10 and k = 20 the profit differs by less than 0.5 %.
- The battery then runs around 560–620 full cycles per year, more than twice what the warranty allows (4,000 cycles in 15 years ≈ 267 per year). Staying within the warranty budget costs around 11,800 € per MW and year (17 %).

![Sensitivity to degradation costs](abbildungen/sensitivitaet_alterung.png)

### Further findings

- Daily profit depends almost entirely on the daily price spread (correlation 0.96); the best 10 % of days bring 27 % of the profit.
- Example day Monday, 23.02.2026: the D-1 forecast (Sunday) expects no morning peak, so the battery charges at high prices in the morning and is still full at midday when the price drops close to zero. Profit: D-1 0 €, gradient boosting with weather 176 €, perfect foresight 219 € ([chart](abbildungen/prognose_beispieltag.png)).

### Plausibility check against Modo Energy

Modo Energy publishes a simulated benchmark for German two-hour batteries (ME vBESS DE). It also assumes perfect foresight, but co-optimises day-ahead, intraday, FCR and aFRR, assumes 88 % round-trip efficiency and at most 1.5 cycles per day, deducts no degradation and multiplies the result by a calibration factor of 0.8. Only the order of magnitude is therefore comparable (€ per MW and year, monthly values annualised):

| Month | This project: day-ahead, perfect foresight, revenue before degradation | Modo: total | Modo: of which day-ahead |
| --- | --- | --- | --- |
| October 2026 | 127,000 | 149,000 | 47,000 |
| October 2025 | 109,000 | 294,000 | – |

This project's day-ahead revenue is below Modo's total revenue, as expected, because intraday and balancing services are missing. It is above Modo's day-ahead share, which matches the direction of the differences: in Modo's benchmark the battery reserves capacity for balancing services, trades at most 1.5 cycles per day instead of around 2 in these months here, and uses a lower efficiency and the calibration factor. This is not an exact match.

Sources: Modo Energy, [German BESS revenues fell to €149k/MW/yr in October 2026](https://modoenergy.com/research/en/germany-bess-benchmark-report-revenues-wind-autumn-drop-ancillary-saturation) (05.11.2026); [ME vBESS DE methodology](https://modoenergy.com/benchmarking/methodology/germany) (accessed 29.12.2026).

## Project status and next steps

- [x] Step 1: Load, check and store data in DuckDB
- [x] Step 2: Battery parameters and degradation costs
- [x] Step 3: Optimisation model (MILP)
- [x] Step 4: Automated model tests
- [x] Step 5: Backtest with perfect foresight
- [x] Step 6: Sensitivity to degradation costs
- [x] Step 7: Price forecasts and rolling backtest (naive forecasts, gradient boosting with and without weather, data leakage tests)
- [ ] Step 8: Balancing services (FCR, aFRR) co-optimised with day-ahead trading
- [x] Step 9: Plausibility check (comparison with Modo Energy)
- [x] Step 10: Documentation and reproducibility (`requirements.txt`, README)

**Next steps:**

1. **Balancing services (step 8):** co-optimise FCR and aFRR with day-ahead trading, with a three-stage forecast backtest following the auction sequence (FCR, aFRR, day-ahead). This would fully answer the original question, which covers balancing services as well as day-ahead trading.
2. **Investment appraisal:** net present value and return over 15 years based on the forecast-based profits.
3. **Stricter data leakage test:** build the features once with all data and once with data cut off at 12:00 on the day before delivery, and compare.

## Method

- Mixed-integer linear program (MILP) in Pyomo, solved with HiGHS. Per quarter-hour: charging, discharging, state of charge and a switch that prevents charging and discharging at the same time. Objective: day-ahead revenue minus degradation costs. Each delivery day is optimised separately, starting and ending at 50 % state of charge.
- Battery: Tesla Megapack 2 XL, 2 hours (datasheet rev. 1.5.1, 10.02.2023), scaled to 1 MW / 2 MWh; 92 % round-trip efficiency at the grid connection, 100 % depth of discharge, 15-year warranty. All values with sources in `config.yaml`.
- Degradation cost k = pack price ÷ cycle life = 70 $/kWh (BNEF, 09.12.2025) ÷ 1.1637 $/€ ÷ 4,000 cycles = 15.04 € per discharged MWh (range 12.03–20.05 €/MWh for 3,000–5,000 cycles).
- Rolling backtest: plan the schedule with the forecast, then settle it at actual prices. For delivery day D only information published by 12:00 on the previous day (gate closure) is used.
- Gradient boosting (`HistGradientBoostingRegressor`, scikit-learn, default settings). Features: hour, quarter-hour, weekday, month, public holiday, price at the same time on the previous day and one week earlier, load forecast; with weather additionally wind, global radiation and temperature as 48-hour-ahead forecasts. Rolling training: for each test month the model learns from all earlier months.
- Tests (`pytest`): six model tests with known solutions and random prices (energy balance, state of charge within limits, throughput does not rise with degradation costs) and four data leakage tests (no forecast schedule earns more than perfect foresight on any day, previous-day price checked against the database, only 48-hour weather forecasts, no residual load among the features).
- Parts of the data analysis and the data cleaning were carried out using Claude Code.

## Data

| Dataset | Source | Period | Retrieved | Licence |
| --- | --- | --- | --- | --- |
| Day-ahead prices DE-LU | [Energy-Charts API (Fraunhofer ISE)](https://api.energy-charts.info/price) | 01.01.2023 – 31.10.2026 | 25.11.2026 | CC BY 4.0, Bundesnetzagentur \| SMARD.de |
| Actual electricity consumption | [SMARD download centre](https://www.smard.de/home/downloadcenter/download-marktdaten/), quarter-hourly | 01.01.2023 – 23.11.2026 | 25.11.2026 | CC BY 4.0, Bundesnetzagentur \| SMARD.de |
| Forecast electricity consumption | [SMARD download centre](https://www.smard.de/home/downloadcenter/download-marktdaten/), market area DE/LU, quarter-hourly | 01.01.2023 – 16.12.2026 | 16.12.2026 | CC BY 4.0, Bundesnetzagentur \| SMARD.de |
| Weather forecasts | [Open-Meteo Previous Runs API](https://open-meteo.com/en/docs/previous-runs-api), 6 locations, `_previous_day2`, hourly | 01.01.2024 – 31.10.2026 | 16.12.2026 | CC BY 4.0, Weather data by [Open-Meteo.com](https://open-meteo.com/) |
| Public holidays | Python package [holidays](https://pypi.org/project/holidays/), nationwide only | 2023–2026 | – | MIT |

- All timestamps in UTC; hourly prices until 30.09.2025 split into four equal quarter-hours. Checks: no duplicates, every day has 92, 96 or 100 quarter-hours.
- Load forecast: SMARD has no values for 13.03.2023 and 31.08.2023, and 4 quarter-hours are missing on each of the clock-change days 29.10.2023 and 27.10.2024; the gaps are left empty.
- Weather: complete from 20.01.2024 (radiation, temperature) and 17.02.2024 (wind). Wind as the mean of the 4 northern locations, radiation and temperature as the mean of all 6. Radiation is an average over the preceding hour and is therefore assigned with a one-hour shift.
- SMARD's forecast residual load is not used: it contains the TSOs' wind and solar forecast, which only has to be published by 18:00 on the previous day, i.e. after gate closure.

## Assumptions and limitations

- Price taker: the battery does not affect the market price. The schedule is executed as a price-independent bid.
- Each day separately, starting and ending at 50 % state of charge; a real operator plans across midnight.
- Cyclic degradation only, linear in throughput. The cycle life comes from a secondary source on the successor model Megapack 3 and is therefore treated as a range. Pack price as global average (BNEF 2025).
- Hourly products before 01.10.2025 modelled as four equal quarter-hour prices.
- Annual values = daily mean × 365; 2026 covers January to October only.
- Gradient boosting with default settings; weather at 6 locations only roughly represents weather in Germany; nationwide public holidays only.
- If a forecast gives several schedules the same expected profit, the solver picks one of them; this changes the annual values by less than 0.1 %.
- The data leakage tests check known rules and a necessary condition; they do not prove that there is no leakage.

## How to run

```bash
python3.15 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest test_model.py          # model tests, run without data
```

Download the raw data (see Data) into `datasets/`, then in this order:

1. `python wetter_download.py` (internet required, a few minutes) and `python data.py`
2. Perfect foresight: `python rueckrechnung.py`, then `python rueckrechnung_auswertung.py`
3. Sensitivity: `python sensitivitaet.py` (about one hour), then `python sensitivitaet_auswertung.py`
4. Naive forecasts: `python prognose.py`
5. Gradient boosting: `python merkmale.py`, then `python prognose_gbm.py`
6. Comparison of all strategies: `python prognose_auswertung.py`
7. All tests including data leakage: `pytest`

## Project structure

| File | Content |
| --- | --- |
| `config.yaml`, `params.py` | Battery parameters with sources, derived values |
| `data.py`, `wetter_download.py` | Load, check and store raw data in DuckDB |
| `model.py` | Optimisation model for one day |
| `rueckrechnung.py`, `rueckrechnung_auswertung.py` | Perfect foresight for all days, annual values, charts |
| `sensitivitaet.py`, `sensitivitaet_auswertung.py` | Sensitivity to degradation costs |
| `prognose.py` | Rolling backtest with naive forecasts |
| `merkmale.py`, `prognose_gbm.py` | Features, gradient boosting and backtest |
| `prognose_auswertung.py` | Comparison of all strategies and charts |
| `test_model.py`, `test_features.py` | Model tests and data leakage tests |
| `requirements.txt` | Packages with pinned versions |
| `abbildungen/` | All charts |

File names and code comments are in German.
