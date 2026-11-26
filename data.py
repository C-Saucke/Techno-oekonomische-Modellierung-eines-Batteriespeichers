#1. Imports
import pandas as pd
from pathlib import Path
import json
import duckdb

#2. Pfade
BASE = Path(__file__).parent #Ordner, in dem data.py liegt
DATA = BASE / "datasets" # Rohdaten
DB = BASE / "data" / "bess.duckdb" # Datenbank mit bereinigen Daten

#3. Funktionen (load_prices, to_quarter_hours, load_smard)
def load_prices(path:str) -> pd.Series:
    """Energy-Charts-JSON (Schema 2.0); Preis je Zeitstempel in UTC"""
    with open(path, encoding="utf-8") as f: #utf-8 verhindert Probleme mit Sonderzeichen
        d = json.load(f)
    s = pd.Series(
        {r["timestamp"]: r["values"]["day_ahead_price"]for r in d["data"]},
        name = "price_eur_mwh",
    )
    s.index = pd.to_datetime(s.index, utc=True) #utc rechnet alles in UTC Zeit um: keine Zeitumstellung etc. 
    return s.sort_index()

#Testen der Funktion:
#prices = load_prices("Datasets/day_ahead_prices_2023-01-01_2026-10-31.json")
#print(prices.head())   
#print(len(prices))

def to_quarter_hours(s: pd.Series) -> pd.Series:
    """Stundenpreise bis 30.09.2025 auf vier gleiche Viertelstunden verteilen."""
    return s.resample("15min").ffill()

def load_smard(paths: list[str]) -> pd.DataFrame:
    """SMARD-CSV (englisches Format) -> UTC-Index, Zeitumstellung aufgelöst."""
    df = pd.concat(
        [pd.read_csv(p,sep=";", thousands=",",na_values="-",
                     encoding="utf-8-sig") for p in sorted(paths)],
                     ignore_index=True,
    )
    ts = pd.to_datetime(df["Start date"], format = "%b %d, %Y %I:%M %p")
    df.index = (ts.dt.tz_localize("Europe/Berlin", ambiguous="infer").dt.tz_convert("UTC")) #ambiguous=interfer: Ordnetet Zeiten nach Zeitumstellung richtig zu
    return df.drop(columns=["Start date", "End date"]).dropna(how="all")

#4. Ablauf
    #Laden
if __name__ == "__main__":
    prices = to_quarter_hours(load_prices(DATA/ "day_ahead_prices_2023-01-01_2026-10-31.json"))
    load = load_smard(sorted(DATA.glob("Actual_consumption_*.csv")))
    load.columns = ["grid_load_mwh", "grid_load_incl_ps_mwh", "pumped_storage_mwh", "residual_load_mwh"] # Spalten ohne Leerzeichen -> SQL einfachere Handhabung

    #python Überprüfung
    print("Preise:", len(prices), "Werte(erwartet: 134400)")
    print("Last: ", len(load), "Werte, Zeitstempel eindeutig: ", load.index.is_unique)
    #in duckdb speichern
    DB.parent.mkdir(exist_ok=True)
    con = duckdb.connect(str(DB))
    con.register("prices_df", prices.rename_axis("ts_utc").reset_index())
    con.register("load_df", load.rename_axis("ts_utc").reset_index())
    con.sql("Create or replace table prices_da AS SELECT * FROM prices_df")
    con.sql("CREATE OR REPLACE TABLE load_actual AS SELECT * FROM load_df")

    #Abfrage
    for table in ["prices_da", "load_actual"]:
        print(f"\n{table}: Tage mit falscher Anzahl Viertelstunden") #Viertelstunden überprüfen
        con.sql(f"""
            SELECT CAST(ts_utc AT TIME ZONE 'Europe/Berlin' AS DATE) AS tag, COUNT(*) AS n
            FROM {table} GROUP BY tag HAVING n NOT IN (92, 96, 100) ORDER BY tag
        """).show()
        print(f"{table}: doppelte Zeitstempel") #Zeitumstellungsfilter prüfen
        con.sql(f"SELECT ts_utc, COUNT(*) AS n FROM {table} GROUP BY ts_utc HAVING n > 1").show()
        print(f"{table}: Zeitraum (Ortszeit)") # Gemeinsamer Zeitraum
        con.sql(f"""
            SELECT MIN(ts_utc AT TIME ZONE 'Europe/Berlin') AS von,MAX(ts_utc 
            AT TIME ZONE 'Europe/Berlin') AS bis FROM {table}
        """).show()
        con.sql("""
            CREATE OR REPLACE TABLE sources AS SELECT * FROM (VALUES('prices_da',
            'Energy-Charts API (Fraunhofer ISE); Daten: Bundesnetzagentur | SMARD.de',
            'CC BY 4.0', 'Gebotszone DE-LU, Day-Ahead, 01.01.2023 bis 31.10.2026',
            DATE '2026-11-25'), ('load_actual', 'SMARD Downloadcenter, Realisierter Stromverbrauch', 
            'CC BY 4.0, Bundesnetzagentur | SMARD.de', 'Viertelstunde, 
            englisches Format, 01.01.2023 bis 23.11.2026',DATE '2026-11-25')) 
            AS t(table_name, source, license, settings, retrieved_on)
            """) #Quellen und Lizenzen als Tabelle
    con.close()