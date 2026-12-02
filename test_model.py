import pytest
from model import solve_day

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