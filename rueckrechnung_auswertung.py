import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm

tageswerte = pd.read_csv("data/rueckrechnung_2023-2026_voraussicht.csv", parse_dates=["tag"]) # Tag als Datum sehen

jahre = tageswerte.groupby(tageswerte["tag"].dt.year).agg({"gewinn": "mean", "erloes": "mean", "alterung": "mean", "geladen_mwh": "mean", "entladen_mwh": "mean", "vollzyklen": "mean"})
jahreswerte =jahre * 365 # normiert auf 365 Tage: rechnet 2026 (nur bis 31.10.) aufs Jahr hoch, gleicht das Schaltjahr 2024 aus
jahreswerte = jahreswerte.rename(columns={
    "gewinn": "gewinn_eur_pro_jahr",
    "erloes": "erloes_eur_pro_jahr",
    "alterung": "alterung_eur_pro_jahr",
    "geladen_mwh": "geladen_mwh_pro_jahr",
    "entladen_mwh": "entladen_mwh_pro_jahr",
    "vollzyklen": "vollzyklen_pro_jahr",
}) 
jahreswerte.index.name = "jahr"

print(jahreswerte.round(0).to_string(), len(jahreswerte))

#Printen der Diagramme

# Gemeinsame Einstellungen für alle Grafiken
BLAU = "#257de0"
GRAU = "#666666"
GITTER = "#e5e5e5"
tausender = FuncFormatter(lambda x, _: f"{x:,.0f}".replace(",", "."))   # 12000 -> 12.000

def titel(ax, haupt, unter):
    """Titel (Kernaussage) und kleiner, grauer Untertitel (was gezeigt wird)."""
    ax.set_title(haupt, loc="left", fontsize=13, pad=26)
    ax.text(0, 1.02, unter, transform=ax.transAxes, fontsize=9, color=GRAU)


def ruhig(ax):
    """Gitter hinter die Daten, obere und rechte Rahmenlinie weg."""
    ax.grid(axis="y", color=GITTER)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)


# Grafik 1: Gewinn nach Monat
monate = tageswerte.set_index("tag")["gewinn"].resample("MS").sum()
# print(monate.head(2), len(monate))

fig, ax = plt.subplots(figsize=(10, 4))
ax.bar(monate.index, monate.values, width=20, color="#257de0")

titel(ax, "Die Gewinne steigen von Jahr zu Jahr, mit Spitzen im Sommer.",
                "Monatlicher Gewinn eines 1-MW/2-MWh-Speichers am Day-Ahead-Markt (DE-LU) \n"
                 "bei perfekter Voraussicht, Jan. 2023 bis Okt. 2026.")
ax.set_ylabel("Gewinn in € pro Monat")
ruhig(ax)

fig.savefig("abbildungen/monatsgewinne_voraussicht.png", dpi=150, bbox_inches="tight")

# Grafik 2: Gewinn gegen Tagesspread
r = tageswerte["gewinn"].corr(tageswerte["spread"])   # Korrelation, Wert zwischen -1 und 1
r_text = f"{r:.2f}".replace(".", ",")                 # 0.96 -> 0,96

fig, ax = plt.subplots(figsize=(8, 5))
ax.scatter(tageswerte["spread"], tageswerte["gewinn"], s=10, color=BLAU, alpha=0.4, linewidths=0)
titel(ax, "Der Tagesgewinn folgt fast nur dem Preisspread",
      f"Jeder Punkt ist ein Tag, Jan. 2023 bis Okt. 2026 (Korrelation r = {r_text})")
ax.set_xlabel("Tagesspread: höchster minus niedrigster Preis in €/MWh")
ax.set_ylabel("Gewinn in € pro Tag")
ax.xaxis.set_major_formatter(tausender)
ax.yaxis.set_major_formatter(tausender)
ruhig(ax)
ax.grid(axis="x", color=GITTER)
fig.savefig("abbildungen/gewinn_gegen_spread.png", dpi=150, bbox_inches="tight")


# Grafik 3: Typischer Tagesablauf (Monat x Uhrzeit)
fahrplan = pd.read_csv("data/fahrplan_2023-2026_voraussicht.csv")
zeit = pd.to_datetime(fahrplan["ts_utc"], utc=True).dt.tz_convert("Europe/Berlin")
fahrplan["monat"] = zeit.dt.month
fahrplan["stunde"] = zeit.dt.hour
fahrplan["netto_mw"] = fahrplan["entladen_mw"] - fahrplan["laden_mw"]   # > 0 entladen, < 0 laden

