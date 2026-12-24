"""Drei Ausgänge schalten nacheinander ein: nach 2, 5 und 9 s."""
from logolsc import Plan


def baue():
    p = Plan().block("I1", x=156, y=113)
    for i, ms in enumerate((2000, 3000, 4000)):
        p.block("Q%d" % (i + 1), x=640, y=163 + 100 * i)
        p.block("B%d" % (i + 1), "EINSCHALTVERZ", 256 + 130 * i, 163 + 100 * i, zeiten=[ms])
    p.leitung("I1", "B1")
    for i in (1, 2, 3):
        p.leitung("B%d" % i, "Q%d" % i, knick=332 + 130 * (i - 1))
        if i < 3:
            p.leitung("B%d" % i, "B%d" % (i + 1), knick=332 + 130 * (i - 1))
    return p


if __name__ == "__main__":
    baue().speichere("beispiele/staffelanlauf.lsc")
