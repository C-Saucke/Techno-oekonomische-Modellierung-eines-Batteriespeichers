import pyomo.environ as pyo

def solve_day(prices, p, dt=0.25, k_deg=None):
    if k_deg is None:
        k_deg = p["k_deg"]
    m = pyo.ConcreteModel()
    m.T = pyo.RangeSet(0, len(prices)-1) #Zeitschritte: ein Schritt = eine Viertelstunde, start = 0 (time)
    #Variablen
    m.c = pyo.Var(m.T, bounds=(0, p["power_mw"])) #Laden in MW zwischen 0 und Nennleistung (charge)
    m.d = pyo.Var(m.T, bounds=(0, p["power_mw"])) #Entladen in MW (discharge)
    m.e = pyo.Var(m.T, bounds=(p["soc_min_mwh"], p["soc_max_mwh"])) # Ladezustand in MWh (energy)
    m.u = pyo.Var(m.T, within = pyo.Binary) #1= laden erlaubt, 0 = entladen erlaubt
    #Nebenbedingungen:
    #Laden nur, wenn der Schalter auf "Laden" steht: c ≤ P * u
    m.c_max = pyo.Constraint(m.T, rule=lambda m, t: m.c[t] <= p["power_mw"]*m.u[t])
    #Entladen begrenzen d≤ P *(1-u)
    m.d_max= pyo.Constraint(m.T, rule=lambda m, t: m.d[t] <= p["power_mw"]*(1 - m.u[t]))
    #Energiebilianz wegen Fallunterscheidung laden / entladen Funktion, nicht lambda
    def soc_rule(m,t):
        if t == 0:
            prev = p["soc_start_end_mwh"] # Startwert von ersten Schritt
        else:
            prev = m.e[t-1] # sonst Ladezustand der vergangenen 15 min 
        return m.e[t] == prev + dt * (p["eta"] * m.c[t] - m.d[t] / p["eta"])
    m.soc = pyo.Constraint(m.T, rule=soc_rule)
    #Abends auf Startwert (letzter Ladezustand = Startwert)
    m.end = pyo.Constraint(expr = m.e[ m.T.last()]==p["soc_start_end_mwh"])

    #Gewinn des Tages (Summe der Viertelstunden)
    m.profit = pyo.Objective(
        expr= sum(prices[t] * dt * (m.d[t]-m.c[t]) - k_deg * dt * m.d[t] for t in m.T),
        sense= pyo.maximize,
    )
    solver = pyo.SolverFactory("appsi_highs") #solver highs auswählen
    solver.solve(m) #Modell m lösen

    return {
        "profit": pyo.value(m.profit),
        "charge": list(pyo.value(m.c[t]) for t in m.T),
        "discharge": list(pyo.value(m.d[t]) for t in m.T),
        "energy": list(pyo.value(m.e[t]) for t in m.T)
    }

#Test des Day-Ahead-Modells
    #result should be: profit: 100; charge: 1, 0; discharge: 0, 1; energy: 1, 0

if __name__ == "__main__":
    p_test = {
        "power_mw": 1,
        "soc_min_mwh": 0,
        "soc_max_mwh": 1,
        "soc_start_end_mwh": 0,
        "eta": 1,
        "k_deg": 0
    }
    prices_t = [0, 100] #2 Stunden: Stunde 1 = 0€, 2= 100€
    print(solve_day(prices_t, p_test, dt=1))
    #test mit eta=0.95
    p_test = {
        "power_mw": 1,
        "soc_min_mwh": 0,
        "soc_max_mwh": 1,
        "soc_start_end_mwh": 0,
        "eta": 0.95,
        "k_deg": 0
    }
    prices_t = [0, 100]
    print(solve_day(prices_t, p_test, dt=1))
    #test von Schlater u
    p_test = {
        "power_mw": 1,
        "soc_min_mwh": 0,
        "soc_max_mwh": 2,
        "soc_start_end_mwh": 1,
        "eta": 0.95,
        "k_deg": 0
    }
    prices_t = [-50, -50, -50, -50] #4 Stunden, konstant bei -50€ --> Geld für Stromabnahme, Netzentlastung
    print(solve_day(prices_t, p_test, dt=1))
