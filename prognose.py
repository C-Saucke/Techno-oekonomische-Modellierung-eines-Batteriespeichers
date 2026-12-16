import duckdb
import pandas as pd
from datetime import timedelta
from model import solve_day
from params import load_config


p = load_config()
k = p["k_deg"]  # Alterungskosten in €/MWh, siehe params.py

ZEIGE_TEST = False

# Preise laden
con = duckdb.connect("data/bess.duckdb", read_only=True)
df = con.sql("SELECT ts_utc, price_eur_mwh FROM prices_da ORDER BY ts_utc").df()
con.close()

# Datum und Uhrzeit in deutscher Zeitzone
zeit = df["ts_utc"].dt.tz_convert("Europe/Berlin")
df["tag"] = zeit.dt.date
df["uhrzeit"] = zeit.dt.strftime("%H:%M")

# Jeden Tag einzeln nachschlagbar machen: tage[datum] -> Tabelle dieses Tages
tage = {tag: gruppe for tag, gruppe in df.groupby("tag")}
print(len(tage), "Tage geladen")

def naive_prognose(heute, vergleichstag):
    """Preise des Vergleichstags nach Uhrzeit auf den Liefertag legen."""
    ref = vergleichstag.groupby("uhrzeit")["price_eur_mwh"].mean()   # ein Preis je Uhrzeit
    prognose = heute["uhrzeit"].map(ref)                              # nach Uhrzeit nachschlagen
    return prognose.ffill().bfill().tolist()                          # Lücken (Zeitumstellung) füllen

 # Test für einen Tag
if ZEIGE_TEST == True:
    tag = pd.Timestamp("2024-06-15").date()
    heute = tage[tag]
    prognose_d1 = naive_prognose(heute, tage[tag - timedelta(days=1)])
    prognose_d7 = naive_prognose(heute, tage[tag - timedelta(days=7)])

    print("Viertelstunden:", len(heute), len(prognose_d1), len(prognose_d7))
    print("echt:", heute["price_eur_mwh"].tolist()[:4])
    print("D-1: ", prognose_d1[:4])
    print("D-7: ", prognose_d7[:4])

    # Test der Zeitumstellung: Prognose muss so lang sein wie der Liefertag
    for tag in ["2025-03-30", "2025-03-31", "2025-10-26", "2025-10-27"]:
        tag = pd.Timestamp(tag).date()
        heute = tage[tag]
        prognose = naive_prognose(heute, tage[tag - timedelta(days=1)])
        print(tag, "Liefertag:", len(heute), "Prognose:", len(prognose))

# Backtest
liefertage = list(tage)[7:]                               # ab dem 8. Tag, damit es D-7 gibt
# liefertage = [pd.Timestamp("2024-06-15").date()]        # zum Testen: nur ein Tag

ergebnisse = []
for tag in liefertage:
    heute = tage[tag]
    echt = heute["price_eur_mwh"].tolist()               # die echten Preise des Liefertags

    for name, abstand in [("D-1", 1), ("D-7", 7)]:
        # 1. planen mit der Prognose
        prognose = naive_prognose(heute, tage[tag - timedelta(days=abstand)])
        try:
            result = solve_day(prognose, p)
        except RuntimeError:
            print("Keine Lösung am", tag, name)
            continue

        # 2. abrechnen mit den echten Preisen (NICHT result["profit"], das ist der erwartete Gewinn)
        erloes = sum(preis * 0.25 * (d - c)
                     for preis, c, d in zip(echt, result["charge"], result["discharge"]))
        entladen = sum(result["discharge"]) * 0.25

        ergebnisse.append({
            "tag": tag,
            "prognose": name,
            "erloes": erloes,
            "entladen_mwh": entladen,
            "gewinn": erloes - k * entladen,
            "mae": (pd.Series(prognose) - pd.Series(echt)).abs().mean(),          # mittlerer Fehler in €/MWh
            "rho": pd.Series(prognose).rank().corr(pd.Series(echt).rank()),     # stimmt die Reihenfolge?
        })

ergebnis = pd.DataFrame(ergebnisse)
print(ergebnis.head(4), len(ergebnis))
ergebnis.to_csv("data/prognose_naiv_2023-2026.csv", index=False)