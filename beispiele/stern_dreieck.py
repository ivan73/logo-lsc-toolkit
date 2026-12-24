"""Stern-Dreieck-Anlauf mit Selbsthaltung über Q1, Umschaltpause und Verriegelung.

An einer echten Anlage müssen die Schütze zusätzlich elektrisch verriegelt sein.
"""
from logolsc import Plan


def baue():
    p = Plan()
    p.block("I1", x=30, y=150, kommentar="Stopp (NC)", sim="oeffner")
    p.block("I2", x=30, y=60, kommentar="Start (NO)", sim="schliesser")
    p.block("I3", x=30, y=240, kommentar="Motorschutz (NC)", sim="schalter")
    p.block("Q1", x=690, y=90, kommentar="Netz")
    p.block("Q2", x=690, y=200, kommentar="Stern")
    p.block("Q3", x=690, y=330, kommentar="Dreieck")
    p.block("B1", "ODER", 130, 60)
    p.block("B2", "UND", 250, 90)
    p.block("B3", "EINSCHALTVERZ", 360, 270, zeiten=[5000])
    p.block("B4", "UND", 560, 200)
    p.block("B5", "EINSCHALTVERZ", 470, 330, zeiten=[100])
    p.block("B6", "UND", 580, 330)
    p.leitung("I2", "B1", 1, knick=90).leitung("Q1", "B1", 2, umweg=(735, 20, 112))
    p.leitung("B1", "B2", 1, knick=200).leitung("I1", "B2", 2, knick=215).leitung("I3", "B2", 3, knick=228)
    p.leitung("B2", "Q1").leitung("B2", "B3", knick=320).leitung("B2", "B4", 1, knick=320)
    p.leitung("B3", "B4", 2, negiert=True, knick=415)
    p.leitung("Q3", "B4", 3, negiert=True, umweg=(735, 440, 530)).leitung("B4", "Q2")
    p.leitung("B3", "B5", knick=415).leitung("B5", "B6", 1, knick=520)
    p.leitung("Q2", "B6", 2, negiert=True, umweg=(735, 280, 545)).leitung("B6", "Q3")
    return p


if __name__ == "__main__":
    baue().speichere("beispiele/stern_dreieck.lsc")
