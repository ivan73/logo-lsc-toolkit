"""Meldetext mit Zuständen und laufenden Werten.

I1 schaltet Q1 nach 10 s ein, I2 zählt (Q2 ab 3), die Wochenschaltuhr gibt M1 frei, I3 zeigt den Meldetext an.
"""
from logolsc import Plan, wert, zustand


def baue():
    p = Plan()
    p.block("I1", x=60, y=60, sim="schalter").block("I2", x=60, y=170, sim="schliesser")
    p.block("I3", x=60, y=500, sim="schalter")
    p.block("B1", "EINSCHALTVERZ", 220, 60, zeiten=[10000])
    p.block("B2", "ZAEHLER", 220, 170, werte=dict(ein=3, aus=3))
    p.block("B3", "WOCHENSCHALTUHR", 220, 300, werte=dict(nocken=[("Mo-Fr", "07:30", "16:45")]))
    p.block("Q1", x=400, y=60, kommentar="Pumpe").block("Q2", x=400, y=170, kommentar="Zähler voll")
    p.block("M1", x=400, y=300, kommentar="Freigabe")
    p.block("B4", "MELDETEXT", 400, 500, werte=dict(prio=5, zeilen=[
        ["Pumpe   ", zustand("Q1", "Aus", "Ein")],
        ["Uhr     ", zustand("M1", "gesperrt", "frei")],
        ["Zeit    ", wert("B1")],
        ["Zähler  ", wert("B2"), "Stk"],
        ["Ein um  ", wert("B3", "ein"), "Uhr"],
        ["Aus um  ", wert("B3", "aus"), "Uhr"]]))
    p.leitung("I1", "B1", "Trg").leitung("B1", "Q1").leitung("I2", "B2", "Cnt").leitung("B2", "Q2")
    p.leitung("B3", "M1").leitung("I3", "B4", "En")
    return p


if __name__ == "__main__":
    baue().speichere("beispiele/meldetext_werte.lsc")
