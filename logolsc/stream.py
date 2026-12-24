"""Leser und Schreiber für den Java-Serialisierungsstrom in .lsc-Dateien.

Der Leser baut den kompletten Objektgraphen auf, ohne die Siemens-Klassen zu
kennen. Der Schreiber gibt ihn bytegleich wieder aus.
"""
import struct
import sys

sys.setrecursionlimit(100000)  # der Objektgraph ist tief verschachtelt

MAGIC = b"\xac\xed\x00\x05"
PRIM = {"B": "b", "C": "H", "D": "d", "F": "f", "I": "i", "J": "q", "S": "h", "Z": "?"}


class VerschluesseltError(ValueError):
    """Datei wurde verschlüsselt gespeichert (Standard ab V8.3)."""


class Obj:
    """Knoten im Strom. k ist 'obj', 'arr', 'str', 'enum', 'class' oder 'cd'."""


class _Leser:
    def __init__(self, daten):
        self.d, self.i, self.h = daten, 4, []

    def u(self, f):
        n = struct.calcsize(">" + f)
        v = struct.unpack(">" + f, self.d[self.i:self.i + n])[0]
        self.i += n
        return v

    def roh(self, n):
        v = self.d[self.i:self.i + n]
        self.i += n
        return v

    def utf(self, lang=False):
        return self.roh(self.u("Q" if lang else "H")).decode("utf-8", "surrogatepass")

    def reg(self, o):
        o.h = len(self.h)
        self.h.append(o)
        return o

    def inhalt(self):
        pos, t = self.i, self.u("B")
        if t == 0x70:
            return None
        if t == 0x71:
            return self.h[self.u("I") - 0x7E0000]
        if t == 0x77:
            return self.roh(self.u("B"))
        if t == 0x7A:
            return self.roh(self.u("I"))
        if t == 0x78:
            return "ENDE"
        o = Obj()
        if t in (0x74, 0x7C):
            o.k = "str"
            self.reg(o)
            o.v = self.utf(t == 0x7C)
        elif t == 0x72:
            o.k, o.name, o.uid = "cd", self.utf(), self.u("q")
            self.reg(o)
            o.flags, o.fields = self.u("B"), []
            for _ in range(self.u("H")):
                ty, n = chr(self.u("B")), self.utf()
                o.fields.append((ty, n, self.inhalt() if ty in "[L" else None))
            o.ann = self.annot()
            o.sup = self.inhalt()
        elif t == 0x73:
            o.k, o.cd = "obj", self.inhalt()
            self.reg(o)
            o.f, o.ann = {}, {}
            for c in kette(o.cd):
                if c.flags & 2:
                    for ty, n, _ in c.fields:
                        o.f[c.name + "." + n] = self.wert(ty)
                    if c.flags & 1:
                        o.ann[c.name] = self.annot()
                elif c.flags & 4:
                    raise ValueError("Externalizable wird nicht unterstützt: " + c.name)
        elif t == 0x75:
            o.k, o.cd = "arr", self.inhalt()
            self.reg(o)
            o.v = [self.wert(o.cd.name[1]) for _ in range(self.u("I"))]
        elif t == 0x7E:
            o.k, o.cd = "enum", self.inhalt()
            self.reg(o)
            o.v = self.inhalt()
        elif t == 0x76:
            o.k, o.cd = "class", self.inhalt()
            self.reg(o)
        else:
            raise ValueError("Unbekannte Kennung 0x%02x an Position %d" % (t, pos))
        return o

    def annot(self):
        r = []
        while True:
            x = self.inhalt()
            if isinstance(x, str):
                return r
            r.append(x)

    def wert(self, ty):
        return self.inhalt() if ty in "[L" else self.u(PRIM[ty])


