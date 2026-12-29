import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
from model import solve_day
from params import load_config

prog = pd.read_csv("data/prognose_naiv_2023-2026.csv", parse_dates=["tag"])
voraus = pd.read_csv("data/rueckrechnung_2023-2026_voraussicht.csv", parse_dates=["tag"])
gbm = pd.read_csv("data/prognose_gbm_backtest.csv", parse_dates=["tag"])

prog = pd.concat([prog, gbm])
# Perfekte Voraussicht als Vergleich dazunehmen, nur für dieselben Tage (ab 08.01.2023)
voraus = voraus[voraus["tag"].isin(prog["tag"])]
voraus["prognose"] = "Voraussicht"
alle = pd.concat([prog, voraus])
jahr = alle["tag"].dt.year.rename("jahr")

# Jahreswerte: Tagesmittel × 365
gewinn = alle.pivot_table(index=jahr, columns="prognose", values="gewinn", aggfunc="mean") * 365
zyklen = alle.pivot_table(index=jahr, columns="prognose", values="entladen_mwh", aggfunc="mean") * 365 / 2

# Spalten gewählter Reihenfolge statt alphabetisch
REIHENFOLGE = ["Voraussicht", "D-1", "D-7", "GBM ohne Wetter", "GBM mit Wetter"]
gewinn = gewinn[REIHENFOLGE]
zyklen = zyklen[REIHENFOLGE]

# Erfassungsquote: Anteil am Gewinn bei perfekter Voraussicht
quote = gewinn[["D-1", "D-7", "GBM ohne Wetter", "GBM mit Wetter"]].div(gewinn["Voraussicht"], axis=0) * 100

# Prognosefehler (nur naive Prognosen; GBM-Fehler siehe prognose_gbm.py)
jahr_prog = prog["tag"].dt.year.rename("jahr")
mae = prog.pivot_table(index=jahr_prog, columns="prognose", values="mae", aggfunc="mean")
rho = prog.pivot_table(index=jahr_prog, columns="prognose", values="rho", aggfunc="mean")

# Rangkorrelation auch für GBM: wie in prognose.py je Tag berechnet, danach je Jahr gemittelt
gbm_prog = pd.read_csv("data/prognose_gbm.csv")
rho_tage = []
for (variante, tag), gruppe in gbm_prog.groupby(["variante", "tag"]):
    rho_tage.append({
        "tag": tag,
        "prognose": "GBM " + variante,
        "rho": gruppe["prognose"].rank().corr(gruppe["echt"].rank()),   # stimmt die Reihenfolge?
    })
rho_tage = pd.DataFrame(rho_tage)
assert len(rho_tage) == len(gbm)            # je Variante und Tag genau ein Wert, wie im Backtest
rho_tage["jahr"] = pd.to_datetime(rho_tage["tag"]).dt.year
rho_gbm = rho_tage.pivot_table(index="jahr", columns="prognose", values="rho", aggfunc="mean")
rho_alle = pd.concat([rho, rho_gbm], axis=1)[["D-1", "D-7", "GBM ohne Wetter", "GBM mit Wetter"]]

print("Gewinn in € pro Jahr\n", gewinn.round(0), "\n")
print("Erfassungsquote in %\n", quote.round(1), "\n")
print("Vollzyklen pro Jahr\n", zyklen.round(0), "\n")
print("MAE in €/MWh\n", mae.round(1), "\n")
print("Rangkorrelation rho aller Strategien\n", rho_alle.round(3))


# GRAFIKEN
BLAU = "#257de0"
ORANGE = "#f47230"
GRAU = "#666666"
HELLGRAU = "#c4c4c4"
GITTER = "#e5e5e5"
HELLBLAU = "#84b9f3"
DUNKELBLAU = "#1b64be"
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

# Grafik 3: Erfassungsquote aller Strategien, 2025 und 2026
daten = quote.loc[[2025, 2026]].T      # Zeilen: Strategien, Spalten: Jahre
x = list(range(len(daten)))
breite = 0.38

fig, ax = plt.subplots(figsize=(9, 5))
ax.bar([i - breite / 2 for i in x], daten[2025], width=breite, color=HELLBLAU, label="2025", edgecolor="white", linewidth=1.5)
ax.bar([i + breite / 2 for i in x], daten[2026], width=breite, color=DUNKELBLAU, label="2026", edgecolor="white", linewidth=1.5)

for i in x:   # Werte über die Balken schreiben
    ax.text(i - breite / 2, daten[2025].iloc[i] + 1, f"{daten[2025].iloc[i]:.0f} %", ha="center", fontsize=9, color=GRAU)
    ax.text(i + breite / 2, daten[2026].iloc[i] + 1, f"{daten[2026].iloc[i]:.0f} %", ha="center", fontsize=9, color=GRAU)

ax.set_xticks(x)
ax.set_xticklabels(["naiv D-1", "naiv D-7", "GBM ohne Wetter", "GBM mit Wetter"])
ax.set_ylim(0, 100)
ax.set_ylabel("Anteil am Gewinn bei perfekter Voraussicht in %")
ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.08), ncol=2)
titel(ax, "Erst die Wetterprognose bringt spürbar mehr Gewinn",
      "Erfassungsquote je Strategie, *2026 Jan. bis Okt.")
ruhig(ax)
fig.savefig("abbildungen/prognose_quote_strategien.png", dpi=150, bbox_inches="tight")

