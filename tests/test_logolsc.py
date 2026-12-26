"""Aufruf im Hauptordner: python -m unittest discover -s tests -t ."""
import glob
import importlib
import os
import tempfile
import unittest

from logolsc import Plan, lade, dumps, feld, wert, zustand, VerschluesseltError
from logolsc.plan import zeit_text, tage_liste
from logolsc.anonym import funde
from logolsc.kontaktplan import Kontaktplan, SCHIENE
from logolsc.zeige import netzliste, strompfade

HIER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def simuliere_kop(pfade, eingaben, dauer, schritt=10):
    """Kleine Nachbildung: liefert je Zeitschritt die Zustände. eingaben(t) -> {"I1": bool}"""
    st, zeit, verlauf = {}, {}, []
    for t in range(0, dauer, schritt):
        st.update(eingaben(t))
        fluss = {-1: True}
        for i, (n, art, par, vor) in enumerate(pfade):
            an = lambda k: fluss[k] if k in fluss else False
            ein = any(an(v[2]) for v in vor)
            if art == "Schließer":
                fluss[i] = ein and st.get(n, False)
            elif art == "Öffner":
                fluss[i] = ein and not st.get(n, False)
            elif art.startswith("Spule"):
                # Parallelzweige stehen hinter der Spule in der Liste, daher rekursiv nachrechnen
                st[n] = any(durch(pfade, v[2], st) for v in vor) != (art == "Spule negiert")
            else:
                ms = int(par.split("\n")[1][:2]) * 1000 + int(par.split("\n")[1][3:5]) * 10
                zeit[n] = zeit.get(n, 0) + schritt if ein else 0
                st[n] = ein and zeit[n] > ms
        verlauf.append((t, dict(st)))
    return verlauf


def durch(pfade, i, st):
    if i < 0:
        return True
    n, art, _, vor = pfade[i]
    return st.get(n, False) == (art == "Schließer") and any(durch(pfade, v[2], st) for v in vor)


