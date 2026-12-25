"""Stromstoß- und Selbsthalterelais, Merker, Zähler, Verstärker, Schwellwert, 2 min Nachlauf."""
from logolsc import Plan


def baue():
    p = Plan()
    # links: Relais und Zähler
    p.block("I1", x=30, y=40, kommentar="Taster", sim="schliesser")
    p.block("I2", x=30, y=170, kommentar="Setzen", sim="schliesser")
    p.block("I3", x=30, y=250, kommentar="Reset", sim="schliesser")
    p.block("B1", "STROMSTOSSRELAIS", 170, 40).block("Q1", x=340, y=40, kommentar="Stromstoß")
    p.block("B2", "SELBSTHALTERELAIS", 170, 170).block("M1", x=260, y=170)
    p.block("Q2", x=340, y=170, kommentar="Selbsthaltung")
    p.block("B3", "ZAEHLER", 170, 330, werte=dict(ein=5, aus=5)).block("Q3", x=340, y=330, kommentar="Ab 5 Impulsen")
    p.leitung("I1", "B1", "Trg", knick=100).leitung("B1", "Q1")
    p.leitung("I2", "B2", "S", knick=90).leitung("I3", "B2", "R", knick=140)
    p.leitung("B2", "M1").leitung("M1", "Q2")
    p.leitung("I3", "B3", "R", knick=140).leitung("I1", "B3", "Cnt", knick=115).leitung("B3", "Q3")
    # rechts: Analogwerte und Nachlauf
    p.block("AI1", x=430, y=40, kommentar="0 bis 1000")
    p.block("B4", "VERSTAERKER", 530, 40, werte=dict(gain=0.5)).block("AM1", x=650, y=40)
    p.block("B5", "SCHWELLWERT", 530, 200, werte=dict(ein=300, aus=200)).block("Q4", x=690, y=200, kommentar="Schwellwert")
    p.block("I4", x=430, y=370, kommentar="Schalter", sim="schalter")
    p.block("B6", "AUSSCHALTVERZ", 530, 370, zeiten=[120000]).block("Q5", x=690, y=370, kommentar="2 min Nachlauf")
    p.leitung("AI1", "B4", "Ax").leitung("B4", "AM1").leitung("B4", "B5", "Ax", umweg=(615, 165, 505))
    p.leitung("B5", "Q4").leitung("I4", "B6", "Trg").leitung("B6", "Q5")
    return p


if __name__ == "__main__":
    baue().speichere("beispiele/relais_analog.lsc")
