"""Merker, Zeitglied und negierte Spule als Kontaktplan."""
from logolsc import Kontaktplan
from logolsc.kontaktplan import SCHIENE


def baue():
    p = Kontaktplan()
    p.pfad(SCHIENE, p.kontakt("I1", 0, 0), p.spule("M1", 0))
    p.pfad(SCHIENE, p.kontakt("M1", 1, 0), p.zeit("T1", 3000, 1, 1))
    p.pfad(SCHIENE, p.kontakt("T1", 2, 0), p.spule("Q1", 2))
    p.pfad(SCHIENE, p.kontakt("M1", 3, 0), p.spule("Q2", 3, negiert=True))
    p.simulation("I1", "schalter")
    return p


if __name__ == "__main__":
    baue().speichere("beispiele/kop_grundlagen.lld")
