# Techno-ökonomische Modellierung eines Batteriespeichers am deutschen Strommarkt

**English version:** [README.en.md](README.en.md)

**Frage:** Wie viel verdient ein Batteriespeicher mit 1 MW / 2 MWh im deutschen Day-Ahead-Handel, wenn er nur mit Prognosen bietet und seine Alterung einpreist?

**Ergebnis:** Mit der besten Prognose (Gradient Boosting mit Wetterprognose) verdient der Speicher nach Alterungskosten 2025 rund 63.700 € pro MW, 2026 hochgerechnet rund 86.500 €. Das sind 86 % bzw. 84 % dessen, was bei perfekter Voraussicht möglich wäre; einfache Prognosen aus Vortag oder Vorwoche erreichen 73 bis 82 %. Einen deutlichen Vorteil gegenüber einfachen Prognosen bringt nur die Wetterprognose: 2025 rund 3.000 €, 2026 rund 2.000 € pro MW mehr als die beste Strategie ohne Wetter. Ein Gradient-Boosting-Modell ohne Wetter ist zwar genauer als die einfachen Prognosen, verdient aber nicht systematisch mehr.

![Erfassungsquote aller Strategien](abbildungen/prognose_quote_strategien.png)

## Ergebnisse

Gewinn nach Alterungskosten in € pro MW und Jahr, in Klammern die Erfassungsquote (Anteil am Gewinn bei perfekter Voraussicht):

| Jahr | Perfekte Voraussicht | Naiv D-1 | Naiv D-7 | GBM ohne Wetter | GBM mit Wetter |
| --- | --- | --- | --- | --- | --- |
| 2023 | 51.192 | 37.241 (72,7 %) | 39.581 (77,3 %) | – | – |
| 2024 | 61.775 | 46.599 (75,4 %) | 48.742 (78,9 %) | 48.194 (78,0 %) | – |
| 2025 | 74.329 | 58.443 (78,6 %) | 59.949 (80,7 %) | 60.664 (81,6 %) | 63.660 (85,6 %) |
| 2026* | 103.120 | 84.439 (81,9 %) | 83.495 (81,0 %) | 83.605 (81,1 %) | 86.468 (83,9 %) |

Gewinn = Day-Ahead-Erlös minus Alterungskosten, also ein Deckungsbeitrag vor Netzentgelten, Betriebs- und Wartungskosten, Handelskosten und Investition. Vergleichszeitraum 08.01.2023–31.10.2026. *2026: Januar bis Oktober, auf 365 Tage hochgerechnet; weil November und Dezember fehlen, kann die Hochrechnung saisonal verzerrt sein. Naiv D-1 / D-7: Preis derselben Uhrzeit am Vortag bzw. vor einer Woche. GBM: Gradient Boosting (Gradient Boosting Machine), ohne Wetter ab 2024, mit Wetter ab 2025 getestet.

### Genauer heißt nicht profitabler

Mittlerer Prognosefehler (MAE, €/MWh) / Rangkorrelation ρ (Spearman, je Tag berechnet und gemittelt):

| Jahr | D-1 | D-7 | GBM ohne Wetter | GBM mit Wetter |
| --- | --- | --- | --- | --- |
| 2023 | 26,7 / 0,71 | 32,8 / 0,76 | – | – |
| 2024 | 27,8 / 0,72 | 32,8 / 0,76 | 23,3 / 0,77 | – |
| 2025 | 26,1 / 0,77 | 33,0 / 0,78 | 22,9 / 0,83 | 17,5 / 0,88 |
| 2026* | 33,2 / 0,81 | 42,6 / 0,82 | 30,6 / 0,84 | 25,3 / 0,88 |

- **D-1 gegen D-7:** D-1 hat den kleineren Fehler, verdient 2023–2025 aber weniger. Montags (Prognose aus dem Sonntag) erreicht D-1 nur 57,5 % des möglichen Gewinns, samstags (aus dem Freitag) 70,4 %.
- **Gradient Boosting ohne Wetter** hat in jedem Jahr den kleinsten Fehler und die beste Rangkorrelation der Strategien ohne Wetter. Mehr als die beste naive Prognose verdient es aber nur 2025 (+715 €), 2024 (−548 €) und 2026 (−834 €) weniger, und es ist an etwa der Hälfte der Tage besser. Einen systematischen Vorteil gibt es also nicht. Eine plausible Erklärung: Das Modell ist auf einen kleinen Durchschnittsfehler trainiert und glättet dabei Preisspitzen. Für einen 2-Stunden-Speicher zählen aber vor allem die wenigen billigsten und teuersten Viertelstunden des Tages, und die misst weder der MAE noch ρ.
- **Gradient Boosting mit Wetter** verdient 2025 rund 3.000 € und 2026 rund 2.000 € pro MW mehr als die jeweils beste Strategie ohne Wetter, 2026 mit den wenigsten Vollzyklen aller Strategien (574). Der Mehrwert liegt in der Information über Wind und Sonne. Belegt ist er für 22 Testmonate.

