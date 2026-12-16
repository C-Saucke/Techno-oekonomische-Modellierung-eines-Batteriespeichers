import socket
import time
from pathlib import Path
import pandas as pd
from urllib.request import urlretrieve

socket.setdefaulttimeout(120)   # nach 2 Minuten ohne Antwort abbrechen statt ewig zu warten

# Standorte (Breite, Länge): Norden für Wind, Süden für Sonne
STANDORTE = {
    "nordsee":      (54.5, 6.5),    # Offshore-Wind
    "schleswig":    (54.3, 9.7),    # Onshore-Wind
    "emsland":      (52.7, 7.3),    # Onshore-Wind
    "brandenburg":  (52.4, 13.5),   # Onshore-Wind
    "bayern":       (48.5, 11.5),   # Photovoltaik
    "badenwuertt":  (48.7, 9.2),    # Photovoltaik
}

# _previous_day2: Prognose, die 48 Stunden vor dem jeweiligen Zeitpunkt erstellt wurde
VARIABLEN = "wind_speed_100m_previous_day2,shortwave_radiation_previous_day2,temperature_2m_previous_day2"

for name, (breite, laenge) in STANDORTE.items():
    url = ("https://previous-runs-api.open-meteo.com/v1/forecast"
           f"?latitude={breite}&longitude={laenge}&hourly={VARIABLEN}"
           "&start_date=2024-01-01&end_date=2026-10-31&wind_speed_unit=ms&format=csv")
    datei = f"datasets/wetter_{name}.csv"
    if Path(datei).exists():                      # schon geladen -> überspringen
        print(name, "schon vorhanden")
        continue
    urlretrieve(url, datei)                       # Rohdatei unverändert speichern
    time.sleep(10)                                # kurze Pause, um den Server nicht zu überlasten

    df = pd.read_csv(datei, skiprows=3)           # die ersten 3 Zeilen beschreiben nur den Standort
    print(name, len(df), "Stunden | leere Werte:", df.isna().sum().to_dict())