class _Schreiber:
    def __init__(self):
        self.o, self.h, self.n, self.halten = bytearray(MAGIC), {}, 0, []

    def p(self, f, v):
        self.o += struct.pack(">" + f, v)

    def reg(self, o):
        self.h[id(o)] = self.n
        self.n += 1
        self.halten.append(o)

    def utf(self, t):
        b = t.encode("utf-8", "surrogatepass")
        self.p("H", len(b))
        self.o += b

    def inhalt(self, o):
        if o is None:
            return self.p("B", 0x70)
        if isinstance(o, (bytes, bytearray)):
            if len(o) < 256:
                self.p("B", 0x77), self.p("B", len(o))
            else:
                self.p("B", 0x7A), self.p("I", len(o))
            self.o += o
            return
        if id(o) in self.h:
            self.p("B", 0x71)
            return self.p("I", 0x7E0000 + self.h[id(o)])
        if o.k == "str":
            self.p("B", 0x74), self.reg(o), self.utf(o.v)
        elif o.k == "cd":
            self.p("B", 0x72), self.utf(o.name), self.p("q", o.uid)
            self.reg(o)
            self.p("B", o.flags), self.p("H", len(o.fields))
            for ty, n, t in o.fields:
                self.p("B", ord(ty)), self.utf(n)
                if t is not None:
                    self.inhalt(t)
            self.liste(o.ann)
            self.inhalt(o.sup)
        elif o.k == "obj":
            self.p("B", 0x73), self.inhalt(o.cd), self.reg(o)
            for c in kette(o.cd):
                if c.flags & 2:
                    for ty, n, _ in c.fields:
                        self.wert(ty, o.f[c.name + "." + n])
                    if c.flags & 1:
                        self.liste(o.ann[c.name])
        elif o.k == "arr":
            self.p("B", 0x75), self.inhalt(o.cd), self.reg(o)
            self.p("I", len(o.v))
            for v in o.v:
                self.wert(o.cd.name[1], v)
        elif o.k == "enum":
            self.p("B", 0x7E), self.inhalt(o.cd), self.reg(o), self.inhalt(o.v)
        elif o.k == "class":
            self.p("B", 0x76), self.inhalt(o.cd), self.reg(o)
        else:
            raise ValueError(o.k)

    def liste(self, a):
        for x in a:
            self.inhalt(x)
        self.p("B", 0x78)

    def wert(self, ty, v):
        self.inhalt(v) if ty in "[L" else self.p(PRIM[ty], v)


class Datei:
    """kopf: 16 Byte vorab, oben: Objekte der obersten Ebene, alle: alle Knoten."""


def lade(pfad):
    with open(pfad, "rb") as fh:
        d = fh.read()
    if d[:4] != MAGIC:
        raise ValueError("Keine .lsc-Datei: %s" % pfad)
    if d[4:6] == b"\x77\x71":
        raise VerschluesseltError("%s ist verschlüsselt. In LOGO!Soft "
                                  "öffnen und als V8.2 speichern." % pfad)
    r, oben = _Leser(d), []
    while r.i < len(d):
        oben.append(r.inhalt())
    f = Datei()
    f.kopf, f.oben, f.alle = oben[0], oben[1:], r.h
    return f


def dumps(kopf, oben):
    w = _Schreiber()
    for o in [kopf] + list(oben):
        w.inhalt(o)
    return bytes(w.o)


def schreibe(pfad, kopf, oben):
    with open(pfad, "wb") as fh:
        fh.write(dumps(kopf, oben))


# --- Zugriff auf Objekte -------------------------------------------------

def kette(cd):
    """Klassenkette von der obersten Oberklasse bis zur Klasse selbst."""
    r = []
    while cd:
        r.insert(0, cd)
        cd = cd.sup
    return r


def klasse(o):
    return o.cd.name.split(".")[-1]


def _schluessel(o, name):
    # Gleichnamige Felder: das der abgeleiteten Klasse gewinnt
    k = [x for x in o.f if x.endswith("." + name)]
    return k[-1] if k else None


def feld(o, name):
    k = _schluessel(o, name)
    return o.f[k] if k else None


def setze(o, name, wert):
    k = _schluessel(o, name)
    if not k:
        raise KeyError("%s hat kein Feld %s" % (o.cd.name, name))
    o.f[k] = wert


def elemente(vektor):
    """Belegte Einträge eines java.util.Vector."""
    return feld(vektor, "elementData").v[:feld(vektor, "elementCount")]


def text(t):
    o = Obj()
    o.k, o.v = "str", t
    return o
