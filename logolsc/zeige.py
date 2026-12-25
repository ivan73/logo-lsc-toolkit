"""Aufruf: python -m logolsc.zeige datei.lsc|datei.lld [bild.png]   (Bild braucht Pillow)"""
import sys

from .stream import lade, feld, klasse, elemente


KOP = {"ContactBlock": "Schließer", "NegativContactBlock": "Öffner", "CoilBlock": "Spule",
       "NegativCoilBlock": "Spule negiert", "LeftPowerRailBlock": "Schiene"}


def name(b):
    n = klasse(b)
    if n == "LeftPowerRailBlock":
        return "SCHIENE"
    if n in ("ContactBlock", "NegativContactBlock"):
        return name(feld(feld(feld(b, "fValueSourceInConnector"), "fPreviousConnector"), "fOwner"))
    if n in ("CoilBlock", "NegativCoilBlock"):
        return name(feld(b, "fReferencedOutputBlock"))
    if n in ("InputBlock", "OutputBlock", "MarkerBlock") and feld(b, "fBlockNumberPrefix").v == "B":
        return {"I": "I", "O": "Q", "M": "M"}[n[0]] + str(feld(b, "fBlockNumber"))
    if klasse(b) == "UDFBlock":
        return "UDF%d" % feld(b, "fBlockNumber")
    p = feld(b, "fBlockNumberPrefix")
    return (p.v if p else "?") + str(feld(b, "fBlockNumber"))


def netzliste(d):
    """[(Name, Klasse, Parametertext, Kommentar, [(Eingang, negiert, Quelle)])]"""
    wd = next(o for o in d.alle if o.k == "obj" and klasse(o) in ("WiringDiagram", "WiringDiagramKop"))
    bl = elemente(feld(wd, "fBlockVector"))
    fig = {id(feld(f, "fBlock")): f for f in d.oben if klasse(f) in ("BlockFigure", "UDFBlockFigure")}
    udf = {}
    for b in bl:                 # Ausgänge von UDFs laufen über DeputyBlocks
        if klasse(b) == "UDFBlock":
            for x in feld(b, "fOutDeputies").v:
                udf[id(x)] = name(b)
    r = []
    for b in bl:
        f, par, kom, ein = fig.get(id(b)), "", "", []
        if f:
            for t in elemente(feld(f, "fFigures")):
                if klasse(t) == "ParameterTextFigure" and feld(t, "fWholeText"):
                    par = feld(t, "fWholeText").v
            if feld(f, "fCommentFigure"):
                kom = feld(feld(f, "fCommentFigure"), "fWholeText").v
        for c in feld(b, "fInConnectors").v if feld(b, "fInConnectors") else []:
            q = feld(c, "fPreviousConnector")
            if q:
                n = feld(c, "fConnectorName")
                o = feld(q, "fOwner")
                ein.append((n.v if n else "?", feld(c, "fNegated"), udf.get(id(o)) or name(o)))
        r.append((name(b), klasse(b), par, kom, ein))
    return r


def strompfade(d):
    """[(Name, Art, Anzeigetext, [Vorgänger als (Name, Art, Index)])] eines Kontaktplans"""
    wd = next(o for o in d.alle if o.k == "obj" and klasse(o) == "WiringDiagramKop")
    bl = elemente(feld(wd, "fBlockVector"))
    nr = {id(b): i for i, b in enumerate(bl)}
    fig = {id(feld(f, "fBlock")): f for f in d.oben if klasse(f) == "BlockFigure"}
    r = []
    for b in bl:
        c = feld(b, "fInConnectors").v[0]
        mehr = elemente(feld(c, "fPreviousConnectors")) if feld(c, "fPreviousConnectors") else []
        vor = mehr or ([feld(c, "fPreviousConnector")] if feld(c, "fPreviousConnector") else [])
        par = "".join(feld(t, "fWholeText").v for t in elemente(feld(fig[id(b)], "fFigures"))
                      if klasse(t) == "ParameterTextFigure").strip()
        r.append((name(b), KOP.get(klasse(b), klasse(b)), par,
                  [(name(o), KOP.get(klasse(o), klasse(o)), nr.get(id(o), -1)) for o in (feld(v, "fOwner") for v in vor)]))
    return r


def zeichne(d, ziel):
    from PIL import Image, ImageDraw
    kop = klasse(d.oben[-1]) == "LogoDrawingKOP"
    unten = max(feld(feld(f, "fDisplayBox"), "y") for f in d.oben if klasse(f) == "BlockFigure")
    im = Image.new("RGB", (1140, 2 * unten + 160) if kop else (1600, 1100), "white")
    z = ImageDraw.Draw(im)
    if kop:
        z.line((44, 0, 44, im.height), fill="black", width=8)
        for f in d.oben:
            if klasse(f) == "BlockFigure" and klasse(feld(f, "fBlock")) in KOP:
                r = feld(f, "fDisplayBox")
                s = {"Schließer": "| |", "Öffner": "|/|", "Spule": "( )", "Spule negiert": "(/)"}[KOP[klasse(feld(f, "fBlock"))]]
                z.text((2 * feld(r, "x") + 8, 2 * feld(r, "y") + 18), s, fill="black", font_size=22)
    for o in d.alle:
        if o.k != "obj":
            continue
        n = klasse(o)
        if n in ("PrintImageFigure", "ArrowImageFigure"):
            x, y, w, h = [2 * feld(feld(o, "fDisplayBox"), k) for k in ("x", "y", "width", "height")]
            z.rectangle((x, y, x + w, y + h), outline="black")
        elif n in ("FixedElbowConnection", "InputIfcFigure", "OutputIfcFigure"):
            p = [(2 * feld(q, "x"), 2 * feld(q, "y")) for q in elemente(feld(o, "fPoints"))]
            z.line(p, fill="blue" if n[0] == "F" else "red", width=2)
        elif n.endswith("TextFigure") and feld(o, "fWholeText"):
            z.text((2 * feld(o, "fOriginX"), 2 * feld(o, "fOriginY")), feld(o, "fWholeText").v, fill="black", font_size=20)
    im.save(ziel)


if __name__ == "__main__":
    d = lade(sys.argv[1])
    if klasse(d.oben[-1]) == "LogoDrawingKOP":
        for i, (n, art, par, vor) in enumerate(strompfade(d)):
            print("%2d %-5s %-14s nach %-28s %s" % (i, n, art, ", ".join("%s (%d)" % (v[0], v[2]) if v[2] >= 0 else v[0] for v in vor),
                                                    par.replace("\n", " | ")))
        if len(sys.argv) > 2:
            zeichne(d, sys.argv[2])
        sys.exit()
    for n, k, par, kom, ein in netzliste(d):
        print("%-5s %-24s %-40s %s  %s" % (n, k, " ".join("%s=%s%s" % (e, "¬" if neg else "", q) for e, neg, q in ein),
                                          par.replace("\n", " | "), "# " + kom if kom.strip() else ""))
    if len(sys.argv) > 2:
        zeichne(d, sys.argv[2])
