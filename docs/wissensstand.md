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
| 19 | Komparator, Remanenz und eigene Treppenlichtzeiten schreiben | vermutet, Test in LOGO!Soft offen |

## Offene Fragen

| Frage | Was hilft |
|---|---|
| Wie sind Werte von Wochen-, Jahres- und astronomischer Uhr kodiert? | V8.2-Datei mit eingestellten, bekannten Werten |
| Vorlagen für Relais, Merker, Zähler, Schwellwert, Komparator, Verstärker fehlen im Repo (Code ist fertig) | V8.2-Datei mit je einem Block |
| Meldetext, PI-Regler, Arithmetik, MUX schreiben | V8.2-Datei mit bekannten Werten |
| Bedeutung der zweiten Zahl im Kopf und von `fAllocatedTimer`, `fData`, `fParameter` | Dateien vergleichen, die sich in genau einem Punkt unterscheiden |
| Aufbau von `.lld`, `.lnp`, `.mnp` | kleine Beispieldateien |
| Welche Gerätearten und Dateitypen speichert V8.3+ unverschlüsselt? Zuerst `.lma` prüfen, die Siemens-Hilfe nennt nur Schaltpläne, `.snp` und `.wnp` als verschlüsselt | dieselbe kleine Schaltung je Gerät und Dateityp speichern, Dateianfang vergleichen |
| Wie heißen die Geräteklassen nach `Logo8Update1`? | unverschlüsselte Datei mit neuerem Gerät |

## Umgang mit V8.3 und neuer

Ziel ist, neuere Geräte und Funktionen **über unverschlüsselte Dateien** zu unterstützen, die LOGO!Soft selbst schreibt.
Entschlüsseln, Schlüssel suchen oder LOGO!Soft dekompilieren gehört nicht dazu.
