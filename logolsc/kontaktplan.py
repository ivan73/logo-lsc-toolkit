"""Kontaktpläne (.lld) erzeugen."""
import copy
import re
import struct

from .daten import SIMULATION
from .plan import Plan, _figuren, _fuelle
from .stream import elemente, feld, klasse, schreibe, setze, text

RASTER_X, RASTER_Y, X0, Y0 = 95, 95, 101, 108
HOECHSTE = {"I": 24, "Q": 20, "M": 64, "T": 400}
SCHIENE = "SCHIENE"


class Kontaktplan(Plan):
    """Elemente liegen im Raster (zeile, spalte), beide ab 0. Auf A4 hoch passen 5 Spalten und 8 Zeilen je Seite.

    kontakt, spule und zeit geben das Element zurück, mit pfad() wird es verbunden.
    """
    basisdatei = "kontaktplan.lld"

    def __init__(self, weitere=()):
        super().__init__(weitere)
        self.schiene = next(f for f in self.basis.oben if klasse(f) == "LeftPowerRailFigure")
        self.m_schienenleitung = next(
            f for f in self.basis.oben if klasse(f) == "FixedElbowConnection"
            and klasse(feld(f, "fStart")) == "ShortestDistanceConnector")
        self.m_mehrfach = next(feld(o, "fPreviousConnectors") for o in self.basis.alle
                               if o.k == "obj" and klasse(o) == "BinaryInBlockConnector"
                               and feld(o, "fPreviousConnectors") is not None)
        self.m_spule = {}
        for f in self.basis.oben:
            if klasse(f) == "BlockFigure" and klasse(feld(f, "fBlock")) == "CoilBlock":
                art = klasse(feld(feld(f, "fBlock"), "fReferencedOutputBlock"))
                self.m_spule.setdefault({"OutputBlock": "Q", "MarkerBlock": "M"}[art], f)
        self.m_eingang = next(o for o in self.basis.alle if o.k == "obj" and klasse(o) == "InputBlock")
        # Alle Klemmen gelten im Kontaktplan als belegt, nur Zeitglieder werden gezählt
        for i, r in enumerate(feld(feld(self.wd, "fBlockResource"), "elementData").v):
            if r and i:
                r.v[:] = [2] * len(r.v)
        ht = feld(feld(self.zeichnung, "fCommentManager"), "fHashtable").ann["java.util.Hashtable"]
        self.m_kommentare = ht
        self.kommentar_zu = {ht[i].v: ht[i + 1] for i in range(1, len(ht), 2)}
        self.elemente, self.quellen, self.eingaenge, self.offen = [], {}, {}, []

    @staticmethod
    def _klemme(name, erlaubt):
        m = re.fullmatch(r"([IQMT])([1-9]\d*)", name)
        if not m or m.group(1) not in erlaubt or int(m.group(2)) > HOECHSTE[m.group(1)]:
            raise ValueError("Ungültiger Name %s, erlaubt: %s" % (name, ", ".join(erlaubt)))
        return m.group(1), int(m.group(2))

    def _setze(self, muster, name, zeile, spalte):
        if any((zeile, spalte) == (z, s) for _, _, z, s in self.elemente):
            raise ValueError("%s: Zeile %d, Spalte %d ist schon belegt" % (name, zeile, spalte))
        if not (0 <= spalte <= 4 and zeile >= 0):
            raise ValueError("%s: Spalte 0 bis 4, Zeile ab 0" % name)
        if name not in self.kommentar_zu:
            k = self._kopie(next(iter(self.kommentar_zu.values())))
            setze(k, "fText", None)
            self.kommentar_zu[name] = k
        kp = self.kommentar_zu[name]
        bf = self._kopie(muster, [(feld(muster, "fCommentParameter"), kp)])
        x, y = X0 + RASTER_X * spalte, Y0 + RASTER_Y * zeile
        r = feld(bf, "fDisplayBox")
        self._verschiebe(bf, x - feld(r, "x"), y - feld(r, "y"))
        pre, nr = name[0], int(name[1:])
        t = text("T%03d" % nr if pre == "T" else name)
        dx = -2 if pre == "T" else {"I": 6, "Q": 3, "M": 3}[pre] - (3 if nr > 9 else 0)
        for f in _figuren(bf, "BlockTextFigure"):
            setze(f, "fLineText", t), setze(f, "fWholeText", t)
            setze(f, "fOriginX", x + dx), setze(f, "fOriginX100", x + dx)
        b = feld(bf, "fBlock")
        for c in feld(b, "fOutConnectors").v:
            v = self._kopie(self.m_vektor)
            _fuelle(v, [])
            setze(c, "fNextConnectors", v)
        self.elemente.append((bf, name, zeile, spalte))
        return bf

    # --- öffentliche Funktionen ------------------------------------------

    def kontakt(self, name, zeile, spalte, oeffner=False):
        """Kontakt von I, Q, M oder T. oeffner=True schaltet bei 0 durch."""
        pre, nr = self._klemme(name, "IQMT")
        bf = self._setze(self.muster["NegativContactBlock" if oeffner else "ContactBlock"], name, zeile, spalte)
        b = feld(bf, "fBlock")
        setze(b, "fBlockNumber", nr), setze(b, "fNumberPrefix", text(pre))
        self.offen.append((name, feld(b, "fValueSourceInConnector")))
        if pre == "I" and name not in self.eingaenge:
            e = self._kopie(self.m_eingang, [(feld(self.m_eingang, "fSimulationParameter"), None)]
                            if feld(self.m_eingang, "fSimulationParameter") is not None else None)
            setze(e, "fSimulationParameter", None), setze(e, "fBlockNumber", nr)
            v = self._kopie(self.m_vektor)
            _fuelle(v, [])
            setze(feld(e, "fOutConnectors").v[0], "fNextConnectors", v)
            self.eingaenge[name] = e
            self.quellen[name] = feld(e, "fOutConnectors").v[0]
        return bf

    def spule(self, name, zeile, spalte=4, negiert=False):
        """Spule für Q oder M. Jede Spule nur einmal. negiert=True schaltet bei 0 ein."""
        pre, nr = self._klemme(name, "QM")
        if name in self.quellen:
            raise ValueError("Spule %s gibt es schon" % name)
        bf = self._setze(self.muster["NegativCoilBlock"] if negiert else self.m_spule[pre], name, zeile, spalte)
        b = feld(bf, "fBlock")
        if negiert:                         # Vorlage gibt es nur für Q, Klemme passend tauschen
            setze(b, "fReferencedOutputBlock",
                  self._kopie(feld(feld(self.m_spule[pre], "fBlock"), "fReferencedOutputBlock")))
        setze(feld(b, "fReferencedOutputBlock"), "fBlockNumber", nr)
        self.quellen[name] = feld(b, "fOutConnectors").v[0]
        return bf

    def zeit(self, name, ms, zeile, spalte, remanent=False):
        """Einschaltverzögerung T1, T2 ... mit ms Millisekunden."""
        _, nr = self._klemme(name, "T")
        if name in self.quellen:
            raise ValueError("%s gibt es schon" % name)
        bf = self._setze(self.m_zeit(), name, zeile, spalte)
        b = feld(bf, "fBlock")
        setze(b, "fBlockNumber", nr)
        feld(feld(self.wd, "fBlockResource"), "elementData").v[0].v[nr - 1] = 2
        par = feld(feld(b, "fInConnectors").v[-1], "fParameter")
        setze(feld(par, "fRemanence"), "fRemanence", bool(remanent))
        zeilen = ["Rem=%s" % ("on" if remanent else "off")] + self._zeiten(par, name, "OnDelayBlock", [ms])
        for f in _figuren(bf, "ParameterTextFigure"):
            setze(f, "fLineText", text(zeilen[-1])), setze(f, "fWholeText", text("\n".join(zeilen)))
        self.quellen[name] = feld(b, "fOutConnectors").v[0]
        return bf

    def m_zeit(self):
        return next(f for f in self.basis.oben if klasse(f) == "BlockFigure"
                    and klasse(feld(f, "fBlock")) == "OnDelayBlock")

    def pfad(self, *teile):
        """Elemente nacheinander verbinden, am Anfang SCHIENE für die Stromschiene.

        Parallelzweige: pfad mehrmals mit gemeinsamen Elementen aufrufen, doppelte Verbindungen werden übersprungen.
        """
        for a, z in zip(teile, teile[1:]):
            self._verbinde(a, z)
        return self

    def _verbinde(self, a, z):
        inf = _figuren(z, "InputIfcFigure")[0]
        ic, ziel = feld(inf, "fBlockConnector"), elemente(feld(inf, "fPoints"))[0]
        xz, yz = feld(ziel, "x"), feld(ziel, "y")
        if a == SCHIENE:
            of, oc = self.schiene, feld(feld(self.schiene, "fBlock"), "fOutConnectors").v[0]
            xa, ya, muster = 24, yz, self.m_schienenleitung
        else:
            of = _figuren(a, "OutputIfcFigure")[0]
            oc, p = feld(of, "fBlockConnector"), elemente(feld(of, "fPoints"))[1]
            xa, ya, muster = feld(p, "x"), feld(p, "y"), self.m_leitung_kop()
            if klasse(feld(a, "fBlock")) not in ("ContactBlock", "NegativContactBlock"):
                raise ValueError("Nur nach Kontakten oder der Schiene geht es weiter")
            if xa >= xz:
                raise ValueError("Pfade laufen von links nach rechts")
        vor = [x for x in ([feld(ic, "fPreviousConnector")] if feld(ic, "fPreviousConnector") else [])]
        mehr = feld(ic, "fPreviousConnectors")
        if mehr is not None and elemente(mehr):
            vor = elemente(mehr)
        if any(x is oc for x in vor):
            return
        w = self._kopie(muster, [(feld(feld(muster, "fStart"), "fOwner"), of), (feld(feld(muster, "fEnd"), "fOwner"), inf)])
        mx = xa + (xz - xa) // 2 if a == SCHIENE or xz - xa < RASTER_X else (xz - RASTER_X // 3 if ya != yz else (xa + xz) // 2)
        p0, punkte = elemente(feld(w, "fPoints"))[0], []
        for x, y in ((xa, ya), (mx, ya), (mx, yz), (xz, yz)):
            p = copy.copy(p0)
            p.f = dict(p0.f)
            setze(p, "x", x), setze(p, "y", y)
            punkte.append(p)
        _fuelle(feld(w, "fPoints"), punkte)
        if a == SCHIENE:
            q = feld(feld(w, "fStart"), "fRequestionPoint")
            setze(q, "x", 22), setze(q, "y", yz)
        self._merke_ziel(ic, oc, vor)
        nv = feld(oc, "fNextConnectors")
        _fuelle(nv, elemente(nv) + [ic])
        self.leitungen.append(w)

    def m_leitung_kop(self):
        return next(f for f in self.basis.oben if klasse(f) == "FixedElbowConnection"
                    and klasse(feld(f, "fStart")) == "RightConnector")

    def _merke_ziel(self, ic, oc, vor):
        if not vor:
            setze(ic, "fPreviousConnector", oc)
            return
        v = feld(ic, "fPreviousConnectors")
        if v is None:
            v = self._kopie(self.m_mehrfach)
            setze(ic, "fPreviousConnectors", v)
        _fuelle(v, vor + [oc])
        setze(ic, "fMultiConnection", True)

    def simulation(self, name, art):
        """Simulationsart eines benutzten Eingangs: schalter, schliesser, oeffner, frequenz."""
        e = self.eingaenge[name]
        m = self.m_sim[SIMULATION[art]]
        setze(e, "fSimulationParameter", self._kopie(m, [(feld(m, "fBlock"), e)]))
        return self

    def pruefe(self):
        """(Fehler, Hinweise)"""
        fehler = ["Kontakt %s: keine Spule oder Zeit mit diesem Namen" % n
                  for n in sorted({n for n, _ in self.offen if n not in self.quellen})]
        hinweise = []
        for bf, name, z, s in self.elemente:
            b = feld(bf, "fBlock")
            if feld(feld(b, "fInConnectors").v[0], "fPreviousConnector") is None:
                hinweise.append("%s (Zeile %d, Spalte %d): links nicht verbunden" % (name, z, s))
            if "Contact" in klasse(b) and not elemente(feld(feld(b, "fOutConnectors").v[0], "fNextConnectors")):
                hinweise.append("%s (Zeile %d, Spalte %d): rechts nicht verbunden" % (name, z, s))
        return fehler, hinweise

    def speichere(self, pfad):
        fehler, _ = self.pruefe()
        if fehler:
            raise ValueError("; ".join(fehler))
        for name, vs in self.offen:
            q = self.quellen[name]
            setze(vs, "fPreviousConnector", q)
            _fuelle(feld(q, "fNextConnectors"), elemente(feld(q, "fNextConnectors")) + [vs])
        self.offen = []
        bl = [bf for bf, _, z, s in sorted(self.elemente, key=lambda e: (e[2], e[3]))]
        fig = [self.schiene] + bl + self.leitungen
        _fuelle(feld(self.wd, "fBlockVector"), [feld(f, "fBlock") for f in bl])
        _fuelle(feld(self.zeichnung, "fFigures"), fig)
        ht = self.m_kommentare
        n = len(self.kommentar_zu)
        groesse = max(struct.unpack(">II", ht[0])[0], 2 * n + 1)
        ht[:] = [struct.pack(">II", groesse, n)]
        for name, k in self.kommentar_zu.items():
            ht += [text(name), k]
        schreibe(pfad, self.basis.kopf[:-4] + struct.pack(">I", len(fig)), fig + [self.zeichnung])
