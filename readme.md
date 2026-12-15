# Techno-ökonomische Modellierung eines Batteriespeichers am deutschen Strommarkt

Das Ziel dieses Projekts ist es, folgende Frage zu beantworten: Wie viel verdient ein Batteriespeicher mit 1 MW / 2 MWh am deutschen Strommarkt, wenn er Day-Ahead-Handel und Regelleistung gemeinsam optimiert, nur mit Prognosen bietet und seine Alterung einpreist?

## Projektstand

Aktuell in Arbeit, Ergebnisse folgen.

- [x] Schritt 1: Daten laden, prüfen und in DuckDB speichern
- [x] Schritt 2: Batterieparameter und Alterungskosten
- [x] Schritt 3: Optimierungsmodell
- [x] Schritt 4: Automatische Tests
- [ ] Schritt 5: Rückrechnung mit perfekter Voraussicht (Tageswerte fertig, Jahresauswertung in Arbeit)
- [ ] Schritte 6–10

## Projektstruktur

| Datei / Ordner | Inhalt |
| --- | --- |
| `data.py` | Rohdaten laden, prüfen und in DuckDB speichern |
| `params.py` | Batterieparameter einlesen und abgeleitete Werte berechnen |
| `model.py` | Optimierungsmodell: Fahrplan und Gewinn für einen Tag |
| `test_model.py` | Automatische Tests des Modells mit pytest |
| `rueckrechnung.py` | Rechnet alle Tage 2023–2026 mit perfekter Voraussicht |
| `config.yaml` | Batterieparameter mit Quellen |
| `datasets/` | Rohdaten, nicht im Repository |
| `data/` | Wird erzeugt: DuckDB-Datei, Ergebnistabelle |

## Ausführen

- Python 3.15 mit den Paketen `pandas`, `duckdb`, `pyyaml`, `pyomo`, `highspy`, `pytest` 
- Rohdaten zuerst herunterladen (siehe Datenquellen) und in `datasets/` ablegen
- Daten aufbereiten: `python data.py`
- Batterieparameter prüfen: `python params.py`
- Modell testen: `pytest`
- Alle Tage rechnen: `python rueckrechnung.py` (dauert einige Minuten)

## Datenquellen

| Datensatz | Quelle | Einstellung | Zeitraum | Abruf | Lizenz |
| --- | --- | --- | --- | --- | --- |
| Day-Ahead-Preise DE-LU | [Energy-Charts API (Fraunhofer ISE)](https://api.energy-charts.info/price) | Gebotszone DE-LU, JSON | 01.01.2023 – 31.10.2026 | 25.11.2026 | CC BY 4.0, Bundesnetzagentur \| SMARD.de |
| Realisierter Stromverbrauch | [SMARD Downloadcenter](https://www.smard.de/home/downloadcenter/download-marktdaten/) | Stromverbrauch → Realisierter Stromverbrauch, Viertelstunde, CSV | 01.01.2023 – 23.11.2026, 10:00 | 25.11.2026 | CC BY 4.0, Bundesnetzagentur \| SMARD.de |

## Datenaufbereitung

- Alle Zeitstempel in UTC; Stundenpreise bis 30.09.2025 auf vier Viertelstunden verteilt
- Prüfungen bestanden: keine Duplikate, jeder Tag mit 92, 96 oder 100 Viertelstunden
- Einzige Abweichung: 23.11.2026, weil die Lastdaten dort enden
- Gemeinsamer Zeitraum: 01.01.2023 – 31.10.2026

## Batterieparameter

Parameter des Tesla Megapack 2 XL, 2-Hour (1927 kW / 3854 kWh, Datenblatt Rev. 1.5.1 vom 10.02.2023), normiert auf 1 MW / 2 MWh. Alle Werte mit Quelle stehen in `config.yaml`.

| Parameter | Wert |
| --- | --- |
| Wirkungsgrad am Netz (voller Zyklus) | 92,0 % |
| Entladetiefe | 100 % |
| Zyklenlebensdauer | 4.000 (Spanne 3.000–5.000) |
| Alterungskosten | 15,04 €/MWh (Spanne 12,03–20,05) |

## Methode

- Gemischt-ganzzahliges lineares Programm (MILP) in Pyomo, gelöst mit HiGHS
- Je Viertelstunde: Laden, Entladen, Ladezustand und ein Schalter, der gleichzeitiges Laden und Entladen verhindert
- Ziel: Erlös aus dem Day-Ahead-Handel minus Alterungskosten
- Jeder Liefertag wird einzeln optimiert, Start und Ende bei 50 % Ladezustand
- Perfekte Voraussicht: Das Modell kennt die Preise des Tages; das ergibt die Obergrenze für spätere Prognose-Strategien

## Annahmen und Grenzen

- Zyklenzahl stammt aus einer Sekundärquelle (energy-storage.news), deshalb als Spanne gerechnet
- Nur zyklische Alterung, linear im Durchsatz
- Zellpreis als Weltmittel (BNEF 2025); Europa-Aufschlag nur in der Sensitivität
- Preisnehmer: Die Batterie beeinflusst den Marktpreis nicht
- Perfekte Voraussicht in Schritt 5, also eine Obergrenze und kein realistischer Erlös
- Jeder Tag einzeln mit 50 % Ladezustand am Anfang und Ende; das Modell verkauft deshalb morgens oft die Startenergie und kauft sie abends zurück, ein realer Betreiber plant über Mitternacht hinweg
- Stundenprodukte vor dem 01.10.2025 als vier gleiche Viertelstundenpreise modelliert
- Vollzyklen = entladene Energie ÷ nutzbare Kapazität
