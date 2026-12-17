import pandas as pd
import duckdb
import pytest
from pathlib import Path

def test_prognose_nie_besser_als_voraussicht():
    voraus = pd.read_csv("data/rueckrechnung_2023-2026_voraussicht.csv")[["tag", "gewinn"]]
    voraus = voraus.rename(columns={"gewinn": "gewinn_voraus"}) 
    prognosen = pd.concat([pd.read_csv("data/prognose_gbm_backtest.csv"), pd.read_csv("data/prognose_naiv_2023-2026.csv")])
    alle = prognosen.merge(voraus, on=["tag"])      # je Tag den Voraussichtsgewinn dazuholen
    assert (alle["gewinn"] <= alle["gewinn_voraus"] + 1e-6).all()
    assert len(alle) == len(prognosen)      # kein Tag darf beim Verbinden verloren gehen

def test_preis_d1_ist_vortagespreis():
    m = pd.read_csv("data/merkmale.csv")
    zeile = m[(m["tag"] == "2025-06-15") & (m["uhrzeit"] == "13:15")]          # 15.06.2025, 13:15

    con = duckdb.connect("data/bess.duckdb", read_only=True)
    preis_vortag = con.sql("""
        SELECT price_eur_mwh FROM prices_da
        WHERE ts_utc = TIMESTAMPTZ '2025-06-14 13:15:00+02:00'
    """).fetchall()[0][0]
    con.close()

    assert zeile["preis_d1"].iloc[0] == pytest.approx(preis_vortag)

def test_wetter_nur_previous_day2():
    dateien = list(Path("datasets").glob("wetter_*.csv"))
    assert len(dateien) == 6
    for datei in dateien:
        spalten = pd.read_csv(datei, skiprows=3, nrows=0).columns  # nur die Kopfzeile lesen
        for spalte in spalten[1:]:                                 # alle außer "time"
            assert "_previous_day2" in spalte

def test_keine_residuallast():
    spalten = pd.read_csv("data/merkmale.csv", nrows=0).columns
    for spalte in spalten:
        assert "residual" not in spalte.lower()                      # Groß-/Kleinschreibung egal machen