# Grafik 4: Prognosefehler gegen Erfassungsquote
# GBM-Fehler je Jahr (die Tabelle mae enthält nur die naiven Prognosen)
gbm_prog = pd.read_csv("data/prognose_gbm.csv")
gbm_prog["jahr"] = pd.to_datetime(gbm_prog["tag"]).dt.year
gbm_prog["fehler"] = (gbm_prog["prognose"] - gbm_prog["echt"]).abs()
mae_gbm = gbm_prog.pivot_table(index="jahr", columns="variante", values="fehler", aggfunc="mean")
mae_gbm.columns = "GBM " + mae_gbm.columns                       # "ohne Wetter" -> "GBM ohne Wetter"
mae_alle = pd.concat([mae, mae_gbm], axis=1)                     # nebeneinander statt untereinander
print("MAE aller Strategien in €/MWh\n", mae_alle.round(1))

STRATEGIEN = [("D-1", GRAU, "o"), ("D-7", GRAU, "s"), ("GBM ohne Wetter", ORANGE, "o"), ("GBM mit Wetter", BLAU, "o")]

fig, ax = plt.subplots(figsize=(8, 5))
for name, farbe, form in STRATEGIEN:
    ax.scatter(mae_alle[name], quote[name], color=farbe, marker=form, s=60, label=name,
               zorder=3, edgecolor="white", linewidth=1)
    for jahr in quote.index:                                     # jedes Jahr neben den Punkt schreiben
        if pd.notna(quote.loc[jahr, name]):
            ax.annotate(str(jahr), (mae_alle.loc[jahr, name], quote.loc[jahr, name]),
                        xytext=(7, -3), textcoords="offset points", fontsize=8, color=GRAU)

ax.set_xlabel("Mittlerer Prognosefehler (MAE) in €/MWh")
ax.set_ylabel("Erfassungsquote in %")
ax.legend(frameon=False, loc="lower right")
titel(ax, "Ein kleinerer Prognosefehler bringt nicht automatisch mehr Gewinn",
      "Jeder Punkt: eine Strategie in einem Jahr, *2026 Jan. bis Okt.")
ruhig(ax)
ax.grid(axis="x", color=GITTER)
fig.savefig("abbildungen/prognose_fehler_gegen_quote.png", dpi=150, bbox_inches="tight")

# Grafik 5: Beispieltag - warum eine schlechte Prognose Geld kostet
TAG = "2026-02-23"       # Montag
VORTAG = "2026-02-22"    # Sonntag, Grundlage der D-1-Prognose
DUNKEL = "#191919"
p = load_config()

fahrplan = pd.read_csv("data/fahrplan_2023-2026_voraussicht.csv")
zeit = pd.to_datetime(fahrplan["ts_utc"], utc=True).dt.tz_convert("Europe/Berlin")
fahrplan["tag"] = zeit.dt.strftime("%Y-%m-%d")
fahrplan["uhrzeit"] = zeit.dt.strftime("%H:%M")
fahrplan["x"] = zeit.dt.hour + zeit.dt.minute / 60              # 13:15 -> 13.25, für die x-Achse

heute = fahrplan[fahrplan["tag"] == TAG].reset_index(drop=True)
vortag = fahrplan[fahrplan["tag"] == VORTAG].set_index("uhrzeit")["price_eur_mwh"]
prognose_d1 = heute["uhrzeit"].map(vortag).tolist()
prognose_gbm = gbm_prog[(gbm_prog["tag"] == TAG) & (gbm_prog["variante"] == "mit Wetter")]["prognose"].tolist()

# Fahrpläne neu rechnen (die Backtests haben nur die Tagessummen gespeichert)
plan_d1 = solve_day(prognose_d1, p)
plan_gbm = solve_day(prognose_gbm, p)

# Gewinne des Tages aus den gespeicherten Ergebnissen
g_voraus = voraus.loc[voraus["tag"] == TAG, "gewinn"].iloc[0]
g_d1 = prog.loc[(prog["tag"] == TAG) & (prog["prognose"] == "D-1"), "gewinn"].iloc[0]
g_gbm = prog.loc[(prog["tag"] == TAG) & (prog["prognose"] == "GBM mit Wetter"), "gewinn"].iloc[0]

fig, (oben, unten) = plt.subplots(2, 1, figsize=(9, 7), sharex=True, gridspec_kw={"height_ratios": [3, 2]})

oben.plot(heute["x"], heute["price_eur_mwh"], color=DUNKEL, linewidth=2, label="echter Preis")
oben.plot(heute["x"], prognose_d1, color=GRAU, linewidth=1.5, linestyle="--", label="Prognose D-1 (Sonntag)")
oben.plot(heute["x"], prognose_gbm, color=BLAU, linewidth=2, label="Prognose GBM mit Wetter")
oben.set_ylabel("Preis in €/MWh")
oben.legend(frameon=False, loc="upper left", fontsize=9)
titel(oben, "Montag, 23.02.2026: Wer mit dem Sonntag plant, verpasst die Spitzen",
      f"Gewinn an diesem Tag: perfekte Voraussicht {round(g_voraus)} €, "
      f"GBM mit Wetter {round(g_gbm)} €, naiv D-1 {round(g_d1)} €")

unten.plot(heute["x"], plan_d1["energy"], color=GRAU, linewidth=1.5, linestyle="--", label="Plan nach D-1")
unten.plot(heute["x"], plan_gbm["energy"], color=BLAU, linewidth=2, label="Plan nach GBM mit Wetter")
unten.set_ylabel("Ladezustand in MWh")
unten.set_ylim(0, 2.1)
unten.set_xlabel("Uhrzeit")
unten.set_xticks(range(0, 25, 3))
unten.set_xticklabels([f"{h} Uhr" for h in range(0, 25, 3)])
unten.legend(frameon=False, loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2, fontsize=9)

for ax in (oben, unten):
    ruhig(ax)
    ax.grid(axis="x", color=GITTER)
fig.savefig("abbildungen/prognose_beispieltag.png", dpi=150, bbox_inches="tight")