class Test(unittest.TestCase):
    def test_bytegleich(self):
        for p in glob.glob(HIER + "/vorlagen/*.ls*") + glob.glob(HIER + "/beispiele/*.ls*") + glob.glob(HIER + "/*/*.lld"):
            d = lade(p)
            with open(p, "rb") as fh:
                self.assertEqual(dumps(d.kopf, d.oben), fh.read(), p)

    def test_beispiele_aktuell_und_sauber(self):
        for n in ("staffelanlauf", "stern_dreieck", "zeitfunktionen", "relais_analog", "komparator", "wochenschaltuhr", "meldetext_werte"):
            with tempfile.TemporaryDirectory() as t:
                ziel = os.path.join(t, "x.lsc")
                importlib.import_module("beispiele." + n).baue().speichere(ziel)
                neu, alt = lade(ziel), lade("%s/beispiele/%s.lsc" % (HIER, n))
            self.assertEqual(netzliste(neu), netzliste(alt))
            kl = [o.name for o in neu.alle if o.k == "cd"]
            self.assertEqual(len(kl), len(set(kl)), "doppelte Klassenbeschreibung")
            objekte = [o for o in neu.alle if o.k == "obj"]
            self.assertEqual(sum(o.cd.name.endswith("model.WiringDiagram") for o in objekte), 1)
            self.assertEqual(sum(".hardware." in o.cd.name for o in objekte), 1)
            # keine Reste der Vorlagen im Graphen
            self.assertEqual(sum(".model.block." in o.cd.name for o in objekte), len(netzliste(neu)))
            self.assertEqual(int.from_bytes(neu.kopf[-4:], "big"), len(neu.oben) - 1)

    def test_keine_persoenlichen_angaben(self):
        for p in glob.glob(HIER + "/**/*.l[sl][cd]", recursive=True):
            self.assertEqual(funde(lade(p)), [], p)

    def _kop(self, n):
        with tempfile.TemporaryDirectory() as t:
            ziel = os.path.join(t, "x.lld")
            importlib.import_module("beispiele." + n).baue().speichere(ziel)
            neu, alt = lade(ziel), lade("%s/beispiele/%s.lld" % (HIER, n))
        self.assertEqual(strompfade(neu), strompfade(alt))
        kl = [o.name for o in neu.alle if o.k == "cd"]
        self.assertEqual(len(kl), len(set(kl)))
        self.assertEqual(sum(o.k == "obj" and "Contact" in o.cd.name and o.cd.name.endswith("Block") for o in neu.alle),
                         sum(p[1] in ("Schließer", "Öffner") for p in strompfade(neu)))
        return strompfade(neu)

    def test_kop_stern_dreieck(self):
        v = simuliere_kop(self._kop("stern_dreieck_kop"), lambda t: {
            "I1": not 8000 <= t < 8300, "I2": 1000 <= t < 1300 or 10000 <= t < 10200, "I3": t < 12000}, 14000)
        an = {t: "".join(q for q in ("Q1", "Q2", "Q3") if s.get(q)) for t, s in v}
        self.assertFalse(any(s.get("Q2") and s.get("Q3") for _, s in v))
        self.assertEqual([an[t] for t in (500, 1500, 5900, 6500, 7900, 8100, 9000, 10500, 12500)],
                         ["", "Q1Q2", "Q1Q2", "Q1Q3", "Q1Q3", "", "", "Q1Q2", ""])

    def test_kop_grundlagen(self):
        v = dict(simuliere_kop(self._kop("kop_grundlagen"), lambda t: {"I1": t >= 1000}, 6000))
        self.assertEqual([(v[t]["Q1"], v[t]["Q2"]) for t in (500, 2000, 5000)], [(False, True), (False, False), (True, False)])

    def test_kop_fehler(self):
        p = Kontaktplan()
        p.pfad(SCHIENE, p.kontakt("I1", 0, 0), p.spule("Q1", 0))
        self.assertRaises(ValueError, p.spule, "Q1", 1)
        self.assertRaises(ValueError, p.kontakt, "I2", 0, 0)
        self.assertRaises(ValueError, p.kontakt, "I25", 1, 0)
        p.kontakt("M5", 1, 0)
        self.assertEqual(len(p.pruefe()[0]), 1)

    def test_zeiten(self):
        self.assertEqual(zeit_text(5000), ("HighResolutionSeconds", "05:00s"))
        self.assertEqual(zeit_text(120000), ("Minutes", "02:00m"))
        self.assertEqual(zeit_text(45000000), ("Hours", "12:30h"))
        for falsch in (-1, 5, 100500, 360000000):
            self.assertRaises(ValueError, zeit_text, falsch)

    def test_minuten_im_block(self):
        p = Plan().block("I1").block("B1", "AUSSCHALTVERZ", 100, 0, zeiten=[120000], remanent=True).block("Q1", x=200)
        p.leitung("I1", "B1", "Trg").leitung("B1", "Q1")
        self.assertEqual(p.pruefe(), ([], []))
        par = feld(feld(feld(p.bloecke["B1"], "fBlock"), "fInConnectors").v[2], "fParameter")
        u = feld(feld(par, "fTimer"), "fParamTime")
        self.assertTrue(u.cd.name.endswith(".Minutes"))
        self.assertEqual(feld(u, "fTime"), 120000)
        self.assertTrue(feld(feld(par, "fRemanence"), "fRemanence"))

    def test_falsche_eingaben(self):
        p = Plan().block("I1").block("B1", "UND", 100, 0)
        for kw in (dict(name="I25"), dict(name="B2", art="GIBTSNICHT"), dict(name="I1"), dict(name="B2", art="UND", remanent=True),
                   dict(name="B2", art="UND", zeiten=[1000]), dict(name="Q1", sim="schalter")):
            self.assertRaises(ValueError, p.block, **kw)
        self.assertRaises(ValueError, p.leitung, "I1", "B1", 5)
        self.assertRaises(ValueError, p.leitung, "I1", "B1", "Trg")
        p.leitung("I1", "B1", 1)
        self.assertRaises(ValueError, p.leitung, "I1", "B1", 1)

    def test_uhr_und_meldetext(self):
        with tempfile.TemporaryDirectory() as t:
            ziel = os.path.join(t, "x.lsc")
            p = importlib.import_module("beispiele.wochenschaltuhr").baue()
            self.assertEqual(p.pruefe(), ([], []))
            p.speichere(ziel)
            d = lade(ziel)
        kl = lambda n: [o for o in d.alle if o.k == "obj" and o.cd.name.endswith("." + n)]
        uhr = kl("ClockBlock")[0]
        werte = []
        for c in feld(uhr, "fInConnectors").v:
            cam = feld(c, "fParameter")
            m = feld(cam, "fAvailableModes").v[feld(cam, "fCurrentMode")]
            werte.append((feld(m, "fLogoMode"), feld(m, "fDays").v,
                          feld(feld(cam, "fOnTime"), "fTime"), feld(feld(cam, "fOffTime"), "fTime"),
                          feld(feld(cam, "fOnTime"), "fInactive")))
        self.assertEqual(werte, [(62, [2, 3, 4, 5, 6], 27000000, 60300000, False),
                                 (64, [7], 32400000, 43200000, False), (0, [], 0, 0, True)])
        m = kl("MessageParameter")
        self.assertEqual(sorted((feld(x, "fMsgNumber"), feld(feld(x, "fPriority"), "value")) for x in m), [(0, 5), (1, 1)])
        texte = ["".join(map(chr, feld(z, "fContents").v[:32])).rstrip() for z in kl("MessageLineRTF")]
        self.assertEqual([x for x in texte if x], ["Pumpe läuft", "Automatik", "Pumpe steht", "Sperrzeit"])

    def test_meldetext_platzhalter(self):
        with tempfile.TemporaryDirectory() as t:
            ziel = os.path.join(t, "x.lsc")
            p = importlib.import_module("beispiele.meldetext_werte").baue()
            self.assertEqual(p.pruefe(), ([], []))
            p.speichere(ziel)
            d = lade(ziel)
        z = [o for o in d.alle if o.k == "obj" and o.cd.name.endswith(".MessageLineRTF")]
        codes = [feld(x, "fContents").v for x in z]
        self.assertTrue(all(len(c) == 45 for c in codes))
        self.assertEqual([c[8:16] for c in codes[:2]], [[20, 0, 7, 0, 0, 0, 0, 0], [20, 1, 10, 0, 0, 0, 0, 0]])
        self.assertEqual([c[8:12] for c in codes[2:6]], [[21, 10, 0, 0], [11, 0, 0, 32], [21, 12, 1, 0], [21, 12, 2, 0]])
        m = feld(z[1], "fIONameInfo").ann["java.util.HashMap"]
        self.assertEqual((m[0], feld(m[1], "value")), (bytes([0, 0, 0, 16, 0, 0, 0, 1]), 1))
        self.assertEqual("".join(map(chr, m[2].v)), "gesperrtfrei    ")

    def test_meldetext_zeilenlaenge(self):
        for zeile, anzahl in (("x" * 16, 0), ("x" * 17, 1)):
            p = Plan().block("I1").block("B1", "MELDETEXT", 100, werte=dict(zeilen=[zeile])).leitung("I1", "B1", "En")
            self.assertEqual(len(p.pruefe()[1]), anzahl)

    def test_meldetext_platzhalter_fehler(self):
        for zeile in ([zustand("Q1")], [zustand("I1", "zu langer Text")], [wert("B9")], [wert("B1")],
                      ["x" * 25, zustand("I1")]):
            p = Plan().block("I1").block("B1", "UND")
            self.assertRaises(ValueError, p.block, "B2", "MELDETEXT", werte=dict(zeilen=[zeile]))

    def test_uhr_falsche_eingaben(self):
        for i, n in enumerate(([("Mo-Fr", "16:00", "07:00")], [("Montag", "07:00", "08:00")], [("Mo", "24:00", None)],
                               [("Mo", None, None)], [("Mo", "07:00", "08:00")] * 4)):
            self.assertRaises(ValueError, Plan().block, "B1", "WOCHENSCHALTUHR", werte=dict(nocken=n))
        for w in (dict(zeilen=[]), dict(zeilen=["x" * 33]), dict(zeilen=["Preis €"]), dict(zeilen=["a"], prio=128)):
            self.assertRaises(ValueError, Plan().block, "B1", "MELDETEXT", werte=w)
        self.assertEqual(tage_liste("Fr-Mo"), [0, 4, 5, 6])

    def test_hinweis_auf_offene_bloecke(self):
        _, h = Plan().block("B1", "UND").pruefe()
        self.assertEqual(len(h), 2)

    def test_verschluesselt(self):
        with tempfile.TemporaryDirectory() as t:
            p = os.path.join(t, "v9.lsc")
            with open(p, "wb") as fh:
                fh.write(b"\xac\xed\x00\x05\x77\x71" + bytes(200))
            self.assertRaises(VerschluesseltError, lade, p)


if __name__ == "__main__":
    unittest.main()
