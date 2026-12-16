import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from model import solve_day
from params import load_config

p = load_config()
k = p["k_deg"]

df = pd.read_csv("data/merkmale.csv", parse_dates=["ts_utc"])
df["monat_lfd"] = pd.to_datetime(df["tag"]).dt.to_period("M")   # laufender Monat, z. B. 2025-06

OHNE_WETTER = ["stunde", "viertel", "wochentag", "monat", "feiertag", "preis_d1", "preis_d7", "last_prognose"]
MIT_WETTER = OHNE_WETTER + ["wind_nord", "ghi", "temp"]                                 # die drei Wetterspalten

ergebnisse = []
for name, merkmale, start in [("ohne Wetter", OHNE_WETTER, "2024-01"), ("mit Wetter", MIT_WETTER, "2025-01")]:
    for m in pd.period_range(start, "2026-10", freq="M"):
        print(name, m)
        train = df[df["monat_lfd"] < m]                        # alles VOR dem Testmonat
        test = df[df["monat_lfd"] == m]                         # nur der Testmonat

        modell = HistGradientBoostingRegressor(random_state=0)
        modell.fit(train[merkmale], train["price_eur_mwh"])                  # lernen: Merkmale -> echter Preis
        vorhersage = modell.predict(test[merkmale])

        ergebnisse.append(pd.DataFrame({
            "ts_utc": test["ts_utc"],
            "tag": test["tag"],
            "variante": name,
            "prognose": vorhersage,
            "echt": test["price_eur_mwh"],
        }))

gbm = pd.concat(ergebnisse)
gbm.to_csv("data/prognose_gbm.csv", index=False)

# Auswertung
print(gbm.head(3))
gbm["jahr"] = pd.to_datetime(gbm["tag"]).dt.year
gbm["fehler"] = (gbm["prognose"] - gbm["echt"]).abs()
mittel_fehler = gbm.groupby(["variante","jahr"])["fehler"].mean()
print(mittel_fehler.round(2))

# Backtest mit GBM Prognose: planen mit der Prognose, abrechnen mit den echten Preisen
ergebnissebt = []
for (variante, tag), gruppe in gbm.groupby(["variante", "tag"]):
    echt = gruppe["echt"].tolist()          # die echten Preise des Liefertags
    prognose = gruppe["prognose"].tolist()  # die GBM-Prognose des Liefertags

    # 1. planen mit der Prognose
    try:
        result = solve_day(prognose, p)
    except RuntimeError:
        print("Keine Lösung am", tag, variante)
        continue

    # 2. abrechnen mit den echten Preisen
    erloes = sum(preis * 0.25 * (d - c)
                 for preis, c, d in zip(echt, result["charge"], result["discharge"]))
    entladen = sum(result["discharge"]) * 0.25

    ergebnissebt.append({
        "tag": tag,
        "prognose": "GBM " + variante,
        "erloes": erloes,
        "entladen_mwh": entladen,
        "gewinn": erloes - k * entladen,
    })

gbm_backtest = pd.DataFrame(ergebnissebt)
print(gbm_backtest, len(gbm_backtest))
gbm_backtest.to_csv("data/prognose_gbm_backtest.csv", index=False)
