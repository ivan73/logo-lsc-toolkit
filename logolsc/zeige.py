"""Aufruf: python -m logolsc.zeige datei.lsc [bild.png]   (Bild braucht Pillow)"""
import sys

from .stream import lade, feld, klasse, elemente


def name(b):
    if klasse(b) == "UDFBlock":
        return "UDF%d" % feld(b, "fBlockNumber")
    p = feld(b, "fBlockNumberPrefix")
    return (p.v if p else "?") + str(feld(b, "fBlockNumber"))


def netzliste(d):
    """[(Name, Klasse, Parametertext, Kommentar, [(Eingang, negiert, Quelle)])]"""
    wd = next(o for o in d.alle if o.k == "obj" and o.cd.name.endswith("model.WiringDiagram"))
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


def zeichne(d, ziel):
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (1600, 1100), "white")
    z = ImageDraw.Draw(im)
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
    for n, k, par, kom, ein in netzliste(d):
        print("%-5s %-24s %-40s %s  %s" % (n, k, " ".join("%s=%s%s" % (e, "¬" if neg else "", q) for e, neg, q in ein),
                                          par.replace("\n", " | "), "# " + kom if kom.strip() else ""))
    if len(sys.argv) > 2:
        zeichne(d, sys.argv[2])
