import pytest
from model import solve_day
import numpy as np

#approx Werte wurden vorher von Hand gerechnet. Test, ob Modell richtig rechnet. 
def test_zwei_perioden_ohne_verluste():
    p_test = {
        "power_mw": 1,
        "soc_min_mwh": 0,
        "soc_max_mwh": 1,
        "soc_start_end_mwh": 0,
        "eta": 1,
        "k_deg": 0
    }
    prices_t = [0, 100] #2 Stunden: Stunde 1 = 0€, 2= 100€
    result = solve_day(prices_t, p_test, dt=1)
    assert result["profit"] == pytest.approx(100)
    assert result["charge"] == pytest.approx([1, 0])
    assert result["discharge"] == pytest.approx([0, 1])
    assert result["energy"] == pytest.approx([1, 0])

def test_zwei_perioden_mit_verlusten():
    p_test = {
        "power_mw": 1,
        "soc_min_mwh": 0,
        "soc_max_mwh": 1,
        "soc_start_end_mwh": 0,
        "eta": 0.95,
        "k_deg": 0
    }
    prices_t = [0, 100] #2 Stunden: Stunde 1 = 0€, 2= 100€
    result = solve_day(prices_t, p_test, dt=1)
    assert result["profit"] == pytest.approx(90.25)
    assert result["charge"] == pytest.approx([1, 0])
    assert result["discharge"] == pytest.approx([0, 0.9025])
    assert result["energy"] == pytest.approx([0.95, 0])

def test_negative_preise():
    p_test = {
        "power_mw": 1,
        "soc_min_mwh": 0,
        "soc_max_mwh": 2,
        "soc_start_end_mwh": 1,
        "eta": 0.95,
        "k_deg": 0
    }
    prices_t = [-50, -50, -50, -50] #4 Stunden: Stunde 1 = -50€, 2= -50€, 3= -50€, 4= -50€
    result = solve_day(prices_t, p_test, dt=1)
    assert result["profit"] == pytest.approx(9.75)
    for c, d in zip(result["charge"], result["discharge"]):
        assert c * d == pytest.approx(0, abs=1e-6)   #abs: Abweichungen weicher machen

rng = np.random.default_rng(42)
PREISE = rng.uniform(-50, 200, 96).tolist()     # €/MWh

P_ECHT = {
    "power_mw": 1,
    "soc_min_mwh": 0,
    "soc_max_mwh": 2,
    "soc_start_end_mwh": 1,
    "eta": 0.92 ** 0.5,            # Wirkungsgrad je Richtung: Wurzel aus 0,92
    "k_deg": 15,
}

def test_ladezustand_in_grenzen():
    result = solve_day(PREISE, P_ECHT)
    for e in result["energy"]:
        assert e >= P_ECHT["soc_min_mwh"] - 1e-6
        assert e <= P_ECHT["soc_max_mwh"] + 1e-6

def test_energiebilanz():
    result = solve_day(PREISE, P_ECHT)
    e_vorher = P_ECHT["soc_start_end_mwh"]                 # der Tag beginnt beim Startwert
    for c, d, e in zip(result["charge"], result["discharge"], result["energy"]):
        erwartet = e_vorher + 0.25 * (P_ECHT["eta"] * c - d / P_ECHT["eta"])
        assert e == pytest.approx(erwartet, abs=1e-6)
        e_vorher = e                                       # für die nächste Viertelstunde weiterschieben
    assert result["energy"][-1] == pytest.approx(P_ECHT["soc_start_end_mwh"], abs=1e-6)   # Ende = Start


def test_durchsatz_sinkt_mit_k():
    entladen = []
    for k in [0, 20, 40, 80]:
        result = solve_day(PREISE, P_ECHT, k_deg=k)
        entladen.append(sum(result["discharge"]) * 0.25)   # entladene Energie in MWh
    for vorher, nachher in zip(entladen, entladen[1:]):
        assert nachher <= vorher + 1e-4                     # höheres k -> nicht mehr entladen
