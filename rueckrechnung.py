import duckdb
from model import solve_day
from params import load_config
import pandas as pd

p = load_config()

ZEIGE_TABELLEN = False   # True: Tabellen der Datenbank anzeigen
ZEIGE_EIN_TAG = False    # True: Fahrplan für den 15.06.2024 rechnen
con = duckdb.connect("data/bess.duckdb", read_only=True)

#Tabellen ansehen
if ZEIGE_TABELLEN:
    print(con.sql("Show tables"))

    for table in ["prices_da", "load_actual", "sources"]:
        print(table)
        print(con.sql(f"SELECT * FROM {table} LIMIT 2"))

#einen Tag
if ZEIGE_EIN_TAG:
    print("----------EIN TAG----------")
    df = con.sql("""
        SELECT ts_utc, price_eur_mwh
        FROM prices_da
        WHERE CAST(ts_utc AT TIME ZONE 'Europe/Berlin' AS DATE) = DATE '2024-06-15'
        ORDER BY ts_utc
    """).df()
    print(df.head(2), len(df))

    prices = df["price_eur_mwh"].tolist()
    result = solve_day(prices, p)

    df["laden_mw"] = result["charge"]
    df["entladen_mw"] = result["discharge"]
    df["ladezustand_mwh"] = result["energy"]
    df["zeit"] = df["ts_utc"].dt.tz_convert("Europe/Berlin").dt.strftime("%H:%M")   #deutsche Uhrzeit

    print(df.head(0), len(df))

    geladen = df["laden_mw"].sum() * 0.25       # MW * 0,25 h = MWh
    entladen = df["entladen_mw"].sum() * 0.25
    print(f"Gewinn am 15.06.2024: {result['profit']:.2f} €")
    print(f"Geladen: {geladen:.2f} MWh, Entladen: {entladen:.2f} MWh")
    print(f"Vollzyklen: {entladen / p['energy_usable_mwh']:.2f}")

#alle Tage
print("----------ALLE TAGE----------")
ergebnisse = []
laden_alle, entladen_alle, ladezustand_alle = [], [], []   # Fahrplan aller Viertelstunden

df_aT = con.sql("""
    SELECT CAST(ts_utc AT TIME ZONE 'Europe/Berlin' AS DATE) AS tag, ARRAY_AGG(price_eur_mwh ORDER BY ts_utc) AS prices
    FROM prices_da
    GROUP BY tag
    ORDER BY tag
""").df()
fahrplan = con.sql("SELECT ts_utc, price_eur_mwh FROM prices_da ORDER BY ts_utc").df()   # alle Viertelstunden in Zeitreihenfolge
con.close()
print(df_aT.head(2), len(df_aT))

for tag, preise_tag in zip(df_aT["tag"], df_aT["prices"]):
    preise = preise_tag.tolist()
    try:
        result = solve_day(preise, p)
    except RuntimeError:
        print("Keine Lösung am", tag, "| Werte:", len(preise), "| min:", min(preise), "| max:", max(preise))
        leer = [float("nan")] * len(preise)   # Platzhalter, damit der Fahrplan lückenlos bleibt
        laden_alle += leer
        entladen_alle += leer
        ladezustand_alle += leer
        continue

    # Fahrplan des Tages an den Gesamtfahrplan anhängen
    laden_alle += result["charge"]
    entladen_alle += result["discharge"]
    ladezustand_alle += result["energy"]

    # Erlös: Preis × Dauer × (Entladen − Laden), über alle Viertelstunden summiert
    erloes = sum(preis * 0.25 * (d - c)
                 for preis, c, d in zip(preise, result["charge"], result["discharge"]))

    # geladene Energie in MWh: Leistung × 0,25 h, über alle Viertelstunden summiert
    geladen = sum(result["charge"]) * 0.25

    # entladene Energie in MWh: Leistung × 0,25 h, über alle Viertelstunden summiert
    entladen = sum(result["discharge"]) * 0.25

    # Alterung: Kosten je MWh * entladener Energie in MWh
    alterung = p["k_deg"] * entladen

    ergebnisse.append({
        "tag": tag,
        "gewinn": result["profit"],
        "erloes": erloes,
        "alterung": alterung,
        "geladen_mwh": geladen,
        "entladen_mwh": entladen,
        "vollzyklen": entladen / p["energy_usable_mwh"],
        "spread": max(preise) - min(preise),   # höchster minus niedrigster Preis des Tages
        })

tage = pd.DataFrame(ergebnisse)
print(tage.head(2), len(tage))
tage.to_csv("data/rueckrechnung_2023-2026_voraussicht.csv", index=False) #Ergebnisse in CSV speichern

# Fahrplan je Viertelstunde speichern (für die Grafik zum Tagesablauf)
assert len(laden_alle) == len(fahrplan), "Fahrplan und Zeitstempel sind unterschiedlich lang"
fahrplan["laden_mw"] = laden_alle
fahrplan["entladen_mw"] = entladen_alle
fahrplan["ladezustand_mwh"] = ladezustand_alle
fahrplan.to_csv("data/fahrplan_2023-2026_voraussicht.csv", index=False)
print(len(fahrplan), "Viertelstunden im Fahrplan gespeichert")