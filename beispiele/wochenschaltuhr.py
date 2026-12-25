"""Pumpe nach Wochenplan: Mo-Fr 07:30 bis 16:45 und Sa 09:00 bis 12:00, dazu zwei Meldetexte."""
from logolsc import Plan


def baue():
    p = Plan()
    p.block("B1", "WOCHENSCHALTUHR", 80, 60,
            werte=dict(nocken=[("Mo-Fr", "07:30", "16:45"), ("Sa", "09:00", "12:00")]))
    p.block("Q1", x=360, y=60, kommentar="Pumpe")
    p.block("B2", "MELDETEXT", 360, 170, werte=dict(zeilen=["Pumpe läuft", "Automatik"], prio=5))
    p.block("B3", "MELDETEXT", 360, 320, werte=dict(zeilen=["Pumpe steht", "Sperrzeit"], prio=1))
    p.leitung("B1", "Q1").leitung("B1", "B2", "En", knick=230).leitung("B1", "B3", "En", negiert=True, knick=230)
    return p


if __name__ == "__main__":
    baue().speichere("beispiele/wochenschaltuhr.lsc")
