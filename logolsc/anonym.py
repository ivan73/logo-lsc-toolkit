"""Persönliche Angaben aus .lsc-Dateien entfernen.

Aufruf: python -m logolsc.anonym datei.lsc [weitere.lsc ...]   (überschreibt die Dateien!)

Ersetzt Benutzer, Ersteller, Firmen- und Projektangaben, Speicherpfade und Zeitstempel.
Uhr-Blöcke enthalten im Datumsformat weiterhin den Erstellzeitpunkt der Datei und die Zeitzone.
Kommentare, Meldetexte und Anschlussnamen bleiben stehen und müssen von Hand geprüft werden.
"""
import re
import sys

from .stream import lade, schreibe, klasse, text

LEEREN = {"fCompany", "fCompanyLogo", "fCustomer", "fInstallationName", "fProjectName",
          "fProgramName", "fDiagramNumber", "fComment", "fChecked", "fChangeComment",
          "fStorePath", "udfFilePath", "deviceName", "masterIP"}
NAME = {"fCreator", "fUser"}
KLASSEN = {"DrawingProperties", "DrawingHistoryEntry", "LogoDrawing", "LogoDrawingKOP", "UDFBlock"}
PFAD = re.compile(r"^([A-Za-z]:\\|\\\\|/home/|/Users/)")
ZEIT = (946684800000).to_bytes(8, "big")   # 01.01.2000


def anonymisiere(d):
    leer, wer = text(""), text("user")
    for o in d.alle:
        if o.k != "obj":
            continue
        if klasse(o) == "Date":
            o.ann["java.util.Date"][:] = [ZEIT]
        for k, v in o.f.items():
            if not (hasattr(v, "k") and v.k == "str" and v.v):
                continue
            n = k.split(".")[-1]
            if klasse(o) in KLASSEN and n in NAME:
                o.f[k] = wer
            elif PFAD.match(v.v) or (klasse(o) in KLASSEN and n in LEEREN):
                o.f[k] = leer
    return d


def funde(d):
    """Verbliebene persönliche Angaben, leer wenn sauber."""
    r = []
    for o in d.alle:
        if o.k == "str" and PFAD.match(o.v):
            r.append(o.v)
        if o.k != "obj":
            continue
        if klasse(o) == "Date" and o.ann["java.util.Date"] != [ZEIT]:
            r.append("Zeitstempel")
        for k, v in o.f.items():
            if klasse(o) in KLASSEN and hasattr(v, "k") and v.k == "str" and v.v:
                n = k.split(".")[-1]
                if (n in NAME and v.v != "user") or n in LEEREN:
                    r.append("%s=%s" % (n, v.v))
    return r


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    for p in sys.argv[1:]:
        d = anonymisiere(lade(p))
        schreibe(p, d.kopf, d.oben)
        print(p, "bereinigt")
