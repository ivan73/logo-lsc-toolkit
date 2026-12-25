"""Stern-Dreieck-Anlauf als Kontaktplan, gleiche Funktion wie stern_dreieck.py.

I1 Stopp und I3 Motorschutz sind als Öffner verdrahtet und stehen deshalb als Schließer im Plan.
An einer echten Anlage müssen die Schütze zusätzlich elektrisch verriegelt sein.
"""
from logolsc import Kontaktplan
from logolsc.kontaktplan import SCHIENE


def baue():
    p = Kontaktplan()
    stopp, schutz = p.kontakt("I1", 0, 0), p.kontakt("I3", 0, 1)
    start, halten = p.kontakt("I2", 0, 2), p.kontakt("Q1", 1, 2)
    netz = p.spule("Q1", 0)
    p.pfad(SCHIENE, stopp, schutz, start, netz).pfad(schutz, halten, netz)
    p.pfad(SCHIENE, p.kontakt("Q1", 2, 0), p.zeit("T1", 5000, 2, 1))
    p.pfad(SCHIENE, p.kontakt("Q1", 3, 0), p.kontakt("T1", 3, 1, oeffner=True),
           p.kontakt("Q3", 3, 2, oeffner=True), p.spule("Q2", 3))
    p.pfad(SCHIENE, p.kontakt("T1", 4, 0), p.zeit("T2", 100, 4, 1))
    p.pfad(SCHIENE, p.kontakt("T2", 5, 0), p.kontakt("Q2", 5, 1, oeffner=True), p.spule("Q3", 5))
    p.simulation("I1", "oeffner").simulation("I2", "schliesser").simulation("I3", "schalter")
    return p


if __name__ == "__main__":
    baue().speichere("beispiele/stern_dreieck_kop.lld")
