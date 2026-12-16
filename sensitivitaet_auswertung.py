import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
from params import load_config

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


# ---------- Schritt 6: Sensitivität der Alterungskosten ----------
p = load_config()
k_echt = p["k_deg"]                                          # tatsächliche Alterungskosten
zyklen_budget = p["cycle_life"] / p["warranty_years"]        # 4.000 / 15 ≈ 267 Zyklen pro Jahr

sens = pd.read_csv("data/sensitivitaet_alterung_voraussicht.csv")

# je k-Wert: Tagesmittel × 365, wie bei den Jahreswerten
je_k = sens.groupby("k").agg({"erloes": "mean", "entladen_mwh": "mean"}) * 365

# Bewertung immer mit dem ECHTEN k, egal mit welchem k das Modell gerechnet hat
je_k["gewinn_echt"] = je_k["erloes"] - k_echt * je_k["entladen_mwh"]
je_k["zyklen"] = je_k["entladen_mwh"] / p["energy_usable_mwh"]

print(je_k.round(0).to_string())

k_markiert = min(je_k.index, key=lambda k: abs(k - k_echt))   # Zeile mit dem echten k

fig, ax = plt.subplots(figsize=(8, 5))
ax.plot(je_k["zyklen"], je_k["gewinn_echt"], color=BLAU, linewidth=2, marker="o", markersize=5)
ax.scatter([je_k.loc[k_markiert, "zyklen"]], [je_k.loc[k_markiert, "gewinn_echt"]],
           s=110, color=BLAU, zorder=3, edgecolor="white", linewidth=2)

# Platz über und unter der Kurve für die Beschriftungen
ax.set_ylim(je_k["gewinn_echt"].min() - 2500, je_k["gewinn_echt"].max() + 1500)

ax.annotate("k = 15 €/MWh (Datenblatt)", xy=(je_k.loc[k_markiert, "zyklen"], je_k.loc[k_markiert, "gewinn_echt"]),
            xytext=(0, -24), textcoords="offset points", ha="center", fontsize=9)
for k, versatz, ausrichtung in [(0, (0, -16), "center"), (30, (10, -10), "left"), (60, (10, -6), "left")]:
    if k in je_k.index:   # beschriftet nur k-Werte, die auch gerechnet wurden (wichtig beim Testlauf)
        ax.annotate(f"k = {k} €/MWh", xy=(je_k.loc[k, "zyklen"], je_k.loc[k, "gewinn_echt"]),
                    xytext=versatz, textcoords="offset points", ha=ausrichtung, fontsize=9, color=GRAU)

ax.axvline(zyklen_budget, color=GRAU, linestyle="--", linewidth=1)
ax.text(zyklen_budget + 8, ax.get_ylim()[1] - 800,
        f"Garantiebudget: {zyklen_budget:.0f} Zyklen/Jahr", fontsize=9, color=GRAU, va="top")

titel(ax, "Alterung mit echten Kosten einzupreisen bringt den höchsten Gewinn",
      "Gewinn nach tatsächlichen Alterungskosten (15 €/MWh) je eingepreistem k, Mittel 2023 bis Okt. 2026")
ax.set_xlabel("Vollzyklen pro Jahr")
ax.set_ylabel("Gewinn in € pro MW und Jahr")
ax.yaxis.set_major_formatter(tausender)
ruhig(ax)
ax.grid(axis="x", color=GITTER)
fig.savefig("abbildungen/sensitivitaet_alterung.png", dpi=150, bbox_inches="tight")
