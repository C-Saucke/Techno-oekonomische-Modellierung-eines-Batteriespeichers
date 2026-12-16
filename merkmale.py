from datetime import timedelta
import duckdb
import pandas as pd
import holidays

# 1. Daten laden
con = duckdb.connect("data/bess.duckdb", read_only=True)
df = con.sql("SELECT ts_utc, price_eur_mwh FROM prices_da ORDER BY ts_utc").df()
load_forecast = con.sql("SELECT ts_utc, grid_load_forecast_mwh FROM load_forecast ORDER BY ts_utc").df()
weather_forecast = con.sql("SELECT ts_utc, standort, wind_100m_ms, ghi_wm2, temp_2m_c FROM weather_forecast ORDER BY ts_utc").df()
con.close()

# DuckDB liefert Ortszeit des Rechners -> einheitlich UTC
df["ts_utc"] = df["ts_utc"].dt.tz_convert("UTC")
load_forecast["ts_utc"] = load_forecast["ts_utc"].dt.tz_convert("UTC")
weather_forecast["ts_utc"] = weather_forecast["ts_utc"].dt.tz_convert("UTC")

# 2. Kalender: Datum und Uhrzeit in deutscher Zeitzone
zeit = df["ts_utc"].dt.tz_convert("Europe/Berlin")
df["tag"] = zeit.dt.date
df["uhrzeit"] = zeit.dt.strftime("%H:%M")
df["monat"] = zeit.dt.month
df["wochentag"] = zeit.dt.day_of_week
df["stunde"] = zeit.dt.hour
df["viertel"] = zeit.dt.minute // 15
feiertage = holidays.Germany(years=[2023, 2024, 2025, 2026])
df["feiertag"] = df["tag"].isin(feiertage.keys())

# 3. Preise von Vortag und Vorwoche
# d1 Verschiebung
vortag = df.groupby(["tag", "uhrzeit"], as_index=False)["price_eur_mwh"].mean()   # ein Preis je Tag und Uhrzeit
vortag["tag"] = vortag["tag"] + timedelta(days=1)                                 # einen Tag nach vorn schieben
vortag = vortag.rename(columns={"price_eur_mwh": "preis_d1"})
df = df.merge(vortag, on=["tag", "uhrzeit"], how="left")                          # wieder anhängen

# d7 Verschiebung
vorwoche = df.groupby(["tag", "uhrzeit"], as_index=False)["price_eur_mwh"].mean()
vorwoche["tag"] = vorwoche["tag"] + timedelta(days=7)                             # sieben Tage nach vorn schieben
vorwoche = vorwoche.rename(columns={"price_eur_mwh": "preis_d7"})
df = df.merge(vorwoche, on=["tag", "uhrzeit"], how="left")

# 4. Lastprognose anfügen
last_prognose = load_forecast.rename(columns={"grid_load_forecast_mwh": "last_prognose"})
df = df.merge(last_prognose, on=["ts_utc"], how="left")

# 5. Wetter
# Wind im Norden (Mittel über 4 Standorte)
nord = weather_forecast[weather_forecast["standort"].isin(["nordsee", "schleswig", "emsland", "brandenburg"])]
wind = nord.groupby("ts_utc")["wind_100m_ms"].mean()
# Strahlung und Temperatur (Mittel über alle 6 Standorte)
strahlung = weather_forecast.groupby("ts_utc")["ghi_wm2"].mean()
temperatur = weather_forecast.groupby("ts_utc")["temp_2m_c"].mean()
# Auf Viertelstunden übertragen
stunde = df["ts_utc"].dt.floor("h")                                      # 13:15 -> 13:00
df["wind_nord"] = stunde.map(wind)
df["ghi"] = (stunde + pd.Timedelta(hours=1)).map(strahlung)              # Stundenmittel: Wert der folgenden Stunde
df["temp"] = stunde.map(temperatur)

# 6. Prüfen
print("Prüfung Wetter: Anzahl Nordstandorte mit Windwert je Stunde")
print(nord.groupby("ts_utc")["wind_100m_ms"].count().value_counts())
print(df[(df["tag"] == pd.Timestamp("2025-06-15").date()) & (df["uhrzeit"] == "13:15")].T)
print(df.isna().sum(), len(df))
print("Feiertage:", df["feiertag"].sum() / 96, "Tage")

# 7. Speichern
df.to_csv("data/merkmale.csv", index=False)