"""Neue FUP-Pläne aus Musterblöcken zusammensetzen."""
import copy
import os
import re
import struct

from .daten import (FUNKTIONEN, KLEMMEN, MAX_BLOECKE, MAX_BYTES, MAX_REMANENZ, SIMULATION, ZEITFELDER)
from .stream import (Obj, lade, schreibe, feld, setze, klasse, elemente, text)

VORLAGEN = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "vorlagen")
BASIS = "timer.lsc"
BIBLIOTHEK = ["grundfunktionen.lsc", "zeitfunktionen.lsc", "eingaenge.lsc", "relais_analog.lsc",
              "meldetext.lsc"]



def zeit_text(ms):
    """(Einheitenklasse, Anzeige) für eine Zeit in Millisekunden."""
    if ms < 0 or int(ms) != ms:
        raise ValueError("Ungültige Zeit: %r" % ms)
    if ms <= 99990 and ms % 10 == 0:
        return "HighResolutionSeconds", "%02d:%02ds" % (ms // 1000, ms % 1000 // 10)
    if ms <= 5999000 and ms % 1000 == 0:
        return "Minutes", "%02d:%02dm" % (ms // 60000, ms % 60000 // 1000)
    if ms <= 359940000 and ms % 60000 == 0:
        return "Hours", "%02d:%02dh" % (ms // 3600000, ms % 3600000 // 60000)
    raise ValueError("%s ms ist mit keiner LOGO!-Zeitbasis genau einstellbar" % ms)


def _fuelle(vektor, eintraege):
    a = feld(vektor, "elementData")
    n = len(a.v)
    while n < len(eintraege):
        n = n * 2 or 10
    a.v[:] = list(eintraege) + [None] * (n - len(eintraege))
    setze(vektor, "elementCount", len(eintraege))


def _figuren(bf, art=None):
    return [f for f in elemente(feld(bf, "fFigures")) if art is None or klasse(f) == art]


TAGE = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]
MAX_MELDUNGEN = 50


def tage_liste(tage):
    """"Mo-Fr", "Sa", "Mo,Mi,Fr" oder "taeglich" -> Positionen 0 (Mo) bis 6 (So)"""
    if tage == "taeglich":
        return list(range(7))
    r = set()
    for teil in tage.replace(" ", "").split(","):
        a, _, z = teil.partition("-")
        if a not in TAGE or (z or a) not in TAGE:
            raise ValueError("Unbekannte Tage: %s, erlaubt sind %s" % (tage, ", ".join(TAGE)))
        i, j = TAGE.index(a), TAGE.index(z or a)
        r |= set(range(i, j + 1)) if i <= j else set(range(i, 7)) | set(range(j + 1))
    return sorted(r)


def uhrzeit(t):
    m = re.fullmatch(r"([01]?\d|2[0-3]):([0-5]\d)", t)
    if not m:
        raise ValueError("Ungültige Uhrzeit: %s" % t)
    return (int(m.group(1)) * 60 + int(m.group(2))) * 60000


def zustand(klemme, aus="OFF", ein="ON"):
    """Platzhalter im Meldetext: Zustand von I, Q oder M, je Text höchstens 8 Zeichen. Belegt 8 Zeichen."""
    return ("zustand", klemme, aus, ein)


def wert(block, was=None):
    """Platzhalter im Meldetext: Wert eines Blocks. Belegt 6 Zeichen, Uhrzeiten 5.

    EINSCHALTVERZ: aktuelle Zeit, ZAEHLER: Zählerstand, WOCHENSCHALTUHR: was = "ein" oder "aus" (Nocken 1).
    """
    return ("wert", block, was)


# (Kurzname, was) -> Parameternummer. Nur, was an einer Datei aus LOGO!Soft gelesen wurde.
MELDEWERTE = {("EINSCHALTVERZ", None): 0, ("ZAEHLER", None): 0,
              ("WOCHENSCHALTUHR", "ein"): 1, ("WOCHENSCHALTUHR", "aus"): 2}
MELDEKLEMMEN = {"I": 6, "Q": 7, "M": 10}


def _latin(t, laenge, name):
    if len(t) > laenge or any(not 32 <= ord(c) <= 255 or 127 <= ord(c) < 160 for c in t):
        raise ValueError("%s: %r hat über %d Zeichen oder Zeichen außerhalb von ISO 8859-1" % (name, t, laenge))
    return [ord(c) for c in t]


def _name(name):
    m = re.fullmatch(r"(AI|AM|[BIQMX])([1-9]\d*)", name)
    if not m:
        raise ValueError("Ungültiger Blockname: %s" % name)
    return m.group(1), int(m.group(2))


class Plan:
    """Neuer Funktionsplan. weitere: zusätzliche .lsc-Dateien (V8.2) als Quelle für Musterblöcke."""

    basisdatei = BASIS

    def __init__(self, weitere=()):
        self.basis = lade(os.path.join(VORLAGEN, self.basisdatei))
        dateien = [self.basis] + [lade(os.path.join(VORLAGEN, d)) for d in BIBLIOTHEK]
        dateien += [lade(p) for p in weitere]
        self._vereinheitliche(dateien)
        alle = [f for d in dateien for f in d.oben]
        self.muster = {}
        for f in alle:
            if klasse(f) == "BlockFigure":
                self.muster.setdefault(klasse(feld(f, "fBlock")), f)
        self.m_leitung = next(f for f in alle if klasse(f) == "FixedElbowConnection")
        self.m_kommentar = next(f for f in alle if klasse(f) == "CommentTextFigure")
        self.m_vektor = next(o for d in dateien for o in d.alle if o.k == "obj"
                             and klasse(o) == "BinaryOutBlockConnector")
        self.m_vektor = feld(self.m_vektor, "fNextConnectors")
        self.m_sim = {feld(o, "fSwitchMode"): o for d in dateien for o in d.alle
                      if o.k == "obj" and klasse(o) == "InputSimulationParameter"}
        self.zeichnung = self.basis.oben[-1]
        for r in feld(feld(self.wd, "fBlockResource"), "elementData").v:
            if r:
                r.v[:] = [0] * len(r.v)
        self.bloecke, self.arten, self.kommentare, self.leitungen = {}, {}, [], []
        self.meldezustaende, self.lange_zeilen = 0, []

    def _vereinheitliche(self, dateien):
        """Klassen, Enums, Schaltplan und Hardware aller Vorlagen zusammenführen."""
        kl, en = {}, {}
        ist_wd = lambda o: o.k == "obj" and klasse(o) in ("WiringDiagram", "WiringDiagramKop")
        self.wd = next(o for o in self.basis.alle if ist_wd(o))
        self.hw = feld(self.wd, "fHardware")
        for d in dateien:
            for o in d.alle:
                if o.k == "cd":
                    kl.setdefault(o.name, o)
        for d in dateien:
            for o in d.alle:
                if o.k == "enum":
                    en.setdefault((o.cd.name, o.v.v), o)
        def neu(v):
            if not hasattr(v, "k"):
                return v
            if v.k == "cd":
                return kl[v.name]
            if v.k == "enum":
                return en[v.cd.name, v.v.v]
            if ist_wd(v):
                return self.wd
            if v.k == "obj" and ".hardware." in v.cd.name:
                return self.hw
            return v
        for d in dateien:
            for o in d.alle:
                if o.k == "cd":
                    o.sup = neu(o.sup)
        for d in dateien:
            for o in d.alle:
                if o.k == "cd":
                    continue
                if hasattr(o, "cd"):
                    o.cd = neu(o.cd)
                if o.k == "obj":
                    for k, v in o.f.items():
                        o.f[k] = neu(v)
                    c = o.cd
                    while c:                # Felder, die ältere Dateien noch nicht kennen
                        for ty, fn, _ in c.fields:
                            o.f.setdefault(c.name + "." + fn, None if ty in "[L" else False if ty == "Z" else 0)
                        c = c.sup
                    for a in o.ann.values():
                        a[:] = [neu(v) for v in a]
                    n = klasse(o)
                    if n in ("AnalogOrBlockReference", "IntegerOrBlockReference"):
                        setze(o, "fReferenceItem", None)
                    if n.endswith("InBlockConnector"):
                        setze(o, "fPreviousConnector", None)
                        if feld(o, "fPreviousConnectors") is not None:
                            _fuelle(feld(o, "fPreviousConnectors"), [])
                            setze(o, "fMultiConnection", False)
                    elif n.endswith("OutBlockConnector"):
                        setze(o, "fNextConnectors", feld(o, "fNextConnectors"))
                        if feld(o, "fNextConnectors") is not None:
                            _fuelle(feld(o, "fNextConnectors"), [])
                elif o.k == "arr":
                    o.v[:] = [neu(v) for v in o.v]

    def _kopie(self, o, ersatz=None):
        memo = {id(self.wd): self.wd, id(self.hw): self.hw}
        gesehen, stapel = set(), [o]
        while stapel:                       # Klassen, Texte und Enums teilen
            x = stapel.pop()
            if not hasattr(x, "k") or id(x) in gesehen or id(x) in memo:
                continue
            gesehen.add(id(x))
            if x.k in ("cd", "str", "enum", "class"):
                memo[id(x)] = x
                continue
            memo[id(x.cd)] = x.cd
            if x.k == "obj":
                stapel += list(x.f.values()) + [v for a in x.ann.values() for v in a]
            else:
                stapel += x.v
        for alt, neu in (ersatz or []):
            memo[id(alt)] = neu
        return copy.deepcopy(o, memo)

    def _verschiebe(self, bf, dx, dy):
        gesperrt = {id(feld(bf, "fBlock")), id(self.wd), id(self.hw)}
        gesehen, stapel = set(), [bf]
        while stapel:
            x = stapel.pop()
            if (not hasattr(x, "k") or x.k not in ("obj", "arr") or id(x) in gesehen
                    or id(x) in gesperrt or klasse(x).endswith("BlockConnector")):
                continue
            gesehen.add(id(x))
            if x.k == "arr":
                stapel += x.v
                continue
            stapel += list(x.f.values()) + [v for a in x.ann.values() for v in a]
            for k in x.f:
                n = k.split(".")[-1]
                if n in ("x", "fOriginX", "fOriginX100"):
                    x.f[k] += dx
                elif n in ("y", "fOriginY", "fOriginY100"):
                    x.f[k] += dy

    # --- öffentliche Funktionen ------------------------------------------

    def block(self, name, art=None, x=0, y=0, kommentar=None, zeiten=None, sim=None,
              remanent=False, werte=None):
        """Block setzen. name: B3 mit art aus FUNKTIONEN, sonst Klemme (I1, Q2, M1, AI1, AM1, X1).

        zeiten: Liste in Millisekunden, Reihenfolge wie in der Anzeige. Einheit (s, m, h) wird gewählt.
        sim:    für I: schalter, schliesser, oeffner, frequenz.
        werte:  ZAEHLER ein/aus/start, SCHWELLWERT und KOMPARATOR ein/aus, VERSTAERKER gain/offset,
                STROMSTOSSRELAIS vorrang ("RS" oder "SR").
                WOCHENSCHALTUHR nocken: bis zu 3 mal (tage, ein, aus), etwa ("Mo-Fr", "07:30", "16:45").
                None statt einer Uhrzeit heißt: dieser Nocken schaltet nur ein oder nur aus.
                MELDETEXT zeilen: bis zu 6 Texte mit höchstens 32 Zeichen, prio 0 bis 127.
                Statt eines Textes geht eine Liste aus Texten, zustand(...) und wert(...), etwa
                ["Pumpe ", zustand("Q1", "Aus", "Ein")]. Die genannten Blöcke müssen schon gesetzt sein.
        """
        if name in self.bloecke:
            raise ValueError("%s gibt es schon" % name)
        pre, nr = _name(name)
        if pre == "B":
            if art not in FUNKTIONEN:
                raise ValueError("%s: unbekannte Funktion %r" % (name, art))
            kl, index, hoechste = FUNKTIONEN[art][0], 0, MAX_BLOECKE
        else:
            kl, index, hoechste = KLEMMEN[pre]
        if nr > hoechste:
            raise ValueError("%s: höchste Nummer ist %d" % (name, hoechste))
        if kl not in self.muster:
            raise LookupError("%s: keine Vorlage für %s. V8.2-Datei mit so einem Block nach vorlagen/ legen "
                              "oder mit Plan(weitere=[...]) angeben." % (name, art or pre))
        muster = self.muster[kl]
        ersatz = [(feld(muster, n), None) for n in ("fCommentFigure",) if feld(muster, n) is not None]
        mb = feld(muster, "fBlock")
        if feld(mb, "fSimulationParameter") is not None:
            ersatz.append((feld(mb, "fSimulationParameter"), None))
        bf = self._kopie(muster, ersatz)
        setze(bf, "fCommentFigure", None)
        setze(feld(bf, "fCommentParameter"), "fText", None)
        b = feld(bf, "fBlock")
        setze(b, "fBlockNumber", nr), setze(b, "fUserDefinedName", text(""))
        setze(b, "fSimulationParameter", None)
        t = text("B%03d" % nr if pre == "B" else name)
        for f in _figuren(bf, "BlockTextFigure"):
            setze(f, "fLineText", t), setze(f, "fWholeText", t)
        for f in _figuren(bf, "ConnectorNameTextFigure"):
            setze(f, "fLineText", text("")), setze(f, "fWholeText", text(""))
        self._belege(index, hoechste, nr)
        for c in feld(b, "fInConnectors").v if feld(b, "fInConnectors") else []:
            setze(c, "fNegated", False)
        for c in feld(b, "fOutConnectors").v if feld(b, "fOutConnectors") else []:
            v = self._kopie(self.m_vektor)
            _fuelle(v, [])
            setze(c, "fNextConnectors", v)
        r = feld(bf, "fDisplayBox")
        self._verschiebe(bf, x - feld(r, "x"), y - feld(r, "y"))
        if pre == "B":                      # Titel im Muster kann die Nummer verschoben haben
            for f in _figuren(bf, "BlockTextFigure"):
                for n, w in (("fOriginX", x - 2), ("fOriginX100", x - 2), ("fOriginY", y - 14), ("fOriginY100", y - 14)):
                    setze(f, n, w)
        self.bloecke[name], self.arten[name] = bf, art
        self._parameter(bf, name, art, zeiten, remanent, dict(werte or {}), x, y)
        if kommentar:
            self._kommentar(bf, kommentar, x, y)
        if sim:
            if pre != "I":
                raise ValueError("%s: sim gibt es nur für I" % name)
            m = self.m_sim[SIMULATION[sim]]
            setze(b, "fSimulationParameter", self._kopie(m, [(feld(m, "fBlock"), b)]))
        return self

    def _belege(self, index, laenge, nr):
        v = feld(feld(self.wd, "fBlockResource"), "elementData").v
        while len(v) <= index:
            v.append(None)
        if v[index] is None:                # Feld gibt es erst, wenn die Art benutzt wird
            a = Obj()
            a.k, a.cd, a.v = "arr", next(x for x in v if x).cd, [0] * laenge
            v[index] = a
            ve = feld(self.wd, "fBlockResource")
            setze(ve, "elementCount", max(feld(ve, "elementCount"), index + 1))
        v[index].v[nr - 1] = 2

    def _parameter(self, bf, name, art, zeiten, remanent, werte, x, y):
        b = feld(bf, "fBlock")
        kl = klasse(b)
        par = next((feld(c, "fParameter") for c in feld(b, "fInConnectors").v
                    if klasse(c) == "ParameterInBlockConnector"), None) if feld(b, "fInConnectors") else None
        zeilen = None
        if remanent and not (art and FUNKTIONEN[art][3]):
            raise ValueError("%s: Remanenz nicht möglich" % name)
        rem = feld(par, "fRemanence") if par else None
        if rem is not None:
            setze(rem, "fRemanence", bool(remanent))
        rt = "Rem=%s" % ("on" if remanent else "off")
        if kl in ZEITFELDER:
            if zeiten:
                zeilen = ([rt] if art != "ZUFALL" else []) + self._zeiten(par, name, kl, zeiten)
            elif remanent:
                raise ValueError("%s: Remanenz nur zusammen mit zeiten" % name)
        elif zeiten:
            raise ValueError("%s: Zeiten sind für %s nicht unterstützt" % (name, art))
        if kl == "CounterBlock":
            ein, aus, start = (self._ganz(name, werte, k, 0, 0, 999999) for k in ("ein", "aus", "start"))
            for n, w in (("fOn", ein), ("fOff", aus)):
                setze(feld(feld(par, n), "fIntValueProperties"), "currentValue", w)
            setze(par, "fStartValue", start), setze(par, "fCount", start), setze(par, "fCnt_old", False)
            zeilen = [rt, "On=%d+" % ein, "Off=%d" % aus, "Start=%d" % start]
        elif kl in ("AnalogTriggerBlock", "AnalogComparatorBlock"):
            ein, aus = (self._ganz(name, werte, k, 0, -20000, 20000) for k in ("ein", "aus"))
            self._messung(par, 100, 0)
            setze(par, "fDecimalPlace", 0), setze(par, "fTrigger", ein)
            for n, w in (("fOnTrigger", ein), ("fOffTrigger", aus)):
                setze(feld(feld(par, n), "fIntValueProperties"), "currentValue", w)
                setze(feld(feld(par, n), "fProperties"), "fDecimalPlace", 0)
            if kl == "AnalogTriggerBlock":
                setze(par, "fLowTrigger", aus)
                zeilen = ["Gain=1.0+", "Offset=0", "On=%d" % ein, "Off=%d" % aus, "Point=0"]
            else:
                setze(par, "fOn", ein), setze(par, "fOff", aus)
                zeilen = ["On=%d" % ein, "Off=%d" % aus, "Gain=1.0+", "Offset=0", "Point=0"]
        elif kl == "AmplifierBlock":
            g = round(float(werte.pop("gain", 1.0)) * 100)
            o = self._ganz(name, werte, "offset", 0, -10000, 10000)
            if not -1000 <= g <= 1000:
                raise ValueError("%s: gain nur von -10 bis 10" % name)
            self._messung(par, g, o)
            setze(par, "fDecimalPlace", 0), setze(par, "fAnalogValue", 0.0)
            zeilen = ["Gain=%s+" % (("%.2f" % (g / 100)).rstrip("0") + "0" if g % 100 == 0 else ("%.2f" % (g / 100)).rstrip("0")),
                      "Offset=%d" % o, "Point=0"]
        elif kl == "LatchingRelayBlock":
            setze(par, "fState", False)
            zeilen = [rt]
        elif kl == "PulseRelayBlock":
            v = werte.pop("vorrang", "RS")
            if v not in ("RS", "SR"):
                raise ValueError("%s: vorrang ist RS oder SR" % name)
            setze(par, "fPreference", text(v)), setze(par, "fState", False), setze(par, "fTriggerOld", False)
            zeilen = [v, rt]
        elif kl == "ClockBlock":
            zeilen = self._nocken(b, name, werte.pop("nocken", ()))
        elif kl == "MessageBlock":
            zeilen = self._meldung(par, name, werte.pop("zeilen", ()), self._ganz(name, werte, "prio", 0, 0, 127))
        if werte:
            raise ValueError("%s: unbekannte Werte %s" % (name, sorted(werte)))
        if zeilen:
            for f in _figuren(bf, "ParameterTextFigure"):
                setze(f, "fLineText", text(zeilen[-1])), setze(f, "fWholeText", text("\n".join(zeilen)))
                hoehe = 53 if kl in ("PulseRelayBlock", "CounterBlock") else 49
                for n in ("fOriginX", "fOriginX100"):
                    setze(f, n, x)
                for n in ("fOriginY", "fOriginY100"):
                    setze(f, n, y + hoehe)

    @staticmethod
    def _nocken(b, name, nocken):
        if len(nocken) > 3:
            raise ValueError("%s: höchstens 3 Nocken" % name)
        zeilen = ["+"]
        cams = [feld(c, "fParameter") for c in feld(b, "fInConnectors").v]
        for cam, n in zip(cams, list(nocken) + [None] * (3 - len(nocken))):
            tage, ein, aus = ([], None, None) if n is None else (tage_liste(n[0]), n[1], n[2])
            if n is not None and ein is None and aus is None:
                raise ValueError("%s: Nocken ohne Uhrzeit" % name)
            if ein and aus and uhrzeit(aus) <= uhrzeit(ein):
                raise ValueError("%s: Aus liegt vor Ein. Über Mitternacht zwei Nocken nehmen, "
                                 "einen nur mit Ein und einen nur mit Aus." % name)
            modus = next(m for m in feld(cam, "fAvailableModes").v if klasse(m) == "ModeUniversal")
            tag = [2, 3, 4, 5, 6, 7, 1]     # Kalendertage: Sonntag ist 1
            setze(modus, "fLogoMode", sum(1 << (tag[i] - 1) for i in tage))
            feld(modus, "fDays").v[:] = [tag[i] for i in tage]
            setze(cam, "fCurrentMode", 11)
            zeilen.append("".join("MTWTFSS"[i] if i in tage else "-" for i in range(7)))
            for f, t in (("fOnTime", ein), ("fOffTime", aus)):
                u = feld(cam, f)
                setze(u, "fTime", uhrzeit(t) if t else 0), setze(u, "fInactive", not t)
                ms = uhrzeit(t) // 60000 if t else 0
                zeilen.append("%02d:%02dh" % (ms // 60, ms % 60) if t else "--:--")
        return zeilen + ["Pulse=N"]

    def _meldung(self, par, name, texte, prio):
        if not 1 <= len(texte) <= 6:
            raise ValueError("%s: 1 bis 6 Zeilen" % name)
        nummer = sum(a == "MELDETEXT" for a in self.arten.values()) - 1
        if nummer >= MAX_MELDUNGEN:
            raise ValueError("%s: höchstens %d Meldetexte" % (name, MAX_MELDUNGEN))
        setze(par, "fMsgNumber", nummer), setze(feld(par, "fPriority"), "value", prio)
        lin = feld(feld(par, "fMessageRTFs").v[0], "fMessageLineRTF").v
        for i, zeile in enumerate(lin):
            teile = texte[i] if i < len(texte) else ""
            codes, namen = [], []
            for teil in [teile] if isinstance(teile, str) else teile:
                if isinstance(teil, str):
                    codes += _latin(teil, 32, name)
                elif teil[0] == "zustand":
                    pre, nr = _name(teil[1])
                    if pre not in MELDEKLEMMEN or teil[1] not in self.bloecke:
                        raise ValueError("%s: Zustand von %s nicht möglich oder Block noch nicht gesetzt" % (name, teil[1]))
                    codes += [20, self.meldezustaende, MELDEKLEMMEN[pre], nr - 1, 0, 0, 0, 0]
                    namen.append((self.meldezustaende, sum((_latin(t.ljust(8), 8, name) for t in teil[2:]), [])))
                    self.meldezustaende += 1        # fortlaufend über alle Meldetexte
                else:
                    schluessel = (self.arten.get(teil[1]), teil[2])
                    if schluessel not in MELDEWERTE:
                        raise ValueError("%s: Wert %s von %s nicht bekannt oder Block noch nicht gesetzt" % (name, teil[2], teil[1]))
                    nr = _name(teil[1])[1] + 9      # B001 ist intern Block 10
                    if nr > 255:
                        raise ValueError("%s: Werte sind nur bis B246 geprüft" % name)
                    codes += [21, nr, MELDEWERTE[schluessel], 0, 32] + [32] * (schluessel[0] != "WOCHENSCHALTUHR")
            if len(codes) > 32:
                raise ValueError("%s: Zeile %d hat über 32 Zeichen" % (name, i + 1))
            while codes and codes[-1] == 32 and not namen and isinstance(teile, str):
                codes.pop()
            if len(codes) > 16:
                self.lange_zeilen.append("%s: Zeile %d hat %d Zeichen, am LOGO!-Display sind 16 sichtbar, am TD 20"
                                         % (name, i + 1, len(codes)))
            c = feld(zeile, "fContents")
            c.v[:] = codes + [32] * (32 - len(codes)) + [0] * (len(c.v) - 32)
            for f in ("fBarInfo", "fIONameInfo"):
                m, eintraege = feld(zeile, f), []
                for k, t in namen if f == "fIONameInfo" else ():
                    zahl, feldtext = self._kopie(feld(par, "fPriority")), self._kopie(c)
                    setze(zahl, "value", k)
                    feldtext.v[:] = t
                    eintraege += [zahl, feldtext]
                m.ann["java.util.HashMap"][:] = [struct.pack(">II", 16, len(namen) if eintraege else 0)] + eintraege
                setze(m, "threshold", 12 if eintraege else 0)
        return ["Prio = %d" % prio, "Quit = off", "Text1: enabled", "Text2: disabled"]

    @staticmethod
    def _ganz(name, werte, k, vorgabe, kl, gr):
        w = werte.pop(k, vorgabe)
        if int(w) != w or not kl <= w <= gr:
            raise ValueError("%s: %s muss ganzzahlig zwischen %d und %d sein" % (name, k, kl, gr))
        return int(w)

    @staticmethod
    def _messung(par, gain, offset):
        """Gain (x100) und Offset stehen am Sensor, der Messbereich muss dazu passen."""
        s = feld(feld(par, "fMeasurement"), "fSensor")
        if klasse(s) != "Measurement$Sensor0to10V":
            raise ValueError("Vorlage mit Sensor 0 bis 10 V nötig, gefunden: %s" % klasse(s))
        setze(s, "fGain", gain), setze(s, "fOffset", offset)
        for bereich in ("Min", "Max"):
            innen = feld(s, "f%sInternalValue" % bereich)
            setze(s, "f%sMeasuredValue" % bereich, innen * gain // 100 + offset)

    @staticmethod
    def _zeiten(par, name, kl, zeiten):
        namen = ZEITFELDER[kl]
        if len(zeiten) != len(namen):
            raise ValueError("%s braucht %d Zeiten" % (name, len(namen)))
        zeilen = []
        for n, ms in zip(namen, zeiten):
            einheit, anzeige = zeit_text(ms)
            t = feld(par, n)
            auswahl = [u for u in feld(t, "fAvailableTimeUnits").v if klasse(u) == einheit]
            alt = feld(t, "fParamTime")
            if klasse(alt) != einheit:
                if not auswahl:
                    raise ValueError("%s: %s ist hier nicht einstellbar" % (name, anzeige))
                for ziel in ("fParamTime", "fPassedTime"):
                    u = copy.copy(auswahl[0])
                    u.f = dict(auswahl[0].f)
                    setze(t, ziel, u)
            setze(feld(t, "fParamTime"), "fTime", int(ms)), setze(feld(t, "fPassedTime"), "fTime", 0)
            zeilen.append(anzeige)
        zeilen[0] += "+"
        return zeilen

    def _kommentar(self, bf, inhalt, x, y):
        cp, m, t = feld(bf, "fCommentParameter"), self.m_kommentar, text(inhalt)
        cf = self._kopie(m, [(feld(m, "fObservedFigure"), bf), (feld(m, "fCommentParameter"), cp)])
        setze(cp, "fText", t), setze(bf, "fCommentFigure", cf)
        setze(cf, "fLineText", t), setze(cf, "fWholeText", t)
        setze(cf, "fOriginX", x - 19), setze(cf, "fOriginY", y - 29)
        self.kommentare.append(cf)

    def leitung(self, von, nach, eingang=1, negiert=False, knick=None, umweg=None):
        """Ausgang von -> Eingang von nach. eingang: Nummer ab 1 oder Name ("Trg", "S", "R", "Cnt", "Ax").

        knick: x der senkrechten Strecke. umweg=(rechts_x, y, links_x) nur für
        Rückführungen nach links, sonst vereinfacht LOGO!Soft die Leitung.
        """
        of = _figuren(self.bloecke[von], "OutputIfcFigure")[0]
        ein = [f for f in _figuren(self.bloecke[nach], "InputIfcFigure")
               if klasse(feld(f, "fBlockConnector")) != "ParameterInBlockConnector"]
        namen = [feld(feld(f, "fBlockConnector"), "fConnectorName").v for f in ein]
        if isinstance(eingang, str):
            if eingang not in namen:
                raise ValueError("%s hat keinen Eingang %s, nur %s" % (nach, eingang, ", ".join(namen)))
            eingang = namen.index(eingang) + 1
        if not 1 <= eingang <= len(ein):
            raise ValueError("%s hat nur %d Eingänge" % (nach, len(ein)))
        inf = ein[eingang - 1]
        oc, ic = feld(of, "fBlockConnector"), feld(inf, "fBlockConnector")
        analog = klasse(ic).startswith("Analog")
        if analog != klasse(oc).startswith("Analog"):
            raise ValueError("%s -> %s: analog und binär lassen sich nicht verbinden" % (von, nach))
        if analog and negiert:
            raise ValueError("%s: Analogeingänge kann man nicht negieren" % nach)
        if feld(ic, "fPreviousConnector") is not None:
            raise ValueError("%s Eingang %d ist schon belegt" % (nach, eingang))
        pkt = lambda f, i: (lambda p: (feld(p, "x"), feld(p, "y")))(elemente(feld(f, "fPoints"))[i])
        a, z = pkt(of, 1), pkt(inf, 0)
        if umweg:
            rx, y, lx = umweg
            weg = [a, (rx, a[1]), (rx, y), (lx, y), (lx, z[1]), z]
        else:
            mx = knick or (a[0] + z[0]) // 2
            weg = [a, (mx, a[1]), (mx, z[1]), z]
        m = self.m_leitung
        w = self._kopie(m, [(feld(feld(m, "fStart"), "fOwner"), of), (feld(feld(m, "fEnd"), "fOwner"), inf)])
        p0, punkte = elemente(feld(w, "fPoints"))[0], []
        for x, y in weg:
            p = copy.copy(p0)
            p.f = dict(p0.f)
            setze(p, "x", x), setze(p, "y", y)
            punkte.append(p)
        _fuelle(feld(w, "fPoints"), punkte)
        setze(ic, "fPreviousConnector", oc), setze(ic, "fNegated", negiert)
        nv = feld(oc, "fNextConnectors")
        _fuelle(nv, elemente(nv) + [ic])
        self.leitungen.append(w)
        return self

    def pruefe(self):
        """(Fehler, Hinweise) nach den Grenzen der LOGO! 8. Ersetzt nicht die Simulation."""
        fehler, hinweise = [], []
        arten = [FUNKTIONEN[a] for a in self.arten.values() if a]
        bytes_ = sum(a[1] for a in arten)
        rem = 0
        for n, bf in self.bloecke.items():
            b = feld(bf, "fBlock")
            ein = feld(b, "fInConnectors").v if feld(b, "fInConnectors") else []
            for c in ein:
                p = feld(c, "fParameter") if klasse(c) == "ParameterInBlockConnector" else None
                r = feld(p, "fRemanence") if p else None
                if r is not None and feld(r, "fRemanence"):
                    rem += FUNKTIONEN[self.arten[n]][2]
            offen = [c for c in ein if klasse(c) != "ParameterInBlockConnector"]
            if offen and all(feld(c, "fPreviousConnector") is None for c in offen):
                hinweise.append("%s: kein Eingang verbunden" % n)
            aus = feld(b, "fOutConnectors")
            if _name(n)[0] not in ("Q", "X", "M", "AM") and klasse(b) != "MessageBlock" and aus and not any(
                    elemente(feld(c, "fNextConnectors")) for c in aus.v):
                hinweise.append("%s: Ausgang nicht verwendet" % n)
        for was, ist, max_ in (("Blöcke", len(arten), MAX_BLOECKE), ("Programmbytes", bytes_, MAX_BYTES),
                               ("Remanenzbytes", rem, MAX_REMANENZ)):
            if ist > max_:
                fehler.append("Zu viele %s: %d von %d" % (was, ist, max_))
        return fehler, hinweise + self.lange_zeilen

    def speichere(self, pfad):
        fehler, _ = self.pruefe()
        if fehler:
            raise ValueError("; ".join(fehler))
        bl = list(self.bloecke.values())
        fig = bl + self.kommentare + self.leitungen
        _fuelle(feld(self.wd, "fBlockVector"), [feld(f, "fBlock") for f in bl])
        _fuelle(feld(self.zeichnung, "fFigures"), fig)
        ht = feld(feld(self.zeichnung, "fCommentManager"), "fHashtable").ann["java.util.Hashtable"]
        n = len(bl)
        ht[:] = [struct.pack(">II", 2 * n + 1, n)]
        for name, f in self.bloecke.items():
            ht += [text(name), feld(f, "fCommentParameter")]
        kopf = self.basis.kopf[:-4] + struct.pack(">I", len(fig))
        schreibe(pfad, kopf, fig + [self.zeichnung])
