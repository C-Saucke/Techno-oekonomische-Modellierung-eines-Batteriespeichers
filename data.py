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

def load_weather(paths: list[str]) -> pd.DataFrame: 
    """OpenMeteo-CSV je Standort (englisches Format) -> eine Tabelle mit Spalte standort, Zeit in UTC."""
    tabellen = []
    for p in paths:
        df = pd.read_csv(p, skiprows= 3 )
        df.columns = ["ts_utc", "wind_100m_ms", "ghi_wm2", "temp_2m_c"]
        df["ts_utc"] = pd.to_datetime(df["ts_utc"], utc=True)
        df["standort"] = Path(p).stem.replace("wetter_", "")
        tabellen.append(df)
    wetter = pd.concat(tabellen, ignore_index = True)
    return wetter.dropna(subset=["wind_100m_ms", "ghi_wm2", "temp_2m_c"], how = "all")
    
#4. Ablauf
    #Laden
if __name__ == "__main__":
    prices = to_quarter_hours(load_prices(DATA/ "day_ahead_prices_2023-01-01_2026-10-31.json"))
    load = load_smard(sorted(DATA.glob("Actual_consumption_*.csv")))
    load.columns = ["grid_load_mwh", "grid_load_incl_ps_mwh", "pumped_storage_mwh", "residual_load_mwh"] # Spalten ohne Leerzeichen -> SQL einfachere Handhabung

    # Lastprognose, nur Netzlast. Die prognostizierte Residuallast enthält die Wind-/PV-Prognose
    # der Netzbetreiber (Frist 18 Uhr am Vortag, nach Gebotsschluss) -> wäre ein Datenleck
    forecast = load_smard(sorted(DATA.glob("Forecasted_consumption_*.csv")))
    forecast = forecast[["grid load [MWh] Original resolutions"]]
    forecast.columns = ["grid_load_forecast_mwh"]

    #python Überprüfung
    print("Preise:", len(prices), "Werte(erwartet: 134400)")
    print("Last: ", len(load), "Werte, Zeitstempel eindeutig: ", load.index.is_unique)
    print("Lastprognose:", len(forecast), "Werte, Zeitstempel eindeutig:", forecast.index.is_unique)

    # wetter Überprüfen
    weather = load_weather(sorted(DATA.glob("wetter_*.csv")))
    print(weather.head(), len(weather))
    
    #in duckdb speichern
    DB.parent.mkdir(exist_ok=True)
    con = duckdb.connect(str(DB))
    con.register("prices_df", prices.rename_axis("ts_utc").reset_index())
    con.register("load_df", load.rename_axis("ts_utc").reset_index())
    con.register("forecast_df", forecast.rename_axis("ts_utc").reset_index())
    con.register("weather_df", weather)
    con.sql("Create or replace table prices_da AS SELECT * FROM prices_df")
    con.sql("CREATE OR REPLACE TABLE load_actual AS SELECT * FROM load_df")
    con.sql("CREATE OR REPLACE TABLE load_forecast AS SELECT * FROM forecast_df")
    con.sql("CREATE OR REPLACE TABLE weather_forecast AS SELECT * FROM weather_df")

    #Abfrage
    for table in ["prices_da", "load_actual", "load_forecast"]: 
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

    #Tage, an denen die Lastprognose weniger Viertelstunden hat als die Preise
    print("\nload_forecast: Tage mit fehlenden Werten im Preiszeitraum")
    con.sql("""
        SELECT p.tag, p.n AS preise, f.n AS prognose
        FROM (SELECT CAST(ts_utc AT TIME ZONE 'Europe/Berlin' AS DATE) AS tag, COUNT(*) AS n
              FROM prices_da GROUP BY tag) AS p
        LEFT JOIN (SELECT CAST(ts_utc AT TIME ZONE 'Europe/Berlin' AS DATE) AS tag, COUNT(*) AS n
                   FROM load_forecast GROUP BY tag) AS f
        ON p.tag = f.tag
        WHERE f.n IS NULL OR f.n <> p.n
        ORDER BY p.tag
    """).show()

    # Wetter: eigene Prüfungen
    # wie viele Zeilen hat jeder Standort?
    print("\nweather_forecast: Zeilen je Standort")
    con.sql("""
        SELECT standort, COUNT(*) AS anzahl_zeilen
        FROM weather_forecast
        GROUP BY standort
        ORDER BY standort
    """).show()
    # Gibt es einen Zeitpunkt, der für denselben Standort mehrfach vorkommt?
    print("WETTER: Doppelte Zeitstempel:")
    con.sql("""
                SELECT ts_utc, COUNT(*) AS n 
                FROM weather_forecast
                GROUP BY ts_utc, standort
                HAVING n > 1
            """).show()
    # Zeitraum je Standort:
    print("WETTER: Zeitraum:")
    con.sql("""
                SELECT MIN(ts_utc ) AS von,MAX(ts_utc ) AS bis, standort
                FROM weather_forecast
                GROUP BY standort
                ORDER BY standort
            """).show()


    con.sql("""
        CREATE OR REPLACE TABLE sources AS SELECT * FROM (VALUES('prices_da',
        'Energy-Charts API (Fraunhofer ISE); Daten: Bundesnetzagentur | SMARD.de',
        'CC BY 4.0', 'Gebotszone DE-LU, Day-Ahead, 01.01.2023 bis 31.10.2026',
        DATE '2026-11-25'), ('load_actual', 'SMARD Downloadcenter, Realisierter Stromverbrauch', 
        'CC BY 4.0, Bundesnetzagentur | SMARD.de', 'Viertelstunde, englisches Format, 01.01.2023 bis 23.11.2026',DATE '2026-11-25'),
        ('load_forecast', 'SMARD Downloadcenter, Prognostizierter Stromverbrauch',
        'CC BY 4.0, Bundesnetzagentur | SMARD.de', 'Marktgebiet DE/LU, Viertelstunde, englisches Format, 01.01.2023 bis 16.12.2026', DATE '2026-12-16'),
        ('weather_forecast', 'Open-Meteo Previous Runs API (wetter_download.py)',
        'CC BY 4.0, Weather data by Open-Meteo.com', '6 Standorte, Wind 100 m, Globalstrahlung, Temperatur 2 m, jeweils _previous_day2, stündlich, UTC, 01.01.2024 bis 31.10.2026', DATE '2026-12-16'))
        AS t(table_name, source, license, settings, retrieved_on)
        """) #Quellen und Lizenzen als Tabelle
    con.close()