# Wissensstand

Gemeinsames Protokoll für alle, die hier weiterarbeiten, ob KI oder Mensch. Neue Zeilen unten anfügen.
Widerlegtes nicht löschen, sondern auf **widerlegt** setzen und den neuen Befund ergänzen.

**Belegstufen:** `simuliert` = in LOGO!Soft geöffnet und simuliert · `gelesen` = an echten Dateien abgelesen ·
`vermutet` = nur plausibel · `widerlegt` = stimmt nicht

## Befunde

| Nr. | Befund | Beleg |
|---|---|---|
| 1 | V8.2-Dateien sind ein unverschlüsselter Java-Strom, bytegleich wieder schreibbar | gelesen |
| 2 | Normal gespeicherte Dateien aus V8.3 und V9.0 sind nach dem Kopf verschlüsselt | gelesen |
| 3 | Mit einem V8.2-Export als Vorlage erzeugte Pläne öffnet LOGO!Soft V9.0 | simuliert |
| 4 | Die letzte Zahl im Kopf ist die Anzahl der Zeichenobjekte | simuliert |
| 5 | Negation ist nur `fNegated` am Eingang | simuliert |
| 6 | Zeiten stehen in Millisekunden, auch bei der Einheit Minuten | simuliert |
| 7 | `fSimulationType` bestimmt die Simulationsart | widerlegt |
| 8 | `fSwitchMode` bestimmt die Simulationsart (0, 1, 2, 8) | gelesen |
| 9 | Leitungen nach rechts mit Umweg vereinfacht LOGO!Soft, nach links nicht | simuliert |
| 10 | Ziel eines Parameterverweises ist `fReferenceItem.fParameter.fBlock` | gelesen |
| 11 | UDF-Ausgänge laufen über `DeputyBlock` | gelesen |
| 12 | Unverschlüsselte Dateien mit Programmversion 8.3 bis 9.0 entstehen durch „Speichern als V8.2“ | an eigenen Dateien gelesen, als Erklärung für fremde vermutet |
| 13 | Einheit einer Zeit ist die Klasse von `fParamTime`, Stunden ebenfalls in Millisekunden | Minuten simuliert, Stunden vermutet |
| 14 | Relais, Merker, Zähler, Schwellwert und Verstärker lassen sich aus älteren Dateien übernehmen | simuliert |
| 15 | Feldnummern in `fBlockResource`: M 10, AI 11, AM 16, X 20 | M, AI, AM mit LOGO! 8 simuliert, X gelesen |
| 16 | Geräte einer Datei auf eine höhere Version umstellen geht in LOGO!Soft immer, zurück nur ohne neuere Funktionen | Angabe eines Anwenders aus der Praxis |
| 17 | Ein V8.2-Export aus V9.0 benutzt schon das Datenmodell von V9.0. Felder neuerer Geräte sind vorhanden, aber leer (`null`), zum Beispiel `cloudTransferSetting`, `lcdMessageGlobalInfo`, `tagTableInfo`, `watchTableInfo` | gelesen |
| 18 | Das Gerät ist eine Klasse in `fHardware`. Jedes neuere Gerät erbt vom älteren: ... `Logo6` → `Logo7` → `Logo8` → `Logo8Update1` | gelesen |
| 19 | Remanenz und eigene Treppenlichtzeiten schreiben | vermutet, Test in LOGO!Soft offen |
| 20 | Komparator schreiben | simuliert |
| 21 | V9.0, Gerät 8.4: `.lsc` und `.lld` normal gespeichert sind verschlüsselt (Anfang `77 71`) | gelesen |
| 22 | V9.0, Gerät 8.4 und 9: UDF-Dateien `.lma` sind XML mit lesbarem Gerätenamen, `Header` und `Body` sehen aber wie Zufall aus | gelesen, Verschlüsselung vermutet |
| 23 | Gerätenamen in `.lma`: `Logo8Update4UDF` = 8.4, `Logo9UDF` = 9. Die Klassen heißen demnach wohl `Logo8Update4` und `Logo9` | Name gelesen, Klasse vermutet |
| 24 | Gerät 8.4 als V8.2 gespeichert: Gerät wird auf `Logo8Update1` umgesetzt, keine neueren Klassen in der Datei | gelesen |
| 25 | Die Zahl nach dem Kopf verschlüsselter Dateien (`83 00`, `84 00`, `90 01`) ist die Geräteversion, nicht die Programmversion | vermutet |
| 26 | Kontaktplan `.lld`, als V8.2 gespeichert, ist offen und bytegleich wieder schreibbar. Gleicher Aufbau wie `.lsc`, dazu eigene KOP-Klassen, siehe [format.md](format.md) | gelesen |
| 27 | `.lgo` ist reiner Text (Windows-1252, eine Angabe je Zeile), auch bei Gerät 9: Zahlen, dann Texte wie Merkernamen | gelesen |
| 28 | `.lgo` ist das alte Format von LOGO!Soft Standard, ohne Blockpositionen und laut Hilfe für 0BA8 und neuer nicht unterstützt | Siemens-Hilfe 04/2026, S. 60 und 62, zitiert nach SmailG/plc-programming |
| 29 | Eine für Gerät 9 gespeicherte `.lgo` wird beim Öffnen zu Gerät 0BA1, die Blockpositionen fehlen. Als Weg zu neueren Geräten unbrauchbar | in LOGO!Soft geprüft |
| 30 | Kontaktpläne schreiben: Schließer, Öffner, Parallelzweige, Spule, negierte Spule, Merker, Einschaltverzögerung | simuliert |
| 31 | Wochenschaltuhr: Tage und Zeiten der Nocken schreiben, siehe [format.md](format.md) | simuliert |
| 32 | Meldetext: feste Texte, Nummer und Priorität schreiben | simuliert |
| 33 | Platzhalter im Meldetext: Zustand von I, Q, M und Werte von Einschaltverzögerung, Zähler, Wochenschaltuhr, siehe [format.md](format.md) | gelesen, Schreiben noch nicht simuliert |
| 34 | Uhr-Blöcke enthalten im `SimpleDateFormat` den Erstellzeitpunkt der Datei und die Zeitzone | gelesen |

