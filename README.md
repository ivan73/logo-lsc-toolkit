# logo-lsc-toolkit

*Community notes and Python tools for reading and generating Siemens LOGO!Soft Comfort `.lsc` files
(unencrypted, up to V8.2). Built as shared knowledge for AI assistants and humans. Documentation is in German.
AI agents: start with [AGENTS.md](AGENTS.md).*

Siemens-LOGO!-Programme (`.lsc` Funktionsplan, `.lld` Kontaktplan) ohne LOGO!Soft lesen, prüfen und erzeugen.
Gedacht als gemeinsamer Wissensspeicher für KI-Assistenten und alle, die mit LOGO! arbeiten.
Reines Python ab 3.9, keine Pakete nötig (Pillow nur für Bilder).

> Erzeugte Programme immer zuerst in LOGO!Soft simulieren, bevor sie auf eine echte LOGO! kommen.

## Welche Dateien gehen?

| Gespeichert als | Lesen | Schreiben |
|---|---|---|
| V8.2 | ja | ja |
| ältere Versionen | einzelne geprüft | bytegleich, Änderungen ungetestet |
| V8.3 und neuer, normal gespeichert | nein, verschlüsselt | nein |

Neuere Dateien in LOGO!Soft öffnen und **als V8.2 speichern**, dann gehen sie.

## Benutzen

Alle Befehle im Hauptordner ausführen.

```bash
python -m logolsc.zeige beispiele/stern_dreieck.lsc            # Blöcke, Verbindungen, Parameter
python -m logolsc.zeige beispiele/stern_dreieck.lsc plan.png   # dazu ein Bild des Plans
python -m beispiele.stern_dreieck                              # Beispiel neu erzeugen
python -m unittest discover -s tests -t .                      # Tests
```

Eigener Plan:

```python
from logolsc import Plan

p = Plan()
p.block("I1", x=30, y=60, kommentar="Taster", sim="schliesser")
p.block("B1", "AUSSCHALTVERZ", 170, 60, zeiten=[10000])   # Millisekunden
p.block("Q1", x=320, y=60, kommentar="Licht")
p.leitung("I1", "B1").leitung("B1", "Q1")
p.speichere("licht.lsc")
```

Funktionsplan (`Plan`):

- `leitung(von, nach, eingang)`: Eingang als Nummer ab 1 oder als Name (`"Trg"`, `"S"`, `"R"`, `"Cnt"`, `"Ax"`), dazu `negiert=True`.
- `zeiten` in Millisekunden bis 99:59 h, die Einheit wird passend gewählt. `remanent=True` schaltet Remanenz ein.
- `werte` für Zähler, Schwellwert, Komparator, Verstärker, Stromstoßrelais, Wochenschaltuhr und Meldetext, siehe `Plan.block`.
- Im Meldetext setzen `zustand("Q1", "Aus", "Ein")` und `wert("B1")` Platzhalter, siehe `beispiele/meldetext_werte.py`.
- `pruefe()` meldet offene Eingänge, unbenutzte Ausgänge und überschrittene Grenzen der LOGO! 8.
- `Plan(weitere=["eigene.lsc"])` holt Musterblöcke aus einer eigenen Datei, ohne sie ins Repo zu legen.

Alle Funktionsnamen stehen in `logolsc/daten.py`.

Kontaktplan (`Kontaktplan`), Elemente im Raster aus Zeile und Spalte:

```python
from logolsc import Kontaktplan
from logolsc.kontaktplan import SCHIENE

p = Kontaktplan()
stopp, start, halten = p.kontakt("I1", 0, 0), p.kontakt("I2", 0, 1), p.kontakt("Q1", 1, 1)
motor = p.spule("Q1", 0)
p.pfad(SCHIENE, stopp, start, motor)   # Hauptpfad
p.pfad(stopp, halten, motor)           # Selbsthaltung parallel zu I2
p.speichere("motor.lld")
```

## Stand

| Funktion | Status |
|---|---|
| Ein- und Ausgänge, Kommentare, Simulationsart | erzeugbar |
| UND, ODER, NAND, NOR, XOR, NICHT, Flanken-UND/-NAND, negierte Eingänge | erzeugbar |
| Ein-, Aus-, Ein-/Aus-, speichernde Einschaltverzögerung, Wischrelais, Impulsgeber | erzeugbar, s, m und h, Remanenz |
| Treppenlicht, Zufallsgenerator | erzeugbar mit Zeiten, neue Zeiten noch nicht simuliert |
| Komfortschalter, flankengetriggertes Wischrelais, Stoppuhr | nur mit Vorgabewerten |
| Selbsthalterelais, Stromstoßrelais, Merker, Zähler, Analogeingang, Analogmerker, Schwellwert, Komparator, Verstärker | erzeugbar |
| Wochenschaltuhr, Meldetext mit festem Text | erzeugbar |
| Jahres-, astronomische Uhr | nur mit Vorgabewerten |
| Kontaktplan: Kontakte, Parallelzweige, Spulen, Merker, Einschaltverzögerung | erzeugbar |
| Zustände (I, Q, M) und Werte (Einschaltverzögerung, Zähler, Wochenschaltuhr) im Meldetext | erzeugbar, noch nicht simuliert |
| PI-Regler, Arithmetik, MUX, UDF | nur lesbar |

Alle Beispiele außer `meldetext_werte` liefen mit gleicher Schaltung und gleichen Werten in der Simulation von LOGO!Soft.
Die Dateien in `beispiele/` wurden danach mit den bereinigten Vorlagen neu erzeugt.

## Neue Blöcke ergänzen

1. In LOGO!Soft einen Plan mit den gewünschten Blöcken und **eingestellten Werten** anlegen, als V8.2 speichern.
2. Mit `python -m logolsc.anonym datei.lsc` persönliche Angaben entfernen, Texte selbst prüfen.
3. Datei nach `vorlagen/` legen und in `BIBLIOTHEK` (`logolsc/plan.py`) eintragen.
4. Kurznamen in `FUNKTIONEN` (`logolsc/daten.py`) ergänzen, bei Zeiten auch `ZEITFELDER`.
5. Test laufen lassen, Ergebnis in LOGO!Soft simulieren.

Das Format ist in [docs/format.md](docs/format.md) beschrieben.

## Dank

Klassentabelle, Anschlussnamen und Gerätegrenzen stammen aus [SmailG/plc-programming](https://github.com/SmailG/plc-programming)
(MIT), das `.lsc`-Dateien breiter liest und prüft. Einzelheiten in [docs/quellen.md](docs/quellen.md).

## Rechtliches

Inoffizielles Projekt, nicht mit Siemens verbunden und nicht von Siemens geprüft. LOGO! und LOGO!Soft Comfort sind
Bezeichnungen von Siemens und werden nur zur Beschreibung verwendet. Das Repo enthält keinen Programmcode von Siemens, die
Vorlagen sind mit LOGO!Soft gespeicherte, selbst angelegte Pläne. Das Wissen stammt aus dem Vergleich selbst angelegter Dateien, die Verschlüsselung neuerer Versionen wird nicht umgangen.
Benutzung auf eigene Gefahr.

Lizenz: [MIT](LICENSE).
