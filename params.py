from math import sqrt
from pathlib import Path
import yaml

BASE = Path(__file__).parent

BESCHREIBUNG = {
    "power_mw": "Lade- und Entladeleistung am Netzanschluss in MW (normiert auf 1 MW)",
    "energy_usable_mwh": "Nutzbare Speicherkapazität in MWh",
    "soc_min_mwh": "Untere Grenze des Ladezustands in MWh",
    "soc_max_mwh": "Obere Grenze des Ladezustands in MWh",
    "soc_start_end_mwh": "Ladezustand zu Beginn und am Ende jedes Liefertages in MWh",
    "rte_ac": "Wirkungsgrad eines vollen Zyklus am Netz (Laden und Entladen zusammen), 0 bis 1",
    "eta": "Wirkungsgrad je Richtung (Laden bzw. Entladen), Wurzel aus rte_ac",
    "k_deg": "Alterungskosten je entladener MWh in €/MWh, Basiswert bei 4.000 Zyklen",
    "k_deg_low_cycles": "Alterungskosten in €/MWh bei 3.000 Zyklen (oberes Ende der Spanne)",
    "k_deg_high_cycles": "Alterungskosten in €/MWh bei 5.000 Zyklen (unteres Ende der Spanne)",
    "k_deg_europe": "Alterungskosten in €/MWh bei 4.000 Zyklen mit europäischem Preisaufschlag (+56 %)",
    "k_grid": "Liste von k-Werten in €/MWh für die Sensitivitätsanalyse in Schritt 6",
    "cycle_life": "Zyklenlebensdauer in Vollzyklen (Basiswert)",
    "warranty_years": "Garantiedauer in Jahren laut Datenblatt",
}

def erklaere(name: str) -> str:
    """Gibt die Bedeutung eines Werts aus load_config() zurück."""
    return BESCHREIBUNG.get(name, f"Keine Beschreibung für '{name}' hinterlegt")



def load_config(path=BASE / "config.yaml") -> dict:
    """Liest config.yaml und berechnet Wirkungsgrad je Richtung und Alterungskosten."""
    with open(path, encoding = "utf-8") as f:
        cfg = yaml.safe_load(f)

    #Werte holen
    power_mw = cfg["battery"]["power_mw"]["value"]
    energy_usable_mwh = cfg["battery"]["energy_usable_mwh"]["value"]
    rte_ac = cfg["efficiency"]["rte_ac"]["value"]
    soc_min_mwh = cfg["battery"]["soc_min_mwh"]["value"]
    soc_max_mwh = cfg["battery"]["soc_max_mwh"]["value"]
    soc_start_end_mwh = cfg["battery"]["soc_start_end_mwh"]["value"]
    cycles = cfg["degradation"]["cycle_life"]["value"]
    cycles_low = cfg["degradation"]["cycle_life"]["low"]
    cycles_high = cfg["degradation"]["cycle_life"]["high"]
    depth_of_discharge = cfg["degradation"]["depth_of_discharge"]["value"]
    pack_price_usd_per_kwh = cfg["degradation"]["pack_price_usd_per_kwh"]["value"]
    europe_markup = cfg["degradation"]["europe_markup"]["value"]
    usd_per_eur = cfg["degradation"]["usd_per_eur"]["value"]
    k_grid = cfg["sensitivity"]["k_deg_eur_per_mwh"]["values"]
    warranty_years = cfg["degradation"]["warranty_years"]["value"]
    #2. Rechnungen
    eta = sqrt(rte_ac) #Wirkungsgrad je Richtung
    pack_price_eur_per_mwh = pack_price_usd_per_kwh * 1000 /usd_per_eur
    k_deg = pack_price_eur_per_mwh / (cycles * depth_of_discharge) # Alterungskosten
    k_deg_low_cycles = pack_price_eur_per_mwh / (cycles_low * depth_of_discharge)
    k_deg_high_cycles = pack_price_eur_per_mwh / (cycles_high * depth_of_discharge)
    k_deg_europe = k_deg * (1+ europe_markup) #Alterungskosten mit EU Aufschlag
    
    #alles in ein Dictionary einlesen
    return {
        "power_mw": power_mw,
        "energy_usable_mwh": energy_usable_mwh,
        "soc_min_mwh": soc_min_mwh,
        "soc_max_mwh": soc_max_mwh,
        "soc_start_end_mwh": soc_start_end_mwh,
        "rte_ac": rte_ac,
        "eta": eta,
        "k_deg": k_deg,
        "k_deg_low_cycles": k_deg_low_cycles,
        "k_deg_high_cycles": k_deg_high_cycles,
        "k_deg_europe": k_deg_europe,
        "k_grid": k_grid,
        "cycle_life": cycles,
        "warranty_years": warranty_years,
    }

if __name__ == "__main__":
    p = load_config()
    fehlend = set(p)-set(BESCHREIBUNG)
    if fehlend:
        print("Ohne Beschreibung: ", fehlend)

    for name, wert in p.items():
        print(f"{name}= {wert}")
        print(f"    {erklaere(name)}")