![Prognosefehler gegen Erfassungsquote](abbildungen/prognose_fehler_gegen_quote.png)

### Alterung und Garantie

Das Modell plant mit unterschiedlichen Alterungskosten k, bewertet wird immer mit den echten Kosten von 15,04 €/MWh (perfekte Voraussicht):

| Eingeplantes k in €/MWh | Vollzyklen pro Jahr | Gewinn nach echten Alterungskosten |
| --- | --- | --- |
| 0 | 863 | 65.605 € |
| 15,04 (Datenblatt) | 578 | 71.211 € |
| 60 | 267 | 59.454 € |

- Mit den echten Kosten zu planen bringt den höchsten Gewinn. Das Optimum ist flach: Zwischen k = 10 und k = 20 unterscheidet sich der Gewinn um weniger als 0,5 %.
- Der Speicher fährt dann rund 560–620 Vollzyklen pro Jahr, mehr als doppelt so viele, wie die Garantie hergibt (4.000 Zyklen in 15 Jahren ≈ 267 pro Jahr). Das Garantiebudget einzuhalten kostet rund 11.800 € pro MW und Jahr (17 %).

![Sensitivität der Alterungskosten](abbildungen/sensitivitaet_alterung.png)

### Weitere Befunde

- Der Tagesgewinn hängt fast nur am Preisspread des Tages (Korrelation 0,96); die besten 10 % der Tage bringen 27 % des Gewinns.
- Beispieltag Montag, 23.02.2026: Die D-1-Prognose (Sonntag) erwartet keine Morgenspitze, der Speicher lädt morgens teuer und ist mittags noch voll, als der Preis fast auf null fällt. Gewinn: D-1 0 €, Gradient Boosting mit Wetter 176 €, perfekte Voraussicht 219 € ([Grafik](abbildungen/prognose_beispieltag.png)).

### Plausibilität: Vergleich mit Modo Energy

Modo Energy veröffentlicht einen simulierten Benchmark für deutsche 2-Stunden-Speicher (ME vBESS DE). Er rechnet ebenfalls mit perfekter Voraussicht, optimiert aber Day-Ahead, Intraday, FCR und aFRR gemeinsam, nimmt 88 % Wirkungsgrad und höchstens 1,5 Zyklen pro Tag an, zieht keine Alterung ab und multipliziert das Ergebnis mit einem Kalibrierfaktor von 0,8. Vergleichbar ist deshalb nur die Größenordnung (€ pro MW und Jahr, Monatswerte hochgerechnet):

| Monat | Dieses Projekt: Day-Ahead, perfekte Voraussicht, Erlös vor Alterung | Modo: gesamt | Modo: davon Day-Ahead |
| --- | --- | --- | --- |
| Oktober 2026 | 127.000 | 149.000 | 47.000 |
| Oktober 2025 | 109.000 | 294.000 | – |

Der Day-Ahead-Erlös dieses Projekts liegt unter Modos Gesamterlös, wie erwartet, weil Intraday und Regelleistung fehlen. Er liegt über Modos Day-Ahead-Anteil, was zur Richtung der Unterschiede passt: Bei Modo reserviert der Speicher Leistung für Regelleistung, handelt höchstens 1,5 Zyklen pro Tag statt hier rund 2 in diesen Monaten und rechnet mit niedrigerem Wirkungsgrad und Kalibrierfaktor. Ein exakter Abgleich ist das nicht.

