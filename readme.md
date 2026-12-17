# Techno-ökonomische Modellierung eines Batteriespeichers am deutschen Strommarkt

Das Ziel dieses Projekts ist es, folgende Frage zu beantworten: Wie viel verdient ein Batteriespeicher mit 1 MW / 2 MWh am deutschen Strommarkt, wenn er Day-Ahead-Handel und Regelleistung gemeinsam optimiert, nur mit Prognosen bietet und seine Alterung einpreist?

## Projektstand

Aktuell in Arbeit. Bisher nur Day-Ahead-Handel, Regelleistung folgt in Schritt 8.

- [x] Schritt 1: Daten laden, prüfen und in DuckDB speichern
- [x] Schritt 2: Batterieparameter und Alterungskosten
- [x] Schritt 3: Optimierungsmodell
- [x] Schritt 4: Automatische Tests des Modells
- [x] Schritt 5: Rückrechnung mit perfekter Voraussicht
- [x] Schritt 6: Sensitivität der Alterungskosten
- [x] Schritt 7: Preisprognose und rollierender Backtest (naive Prognosen, Gradient Boosting mit und ohne Wetter, Tests gegen Datenleck)
- [ ] Schritte 8–10

## Ergebnisse (Stand: nur Day-Ahead)

Gewinn nach Alterungskosten in € pro MW und Jahr, 08.01.2023 bis 31.10.2026:

| Jahr | Perfekte Voraussicht | Naiv D-1 (Vortag) | Naiv D-7 (Vorwoche) | GBM ohne Wetter | GBM mit Wetter |
| --- | --- | --- | --- | --- | --- |
| 2023 | 51.192 | 37.241 | 39.581 | – | – |
| 2024 | 61.775 | 46.599 | 48.742 | 48.194 | – |
| 2025 | 74.329 | 58.443 | 59.949 | 60.664 | 63.660 |
| 2026* | 103.120 | 84.439 | 83.495 | 83.605 | 86.468 |

Erfassungsquote (Gewinn mit Prognose ÷ Gewinn bei perfekter Voraussicht) und mittlerer Prognosefehler (MAE in €/MWh):

| Jahr | Quote D-1 | Quote D-7 | Quote GBM ohne Wetter | Quote GBM mit Wetter | MAE D-1 | MAE D-7 | MAE GBM ohne Wetter | MAE GBM mit Wetter |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2023 | 72,7 % | 77,3 % | – | – | 26,7 | 32,8 | – | – |
| 2024 | 75,4 % | 78,9 % | 78,0 % | – | 27,8 | 32,8 | 23,3 | – |
| 2025 | 78,6 % | 80,7 % | 81,6 % | 85,6 % | 26,1 | 33,0 | 22,9 | 17,5 |
| 2026* | 81,9 % | 81,0 % | 81,1 % | 83,9 % | 33,2 | 42,6 | 30,6 | 25,3 |

*Januar bis Oktober, auf 365 Tage hochgerechnet. GBM = Gradient Boosting; ohne Wetter ab 2024, mit Wetter ab 2025 (12 Monate Training vorher nötig, Wetterarchiv ab 2024).

![Erfassungsquote aller Strategien](abbildungen/prognose_quote_strategien.png)

**Wichtigste Erkenntnisse:**

- Schon eine naive Prognose erreicht 73–82 % des Gewinns bei perfekter Voraussicht; die Quote steigt von Jahr zu Jahr.
- Ein kleinerer Prognosefehler bringt nicht automatisch mehr Gewinn: D-1 hat einen kleineren mittleren Fehler (MAE) als D-7, verdient 2023–2025 aber weniger. Gradient Boosting ohne Wetter ist deutlich genauer als beide naiven Prognosen, verdient aber kaum mehr. Für einen Speicher zählt, ob die Reihenfolge der Preise im Tag stimmt, nicht ihre genaue Höhe.
- Erst die Wetterprognose bringt spürbar mehr Gewinn: 2025 rund 3.000 € pro MW mehr als die beste Strategie ohne Wetter (85,6 % statt 81,6 %), 2026 rund 2.000 € (83,9 % statt 81,9 %). Der Wert liegt in der Information über Wind und Sonne, nicht im Modell allein. Belegt ist das bisher nur für 22 Testmonate.
- Mit Wetter handelt der Speicher gezielter, nicht mehr: 2026 fährt er mit 574 Vollzyklen die wenigsten aller Strategien und verdient trotzdem am meisten.
- D-1 versagt montags (Prognose aus dem Sonntag) und samstags (Prognose aus dem Freitag).
- Der Tagesgewinn hängt fast nur am Preisspread des Tages (Korrelation 0,96); die besten 10 % der Tage bringen 27 % des Gewinns.
- Alterung mit den echten Kosten einzupreisen bringt den höchsten Gewinn (siehe unten). Der Speicher fährt dann aber 560–620 Vollzyklen pro Jahr, mehr als doppelt so viele, wie die Garantie hergibt (4.000 Zyklen in 15 Jahren ≈ 267 pro Jahr).

