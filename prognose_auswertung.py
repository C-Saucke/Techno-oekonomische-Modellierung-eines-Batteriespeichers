import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

prog = pd.read_csv("data/prognose_naiv_2023-2026.csv", parse_dates=["tag"])
voraus = pd.read_csv("data/rueckrechnung_2023-2026_voraussicht.csv", parse_dates=["tag"])

# Perfekte Voraussicht als dritte Strategie dazunehmen, nur für dieselben Tage (ab 08.01.2023)
voraus = voraus[voraus["tag"].isin(prog["tag"])]
voraus["prognose"] = "Voraussicht"
alle = pd.concat([prog, voraus])
jahr = alle["tag"].dt.year.rename("jahr")

# Jahreswerte: Tagesmittel × 365, wie in Schritt 5
gewinn = alle.pivot_table(index=jahr, columns="prognose", values="gewinn", aggfunc="mean") * 365
zyklen = alle.pivot_table(index=jahr, columns="prognose", values="entladen_mwh", aggfunc="mean") * 365 / 2

# Erfassungsquote: Anteil am Gewinn bei perfekter Voraussicht
quote = gewinn[["D-1", "D-7"]].div(gewinn["Voraussicht"], axis=0) * 100

# Prognosefehler (nur für die beiden Prognosen)
jahr_prog = prog["tag"].dt.year.rename("jahr")
mae = prog.pivot_table(index=jahr_prog, columns="prognose", values="mae", aggfunc="mean")
rho = prog.pivot_table(index=jahr_prog, columns="prognose", values="rho", aggfunc="mean")

print("Gewinn in € pro Jahr\n", gewinn.round(0), "\n")
print("Erfassungsquote in %\n", quote.round(1), "\n")
print("Vollzyklen pro Jahr\n", zyklen.round(0), "\n")
print("MAE in €/MWh\n", mae.round(1), "\n")
print("Rangkorrelation rho\n", rho.round(2))


# GRAFIKEN
BLAU = "#257de0"
ORANGE = "#f47230"
GRAU = "#666666"
HELLGRAU = "#c4c4c4"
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


# Grafik 1: Gewinn je Jahr, Prognosen im Vergleich zur perfekten Voraussicht
x = list(range(len(gewinn)))
breite = 0.27

fig, ax = plt.subplots(figsize=(9, 5))
ax.bar([i - breite for i in x], gewinn["Voraussicht"], width=breite, color=HELLGRAU, label="perfekte Voraussicht", edgecolor="white", linewidth=1.5)
ax.bar(x, gewinn["D-1"], width=breite, color=BLAU, label="naiv D-1 (Vortag)", edgecolor="white", linewidth=1.5)
ax.bar([i + breite for i in x], gewinn["D-7"], width=breite, color=ORANGE, label="naiv D-7 (Vorwoche)", edgecolor="white", linewidth=1.5)
ax.set_xticks(x)
ax.set_xticklabels([str(j) if j < 2026 else "2026*" for j in gewinn.index])
ax.yaxis.set_major_formatter(tausender)
ax.set_ylabel("Gewinn in € pro MW und Jahr")
ax.legend(frameon=False, loc="upper left")
titel(ax, "Naive Prognosen holen 73 bis 82 % des möglichen Gewinns",
      "Gewinn nach Alterungskosten je Jahr, *2026 Jan. bis Okt. auf 365 Tage hochgerechnet")
ruhig(ax)
fig.savefig("abbildungen/prognose_gewinn_je_jahr.png", dpi=150, bbox_inches="tight")


# Grafik 2: Erfassungsquote je Wochentag
wochentag = alle["tag"].dt.dayofweek.rename("wochentag")      # 0 = Montag
summe = alle.pivot_table(index=wochentag, columns="prognose", values="gewinn", aggfunc="sum")
quote_wt = summe[["D-1", "D-7"]].div(summe["Voraussicht"], axis=0) * 100

x = list(range(7))
breite = 0.38
fig, ax = plt.subplots(figsize=(9, 5))
ax.bar([i - breite / 2 for i in x], quote_wt["D-1"], width=breite, color=BLAU, label="naiv D-1 (Vortag)", edgecolor="white", linewidth=1.5)
ax.bar([i + breite / 2 for i in x], quote_wt["D-7"], width=breite, color=ORANGE, label="naiv D-7 (Vorwoche)", edgecolor="white", linewidth=1.5)
for i in [0, 5]:   # Montag und Samstag beschriften
    ax.text(i - breite / 2, quote_wt["D-1"].iloc[i] + 1.5, f"{quote_wt['D-1'].iloc[i]:.0f} %",
            ha="center", fontsize=9, color=GRAU)
ax.set_xticks(x)
ax.set_xticklabels(["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"])
ax.set_ylim(0, 100)
ax.set_ylabel("Anteil am Gewinn bei perfekter Voraussicht in %")
ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.08), ncol=2)
titel(ax, "Der Vortag taugt montags und samstags schlecht als Prognose",
      "Erfassungsquote je Wochentag, 08.01.2023 bis 31.10.2026")
ruhig(ax)
fig.savefig("abbildungen/prognose_quote_je_wochentag.png", dpi=150, bbox_inches="tight")