## Offene Fragen

| Frage | Was hilft |
|---|---|
| Wie sind Werte von Jahres- und astronomischer Uhr kodiert? | V8.2-Datei mit eingestellten, bekannten Werten |
| Weitere Platzhalter im Meldetext: Datum, Uhrzeit, Balken, Analogwerte, andere Blöcke, Blöcke ab B247 | V8.2-Dateien mit bekannten Platzhaltern |
| PI-Regler, Arithmetik, MUX schreiben | V8.2-Datei mit bekannten Werten |
| Bedeutung der zweiten Zahl im Kopf und von `fAllocatedTimer`, `fData`, `fParameter` | Dateien vergleichen, die sich in genau einem Punkt unterscheiden |
| Kontaktplan: Kommentare, weitere Zeiten, Zähler und andere Funktionen | V8.2-`.lld` mit diesen Elementen |
| Aufbau von `.lnp`, `.mnp` | kleine Beispieldateien |
| Ist `.lma` für Gerät 8.2 oder älter lesbar? | UDF mit solchem Gerät speichern |
| Aufbau der Geräteklassen nach `Logo8Update1` (Felder und `serialVersionUID`) | nur aus einer unverschlüsselten Datei ablesbar, bisher keine bekannt |

## Umgang mit V8.3 und neuer

Ziel ist, neuere Geräte und Funktionen **über unverschlüsselte Dateien** zu unterstützen, die LOGO!Soft selbst schreibt.
Entschlüsseln, Schlüssel suchen oder LOGO!Soft dekompilieren gehört nicht dazu.

Stand 25.12.2026: Kein geprüfter Dateityp für Geräte ab 8.3 ist offen lesbar, außer dem veralteten `.lgo`. Eine eigene Datei mit neuerem Gerät lässt sich deshalb nicht
bauen, weil für die Geräteklasse Felder und Kennung fehlen. Weg für neuere Geräte: als V8.2 erzeugen, in LOGO!Soft öffnen, Gerät umstellen.