![Prognosefehler gegen Erfassungsquote](abbildungen/prognose_fehler_gegen_quote.png)

**Ein Beispieltag:** Am Montag, 23.02.2026, erwartet die D-1-Prognose (Sonntag) keine Morgenspitze. Der Speicher lädt deshalb morgens teuer und ist mittags noch voll, als der Preis fast auf null fällt. Das Modell mit Wetter sieht beide Spitzen kommen: Gewinn 176 € statt 0 € (perfekte Voraussicht: 219 €).

![Beispieltag](abbildungen/prognose_beispieltag.png)

**Sensitivität der Alterungskosten** (perfekte Voraussicht): Das Modell plant mit verschiedenen k, bewertet wird immer mit den echten Alterungskosten von 15,04 €/MWh.

| Eingeplantes k in €/MWh | Vollzyklen pro Jahr | Gewinn nach echten Alterungskosten |
| --- | --- | --- |
| 0 | 863 | 65.605 € |
| 15,04 (Datenblatt) | 578 | 71.212 € |
| 60 | 267 | 59.454 € |

- Das Optimum ist flach: Zwischen k = 10 und k = 20 unterscheidet sich der Gewinn um weniger als 0,5 %. Die Unsicherheit bei der Zyklenzahl kostet also kaum etwas.
- Das Garantiebudget einzuhalten kostet rund 11.800 € pro MW und Jahr (17 %).

![Sensitivität der Alterungskosten](abbildungen/sensitivitaet_alterung.png)

Weitere Grafiken in `abbildungen/`: Monatsgewinne, Gewinn gegen Tagesspread, typischer Tagesablauf, Gewinn nach Wochentag, Verteilung der Tagesgewinne, Gewinn der naiven Prognosen je Jahr, Erfassungsquote der naiven Prognosen je Wochentag.

## Projektstruktur

| Datei / Ordner | Inhalt |
| --- | --- |
| `wetter_download.py` | Lädt die Wetterprognosen von Open-Meteo herunter (einmalig) |
| `data.py` | Rohdaten laden, prüfen und in DuckDB speichern |
| `params.py` | Batterieparameter einlesen und abgeleitete Werte berechnen |
| `model.py` | Optimierungsmodell: Fahrplan und Gewinn für einen Tag |
| `test_model.py` | Automatische Tests des Modells mit pytest |
| `test_features.py` | Automatische Tests gegen Datenleck und auf plausible Prognoseergebnisse |
| `rueckrechnung.py` | Rechnet alle Tage 2023–2026 mit perfekter Voraussicht |
| `rueckrechnung_auswertung.py` | Jahreswerte und Grafiken zur Rückrechnung |
| `sensitivitaet.py` | Rückrechnung für verschiedene Alterungskosten k |
| `sensitivitaet_auswertung.py` | Auswertung und Grafik zur Sensitivität |
| `prognose.py` | Rollierender Backtest mit naiven Prognosen (D-1, D-7) |
| `merkmale.py` | Merkmale für die Preisprognose: Kalender, Vortages- und Vorwochenpreise, Lastprognose, Wetter |
| `prognose_gbm.py` | Gradient Boosting mit und ohne Wetter, rollierend trainiert, und Backtest |
| `prognose_auswertung.py` | Vergleich aller Strategien: Erfassungsquote, Prognosefehler und Grafiken |
| `config.yaml` | Batterieparameter mit Quellen |
| `abbildungen/` | Alle Grafiken |
| `datasets/` | Rohdaten, nicht im Repository |
| `data/` | Wird erzeugt: DuckDB-Datei und Ergebnistabellen |

## Ausführen

- Python 3.15 mit den Paketen `pandas`, `duckdb`, `pyyaml`, `pyomo`, `highspy`, `pytest`, `matplotlib`, `scikit-learn`, `holidays`
- Rohdaten zuerst herunterladen (siehe Datenquellen) und in `datasets/` ablegen; Wetterprognosen mit `python wetter_download.py` (Internet nötig, einige Minuten)
- Daten aufbereiten: `python data.py`
- Batterieparameter prüfen: `python params.py`
- Testen: `pytest` (Modelltests laufen ohne Daten; die Tests in `test_features.py` brauchen die erzeugten Dateien in `data/` und die Wetterdateien in `datasets/`, also erst nach den Rechnungen unten ausführen)
- Perfekte Voraussicht: `python rueckrechnung.py` (einige Minuten), danach `python rueckrechnung_auswertung.py`
- Sensitivität: `python sensitivitaet.py` (etwa eine Stunde), danach `python sensitivitaet_auswertung.py`
- Naive Prognosen: `python prognose.py`
- Gradient Boosting: `python merkmale.py`, danach `python prognose_gbm.py` (einige Minuten)
- Vergleich aller Strategien: `python prognose_auswertung.py`

