"""Sechs Zeitfunktionen an einem Schalter im direkten Vergleich."""
from logolsc import Plan

FUNKTIONEN = [
    ("EINSCHALTVERZ", "Einschaltverzögerung", [2000]),
    ("AUSSCHALTVERZ", "Ausschaltverzögerung", [2000]),
    ("EINAUSVERZ", "Ein-/Ausschaltverzögerung", [2000, 3000]),
    ("WISCHRELAIS", "Wischrelais", [2000]),
    ("IMPULSGEBER", "Impulsgeber", [500, 500]),
    ("TREPPENLICHT", "Treppenlichtschalter", None),  # Vorgabe 15 s
]


def baue():
    p = Plan().block("I1", x=30, y=115, kommentar="Schalter", sim="schalter")
    for i, (art, titel, zeiten) in enumerate(FUNKTIONEN):
        rechts = i > 2
        y = 35 + 135 * (i % 3) + (90 if rechts else 0)
        p.block("Q%d" % (i + 1), x=640 if rechts else 320, y=y, kommentar=titel)
        p.block("B%d" % (i + 1), art, 500 if rechts else 170, y, zeiten=zeiten)
    for i in range(1, 7):
        p.leitung("I1", "B%d" % i, knick=110).leitung("B%d" % i, "Q%d" % i)
    return p


if __name__ == "__main__":
    baue().speichere("beispiele/zeitfunktionen.lsc")
