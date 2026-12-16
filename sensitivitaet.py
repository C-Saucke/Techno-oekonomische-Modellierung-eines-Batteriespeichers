import duckdb
import pandas as pd
from model import solve_day
from params import load_config

# Parameter und Preise laden
p = load_config()

con = duckdb.connect("data/bess.duckdb", read_only=True)
df_aT = con.sql("""
    SELECT CAST(ts_utc AT TIME ZONE 'Europe/Berlin' AS DATE) AS tag, ARRAY_AGG(price_eur_mwh ORDER BY ts_utc) AS prices
    FROM prices_da
    GROUP BY tag
    ORDER BY tag
""").df()
con.close()
print(len(df_aT), "Tage geladen")

# alle k_Werte, alle Tage
# k = Alterungskosten in € je entladener MWh (Verschleiß pro genutzter MWh)
#   Herleitung: Packpreis 70 $/kWh = 60.153 €/MWh Kapazität; eine MWh Kapazität
#   liefert über 4.000 Vollzyklen rund 4.000 MWh -> 60.153 / 4.000 = 15,04 €/MWh
# Wirkung: Das Modell entlädt nur, wenn Preisdifferenz nach Verlusten > k.
#   k = 0  -> Verschleiß gratis, sehr viele Zyklen
#   k = 60 -> Verschleiß teuer, Handel nur an Tagen mit großen Preisunterschieden
# Sensitivität: Geplant wird mit jedem k aus dem Raster (0 bis 60, eigene Annahme),
#   bewertet wird jeder Lauf mit dem echten k (15,04), denn so altert die Batterie tatsächlich.
k_echt = p["k_deg"]                # tatsächliche Alterungskosten, 15,04 €/MWh
k_werte = sorted(set(p["k_grid"]) | {k_echt})   # Raster plus der echte Wert 15,04
ergebnisse = []

for k in k_werte:
    print("Rechne k =", round(k, 2))
    for tag, preise_tag in zip(df_aT["tag"], df_aT["prices"]):
        preise = preise_tag.tolist()
        try:
            result = solve_day(preise, p, k_deg=k)
        except RuntimeError:
            print("Keine Lösung am", tag, "bei k =", k)
            continue

        # Erlös: Preis × Dauer × (Entladen − Laden), über alle Viertelstunden summiert
        erloes = sum(preis * 0.25 * (d - c)
                     for preis, c, d in zip(preise, result["charge"], result["discharge"]))

        # entladene Energie in MWh
        entladen = sum(result["discharge"]) * 0.25

        ergebnisse.append({
            "k": k,
            "tag": tag,
            "erloes": erloes,
            "entladen_mwh": entladen,
        })

sens = pd.DataFrame(ergebnisse)
print(sens.head(), len(sens))

# speichern
sens.to_csv("data/sensitivitaet_alterung_voraussicht.csv", index=False)