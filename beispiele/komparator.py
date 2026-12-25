"""Vergleich zweier Analogwerte: ein, wenn A um mehr als 100 größer ist als B."""
from logolsc import Plan


def baue():
    p = Plan()
    p.block("AI1", x=30, y=40, kommentar="Wert A").block("AI2", x=30, y=120, kommentar="Wert B")
    p.block("B1", "KOMPARATOR", 170, 60, werte=dict(ein=100, aus=0)).block("Q1", x=330, y=60, kommentar="A größer als B")
    p.leitung("AI1", "B1", "Ax", knick=110).leitung("AI2", "B1", "Ay", knick=110).leitung("B1", "Q1")
    return p


if __name__ == "__main__":
    baue().speichere("beispiele/komparator.lsc")