## Datenquellen

| Datensatz | Quelle | Einstellung | Zeitraum | Abruf | Lizenz |
| --- | --- | --- | --- | --- | --- |
| Day-Ahead-Preise DE-LU | [Energy-Charts API (Fraunhofer ISE)](https://api.energy-charts.info/price) | Gebotszone DE-LU, JSON | 01.01.2023 – 31.10.2026 | 25.11.2026 | CC BY 4.0, Bundesnetzagentur \| SMARD.de |
| Realisierter Stromverbrauch | [SMARD Downloadcenter](https://www.smard.de/home/downloadcenter/download-marktdaten/) | Stromverbrauch → Realisierter Stromverbrauch, Viertelstunde, CSV | 01.01.2023 – 23.11.2026, 10:00 | 25.11.2026 | CC BY 4.0, Bundesnetzagentur \| SMARD.de |
| Prognostizierter Stromverbrauch | [SMARD Downloadcenter](https://www.smard.de/home/downloadcenter/download-marktdaten/) | Stromverbrauch → Prognostizierter Stromverbrauch, Marktgebiet DE/LU, Viertelstunde, CSV (englisch) | 01.01.2023 – 16.12.2026 | 16.12.2026 | CC BY 4.0, Bundesnetzagentur \| SMARD.de |
| Wetterprognosen | [Open-Meteo Previous Runs API](https://open-meteo.com/en/docs/previous-runs-api) | 6 Standorte, Wind 100 m, Globalstrahlung, Temperatur 2 m, jeweils `_previous_day2`, stündlich, UTC (`wetter_download.py`) | 01.01.2024 – 31.10.2026 | 16.12.2026 | CC BY 4.0, Weather data by [Open-Meteo.com](https://open-meteo.com/) |
| Feiertage | Python-Paket [holidays](https://pypi.org/project/holidays/) | Deutschland, nur bundesweite Feiertage | 2023–2026 | – | MIT |

## Datenaufbereitung

- Alle Zeitstempel in UTC; Stundenpreise bis 30.09.2025 auf vier Viertelstunden verteilt
- Prüfungen bestanden: keine Duplikate, jeder Tag mit 92, 96 oder 100 Viertelstunden
- Einzige Abweichung: 23.11.2026, weil die Lastdaten dort enden
- Gemeinsamer Zeitraum: 01.01.2023 – 31.10.2026
- Lastprognose: Am 13.03.2023 und 31.08.2023 fehlen bei SMARD alle Werte, an den Tagen der Zeitumstellung 29.10.2023 und 27.10.2024 je 4 Viertelstunden; die Lücken bleiben leer
- Lastprognose und tatsächliche Last weichen je Jahr um höchstens 0,7 % voneinander ab
- Wetterprognosen: vollständig ab 20.01.2024 (Strahlung, Temperatur) bzw. 17.02.2024 (Wind), danach ohne Lücken; am 17.02.2024 fehlt Emsland 6 Stunden länger, der Wind wird dort aus 3 statt 4 Standorten gemittelt
- Wetter je Viertelstunde: Wind und Temperatur sind Momentanwerte und gelten für ihre Stunde; die Strahlung ist ein Mittel über die vorangehende Stunde, deshalb gilt der Wert von 13:00 für 12:00–12:45
- Merkmale: Wind als Mittel der 4 Nordstandorte, Strahlung und Temperatur als Mittel aller 6 Standorte

## Batterieparameter

Parameter des Tesla Megapack 2 XL, 2-Hour (1927 kW / 3854 kWh, Datenblatt Rev. 1.5.1 vom 10.02.2023), normiert auf 1 MW / 2 MWh. Alle Werte mit Quelle stehen in `config.yaml`.

| Parameter | Wert |
| --- | --- |
| Wirkungsgrad am Netz (voller Zyklus) | 92,0 % |
| Entladetiefe | 100 % |
| Zyklenlebensdauer | 4.000 (Spanne 3.000–5.000) |
| Garantie | 15 Jahre |
| Alterungskosten | 15,04 €/MWh (Spanne 12,03–20,05) |

## Methode

- Gemischt-ganzzahliges lineares Programm (MILP) in Pyomo, gelöst mit HiGHS
- Je Viertelstunde: Laden, Entladen, Ladezustand und ein Schalter, der gleichzeitiges Laden und Entladen verhindert
- Ziel: Erlös aus dem Day-Ahead-Handel minus Alterungskosten
- Jeder Liefertag wird einzeln optimiert, Start und Ende bei 50 % Ladezustand
- Perfekte Voraussicht: Das Modell kennt die Preise des Tages; das ergibt die Obergrenze für die Prognose-Strategien
- Alterungskosten k: Packpreis ÷ Zyklenlebensdauer = Kosten je entladener MWh; in der Sensitivität von 0 bis 60 €/MWh variiert
- Rollierender Backtest mit Prognose: Fahrplan mit der Prognose planen, danach mit den echten Preisen abrechnen
- Naive Prognosen: Preis derselben Uhrzeit am Vortag (D-1) bzw. vor einer Woche (D-7); Zuordnung über die Uhrzeit, damit Tage mit Zeitumstellung (92 oder 100 Viertelstunden) richtig behandelt werden
- Für den Liefertag D wird nur verwendet, was am Vortag um 12:00 Uhr (Gebotsschluss) bekannt ist
- Gradient Boosting (`HistGradientBoostingRegressor`, scikit-learn, Standardeinstellungen) sagt den Preis je Viertelstunde vorher. Merkmale: Stunde, Viertelstunde, Wochentag, Monat, Feiertag, Preis derselben Uhrzeit am Vortag und vor einer Woche, Lastprognose; in der Variante mit Wetter zusätzlich Wind, Strahlung und Temperatur
- Wetter nur als Prognose, die 48 Stunden vor dem jeweiligen Zeitpunkt erstellt wurde (`_previous_day2`), also sicher vor Gebotsschluss
- Training rollierend: Für jeden Testmonat lernt das Modell aus allen Monaten davor, nie zufällig aufgeteilt; fester Zufallswert (`random_state=0`) für reproduzierbare Ergebnisse
- Tests gegen Datenleck (`test_features.py`): Kein Prognose-Fahrplan verdient an irgendeinem Tag mehr als die perfekte Voraussicht (mathematisch ausgeschlossen, sonst Leck oder Rechenfehler); der Vortagespreis stimmt mit der Datenbank überein (Stichprobe); alle Wetterdaten sind 48-Stunden-Prognosen; keine Residuallast unter den Merkmalen

## Annahmen und Grenzen

- Zyklenzahl stammt aus einer Sekundärquelle (energy-storage.news), deshalb als Spanne gerechnet
- Nur zyklische Alterung, linear im Durchsatz
- Zellpreis als Weltmittel (BNEF 2025); Europa-Aufschlag nur in der Sensitivität
- Preisnehmer: Die Batterie beeinflusst den Marktpreis nicht
- Perfekte Voraussicht ist eine Obergrenze und kein realistischer Erlös
- Jeder Tag einzeln mit 50 % Ladezustand am Anfang und Ende; das Modell verkauft deshalb morgens oft die Startenergie und kauft sie abends zurück, ein realer Betreiber plant über Mitternacht hinweg
- Stundenprodukte vor dem 01.10.2025 als vier gleiche Viertelstundenpreise modelliert
- Vollzyklen = entladene Energie ÷ nutzbare Kapazität
- Jahreswerte = Tagesmittel × 365; 2026 umfasst nur Januar bis Oktober und ist hochgerechnet
- Der Fahrplan wird als preisunabhängiges Gebot ausgeführt; echte Gebote sind Preis-Mengen-Kurven
- Gibt eine Prognose mehreren Fahrplänen denselben erwarteten Gewinn, wählt der Löser einen davon; mit echten Preisen abgerechnet ergibt das Abweichungen von unter 0,1 % im Jahr
- Die prognostizierte Residuallast von SMARD wird nicht verwendet: Sie enthält die Wind- und PV-Prognose der Netzbetreiber, die erst bis 18:00 Uhr am Vortag veröffentlicht sein muss, also nach Gebotsschluss
- Wetter an 6 Standorten bildet das Wettergeschehen in Deutschland nur grob ab
- Nur bundesweite Feiertage; regionale wie Fronleichnam oder Allerheiligen fehlen
- Gradient Boosting mit Standardeinstellungen, ohne Abstimmung der Modellparameter
- Der Vorteil der Wetterprognose ist nur für 22 Testmonate (Januar 2025 bis Oktober 2026) belegt
- MAE der naiven Prognosen als Mittel der Tageswerte, beim Gradient Boosting als Mittel aller Viertelstunden; der Unterschied ist vernachlässigbar
- Die Tests gegen Datenleck prüfen bekannte Regeln und eine notwendige Bedingung, sie beweisen nicht, dass es kein Leck gibt; ein strengerer Test (Merkmale einmal mit allen Daten und einmal mit am Vortag um 12:00 Uhr abgeschnittenen Daten bauen und vergleichen) ist noch nicht umgesetzt
