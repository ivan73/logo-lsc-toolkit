"""Aufruf im Hauptordner: python -m unittest discover -s tests -t ."""
import glob
import importlib
import os
import tempfile
import unittest

from logolsc import Plan, lade, dumps, feld, VerschluesseltError
from logolsc.plan import zeit_text
from logolsc.anonym import funde
from logolsc.zeige import netzliste

HIER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Test(unittest.TestCase):
    def test_bytegleich(self):
        for p in glob.glob(HIER + "/vorlagen/*.lsc") + glob.glob(HIER + "/beispiele/*.lsc"):
            d = lade(p)
            with open(p, "rb") as fh:
                self.assertEqual(dumps(d.kopf, d.oben), fh.read(), p)

    def test_beispiele_aktuell_und_sauber(self):
        for n in ("staffelanlauf", "stern_dreieck", "zeitfunktionen", "relais_analog", "komparator"):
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
        for p in glob.glob(HIER + "/**/*.lsc", recursive=True):
            self.assertEqual(funde(lade(p)), [], p)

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
