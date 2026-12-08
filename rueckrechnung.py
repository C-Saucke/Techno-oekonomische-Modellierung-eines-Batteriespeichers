import duckdb
from model import solve_day
from params import load_config

p = load_config()

con = duckdb.connect("data/bess.duckdb", read_only=True)
df = con.sql("""
    SELECT ts_utc, price_eur_mwh
    FROM prices_da
    WHERE CAST(ts_utc AT TIME ZONE 'Europe/Berlin' AS DATE) = DATE '2024-06-15'
    ORDER BY ts_utc
""").df()
con.close()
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