raster = fahrplan.pivot_table(index="monat", columns="stunde", values="netto_mw", aggfunc="mean")

# Zwei Farben mit neutralem Grau in der Mitte: blau = laden, rot = entladen
farben = LinearSegmentedColormap.from_list("laden_entladen", ["#1757ac", "#efefef", "#ec4647"])
grenze = raster.abs().max().max()

fig, ax = plt.subplots(figsize=(10, 5))
bild = ax.imshow(raster, cmap=farben, norm=TwoSlopeNorm(vmin=-grenze, vcenter=0, vmax=grenze), aspect="auto")
titel(ax, "Mittags laden, morgens und abends entladen",
      "Mittlere Leistung je Monat und Uhrzeit (Ortszeit), Jan. 2023 bis Okt. 2026")
ax.set_xticks(range(0, 24, 2))
ax.set_xticklabels([f"{h} Uhr" for h in range(0, 24, 2)], fontsize=8)
ax.set_yticks(range(12))
ax.set_yticklabels(["Jan", "Feb", "Mär", "Apr", "Mai", "Jun", "Jul", "Aug", "Sep", "Okt", "Nov", "Dez"])
leiste = fig.colorbar(bild, ax=ax)
leiste.set_label("mittlere Leistung in MW\n← laden · entladen →")
ax.spines[["top", "right", "left", "bottom"]].set_visible(False)
fig.savefig("abbildungen/tagesablauf.png", dpi=150, bbox_inches="tight") 
# Die Lade-Linie um 23 Uhr, ist das aufladen auf 50 %, dass die Tagesregel erzwingt (README) --> nicht realistisch, aber für die Simulation notwendig. 


# Grafik 4: Gewinn nach Wochentag
wochentage = tageswerte.groupby(tageswerte["tag"].dt.dayofweek)["gewinn"].mean()   # 0 = Montag

fig, ax = plt.subplots(figsize=(8, 4))
ax.bar(["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"], wochentage.values, width=0.6, color=BLAU)
titel(ax, "Werktage bringen mehr als das Wochenende",
      "Mittlerer Gewinn je Wochentag, Jan. 2023 bis Okt. 2026")
ax.set_ylabel("Gewinn in € pro Tag")
ruhig(ax)
fig.savefig("abbildungen/gewinn_nach_wochentag.png", dpi=150, bbox_inches="tight")


# Grafik 5: Wie stark hängt der Gewinn an wenigen Tagen?
sortiert = tageswerte["gewinn"].sort_values(ascending=False).reset_index(drop=True)
anteil_tage = (sortiert.index + 1) / len(sortiert) * 100           # x: Anteil der Tage in %
anteil_gewinn = sortiert.cumsum() / sortiert.sum() * 100          # y: kumulierter Anteil am Gewinn in %
top10 = anteil_gewinn[int(len(sortiert) * 0.1) - 1]

fig, ax = plt.subplots(figsize=(8, 5))
ax.plot(anteil_tage, anteil_gewinn, color=BLAU, linewidth=2)
ax.plot([0, 100], [0, 100], color=GRAU, linestyle="--", linewidth=1)   # wäre jeder Tag gleich gut
ax.scatter([10], [top10], color=BLAU, s=40, zorder=3)
ax.annotate(f"Die besten 10 % der Tage\nbringen {top10:.0f} % des Gewinns",
            xy=(10, top10), xytext=(14, 4), fontsize=9, color=GRAU,
            arrowprops=dict(arrowstyle="-", color=GRAU, linewidth=0.8))
ax.text(62, 52, "wenn jeder Tag gleich viel brächte", fontsize=9, color=GRAU)
titel(ax, "Gute Tage tragen das Geschäft",
      "Kumulierter Anteil am Gewinn, Tage nach Gewinn absteigend sortiert")
ax.set_xlabel("Anteil der Tage in %")
ax.set_ylabel("Anteil am Gesamtgewinn in %")
ax.set_xlim(0, 100)
ax.set_ylim(0, 100)
ruhig(ax)
ax.grid(axis="x", color=GITTER)
fig.savefig("abbildungen/verteilung_tagesgewinne.png", dpi=150, bbox_inches="tight")