Quellen: Modo Energy, [German BESS revenues fell to €149k/MW/yr in October 2026](https://modoenergy.com/research/en/germany-bess-benchmark-report-revenues-wind-autumn-drop-ancillary-saturation) (05.11.2026); [Methodik ME vBESS DE](https://modoenergy.com/benchmarking/methodology/germany) (abgerufen 29.12.2026).

## Projektstand und nächste Schritte

- [x] Schritt 1: Daten laden, prüfen und in DuckDB speichern
- [x] Schritt 2: Batterieparameter und Alterungskosten
- [x] Schritt 3: Optimierungsmodell (MILP)
- [x] Schritt 4: Automatische Tests des Modells
- [x] Schritt 5: Rückrechnung mit perfekter Voraussicht
- [x] Schritt 6: Sensitivität der Alterungskosten
- [x] Schritt 7: Preisprognose und rollierender Backtest (naive Prognosen, Gradient Boosting mit und ohne Wetter, Tests gegen Datenleck)
- [ ] Schritt 8: Regelleistung (FCR, aFRR) gemeinsam mit dem Day-Ahead-Handel
- [x] Schritt 9: Plausibilitätsprüfung (Abgleich mit Modo Energy)
- [x] Schritt 10: Dokumentation und Reproduzierbarkeit (`requirements.txt`, README)

**Nächste Schritte:**

1. **Regelleistung (Schritt 8):** FCR und aFRR gemeinsam mit dem Day-Ahead-Handel optimieren, mit dreistufigem Prognose-Backtest entlang der Auktionsreihenfolge (FCR, aFRR, Day-Ahead). Damit wäre die ursprüngliche Frage vollständig beantwortet, die neben dem Day-Ahead-Handel auch die Regelleistung umfasst.
2. **Investitionsrechnung:** Kapitalwert und Rendite über 15 Jahre auf Basis der Gewinne mit Prognose.
3. **Strengerer Datenleck-Test:** Merkmale einmal mit allen Daten und einmal mit am Vortag um 12:00 Uhr abgeschnittenen Daten bauen und vergleichen.

## Methode

- Gemischt-ganzzahliges lineares Programm (MILP) in Pyomo, gelöst mit HiGHS. Je Viertelstunde: Laden, Entladen, Ladezustand und ein Schalter, der gleichzeitiges Laden und Entladen verhindert. Ziel: Erlös am Day-Ahead-Markt minus Alterungskosten. Jeder Liefertag wird einzeln optimiert, Start und Ende bei 50 % Ladezustand.
- Batterie: Tesla Megapack 2 XL, 2 Stunden (Datenblatt Rev. 1.5.1, 10.02.2023), normiert auf 1 MW / 2 MWh; Wirkungsgrad am Netz 92 % je vollem Zyklus, Entladetiefe 100 %, Garantie 15 Jahre. Alle Werte mit Quelle in `config.yaml`.
- Alterungskosten k = Packpreis ÷ Zyklenlebensdauer = 70 $/kWh (BNEF, 09.12.2025) ÷ 1,1637 $/€ ÷ 4.000 Zyklen = 15,04 € je entladener MWh (Spanne 12,03–20,05 €/MWh bei 3.000–5.000 Zyklen).
- Rollierender Backtest: Fahrplan mit der Prognose planen, danach mit den echten Preisen abrechnen. Für den Liefertag D wird nur verwendet, was am Vortag um 12:00 Uhr (Gebotsschluss) bekannt ist.
- Gradient Boosting (`HistGradientBoostingRegressor`, scikit-learn, Standardeinstellungen). Merkmale: Stunde, Viertelstunde, Wochentag, Monat, Feiertag, Preis derselben Uhrzeit am Vortag und vor einer Woche, Lastprognose; mit Wetter zusätzlich Wind, Globalstrahlung und Temperatur als 48-Stunden-Prognose. Training rollierend: Für jeden Testmonat lernt das Modell aus allen Monaten davor.
- Tests (`pytest`): sechs Modelltests mit bekannten Lösungen und Zufallspreisen (Energiebilanz, Ladezustand in den Grenzen, Durchsatz sinkt mit steigenden Alterungskosten) sowie vier Tests gegen Datenleck (kein Prognose-Fahrplan verdient an einem Tag mehr als die perfekte Voraussicht, Vortagespreis gegen Datenbank, nur 48-Stunden-Wetterprognosen, keine Residuallast unter den Merkmalen).
- Teile der Datenanalyse und die Datenbereinigung wurden mit Claude Code durchgeführt.

## Daten

| Datensatz | Quelle | Zeitraum | Abruf | Lizenz |
| --- | --- | --- | --- | --- |
| Day-Ahead-Preise DE-LU | [Energy-Charts API (Fraunhofer ISE)](https://api.energy-charts.info/price) | 01.01.2023 – 31.10.2026 | 25.11.2026 | CC BY 4.0, Bundesnetzagentur \| SMARD.de |
| Realisierter Stromverbrauch | [SMARD Downloadcenter](https://www.smard.de/home/downloadcenter/download-marktdaten/), Viertelstunde | 01.01.2023 – 23.11.2026 | 25.11.2026 | CC BY 4.0, Bundesnetzagentur \| SMARD.de |
| Prognostizierter Stromverbrauch | [SMARD Downloadcenter](https://www.smard.de/home/downloadcenter/download-marktdaten/), Marktgebiet DE/LU, Viertelstunde | 01.01.2023 – 16.12.2026 | 16.12.2026 | CC BY 4.0, Bundesnetzagentur \| SMARD.de |
| Wetterprognosen | [Open-Meteo Previous Runs API](https://open-meteo.com/en/docs/previous-runs-api), 6 Standorte, `_previous_day2`, stündlich | 01.01.2024 – 31.10.2026 | 16.12.2026 | CC BY 4.0, Weather data by [Open-Meteo.com](https://open-meteo.com/) |
| Feiertage | Python-Paket [holidays](https://pypi.org/project/holidays/), nur bundesweite | 2023–2026 | – | MIT |

- Alle Zeitstempel in UTC; Stundenpreise bis 30.09.2025 auf vier gleiche Viertelstunden verteilt. Prüfungen: keine Duplikate, jeder Tag mit 92, 96 oder 100 Viertelstunden.
- Lastprognose: Am 13.03.2023 und 31.08.2023 fehlen bei SMARD alle Werte, an den Umstellungstagen 29.10.2023 und 27.10.2024 je 4 Viertelstunden; die Lücken bleiben leer.
- Wetter: vollständig ab 20.01.2024 (Strahlung, Temperatur) bzw. 17.02.2024 (Wind). Wind als Mittel der 4 Nordstandorte, Strahlung und Temperatur als Mittel aller 6. Die Strahlung ist ein Mittel über die vorangehende Stunde und wird deshalb um eine Stunde verschoben zugeordnet.
- Die prognostizierte Residuallast von SMARD wird nicht verwendet: Sie enthält die Wind- und PV-Prognose der Netzbetreiber, die erst bis 18:00 Uhr am Vortag veröffentlicht sein muss, also nach Gebotsschluss.

## Annahmen und Grenzen

- Preisnehmer: Die Batterie beeinflusst den Marktpreis nicht. Der Fahrplan wird als preisunabhängiges Gebot ausgeführt.
- Jeder Tag einzeln mit 50 % Ladezustand am Anfang und Ende; ein realer Betreiber plant über Mitternacht hinweg.
- Nur zyklische Alterung, linear im Durchsatz. Die Zyklenzahl stammt aus einer Sekundärquelle zum Nachfolgemodell Megapack 3 und wird deshalb als Spanne gerechnet. Packpreis als Weltmittel (BNEF 2025).
- Stundenprodukte vor dem 01.10.2025 als vier gleiche Viertelstundenpreise modelliert.
- Jahreswerte = Tagesmittel × 365; 2026 umfasst nur Januar bis Oktober.
- Gradient Boosting mit Standardeinstellungen; Wetter an 6 Standorten bildet das Wetter in Deutschland nur grob ab; nur bundesweite Feiertage.
- Gibt eine Prognose mehreren Fahrplänen denselben erwarteten Gewinn, wählt der Löser einen davon; das ändert die Jahreswerte um weniger als 0,1 %.
- Die Tests gegen Datenleck prüfen bekannte Regeln und eine notwendige Bedingung, sie beweisen nicht, dass es kein Leck gibt.

## Ausführen

```bash
python3.15 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest test_model.py          # Modelltests, laufen ohne Daten
```

Rohdaten herunterladen (siehe Daten) und in `datasets/` ablegen, dann der Reihe nach:

1. `python wetter_download.py` (Internet nötig, einige Minuten) und `python data.py`
2. Perfekte Voraussicht: `python rueckrechnung.py`, dann `python rueckrechnung_auswertung.py`
3. Sensitivität: `python sensitivitaet.py` (etwa eine Stunde), dann `python sensitivitaet_auswertung.py`
4. Naive Prognosen: `python prognose.py`
5. Gradient Boosting: `python merkmale.py`, dann `python prognose_gbm.py`
6. Vergleich aller Strategien: `python prognose_auswertung.py`
7. Alle Tests inklusive Datenleck: `pytest`

## Projektstruktur

| Datei | Inhalt |
| --- | --- |
| `config.yaml`, `params.py` | Batterieparameter mit Quellen, abgeleitete Werte |
| `data.py`, `wetter_download.py` | Rohdaten laden, prüfen und in DuckDB speichern |
| `model.py` | Optimierungsmodell für einen Tag |
| `rueckrechnung.py`, `rueckrechnung_auswertung.py` | Perfekte Voraussicht für alle Tage, Jahreswerte, Grafiken |
| `sensitivitaet.py`, `sensitivitaet_auswertung.py` | Sensitivität der Alterungskosten |
| `prognose.py` | Rollierender Backtest mit naiven Prognosen |
| `merkmale.py`, `prognose_gbm.py` | Merkmale, Gradient Boosting und Backtest |
| `prognose_auswertung.py` | Vergleich aller Strategien und Grafiken |
| `test_model.py`, `test_features.py` | Modelltests und Tests gegen Datenleck |
| `requirements.txt` | Pakete mit festen Versionen |
| `abbildungen/` | Alle Grafiken |
