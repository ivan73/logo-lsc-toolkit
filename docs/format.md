# Aufbau einer .lsc-Datei

Ermittelt durch Vergleich selbst angelegter Beispieldateien, ohne LOGO!Soft zu dekompilieren. Nicht von Siemens dokumentiert, kann sich mit jeder Version ändern.
**[?]** = Vermutung.

## Rahmen

Java-Serialisierung (`AC ED 00 05`), alle Zahlen Big Endian.

| Teil | Inhalt |
|---|---|
| `77 10` + 16 Byte | vier `int`: Dateiversion **[?]** (gesehen: 8, 9), unbekannt (gesehen: 0, 4), Zoom in % **[?]**, **Anzahl der Zeichenobjekte** |
| n Objekte | Blöcke, Kommentare, Leitungen |
| letztes Objekt | `LogoDrawing` mit Seite, Kommentaren, Verweis auf den Schaltplan |

Stimmt die Anzahl im Kopf nicht mit den Objekten überein, ist die Datei falsch aufgebaut.

### Verschlüsselte Dateien

Normal gespeicherte Dateien ab V8.3 sind verschlüsselt. Sie beginnen mit `77 71` statt `77 10`. Nach den vier Zahlen folgt
vermutlich die Geräteversion (`83 00` = 8.3, `84 00` = 8.4, `90 01` = 9) und dann Daten, die statistisch wie Zufall aussehen.

Eine neuere Version kann aber unverschlüsselt **als V8.2** speichern. In so einer Datei steht als Programmversion weiterhin
die neue, zum Beispiel 9.0. Die Versionsangabe allein sagt also nichts über die Verschlüsselung, nur der Dateianfang.

Weg: in LOGO!Soft öffnen und als V8.2 speichern. Dieses Projekt versucht nicht, die Verschlüsselung zu umgehen.

## Wichtige Objekte

Klassen liegen unter `DE.siemens.ad`, Zeichenklassen zum Teil unter `CH.ifa.draw`.

| Objekt | Rolle |
|---|---|
| `WiringDiagram` | der Schaltplan, genau einmal je Datei |
| `fBlockVector` | alle Blöcke |
| `fBlockResource` | belegte Nummern, Wert 2 = belegt. Index 0 = B, 6 = I, 7 = Q, 10 = M, 11 = AI, 16 = AM, 20 = X. Unbenutzte Arten fehlen (`null`) |
| `BlockFigure` | gezeichneter Block, verweist mit `fBlock` auf die Logik |
| `FixedElbowConnection` | gezeichnete Leitung |
| `CommentTextFigure`, `CommentParameter` | Kommentar als Zeichnung und als Text |
| `InputNamesManager` | Anschlussnamen (`I1` → Text) |

### Verbindungen

Eine Verbindung steht an **drei** Stellen, die zusammenpassen müssen:

1. Eingang: `fPreviousConnector` → Ausgang
2. Ausgang: `fNextConnectors` enthält den Eingang
3. Zeichnung: `FixedElbowConnection` mit `fStart`, `fEnd` und `fPoints`

Negiert wird nur über `fNegated = true` am Eingang.

### Zeiten

`fTimer.fParamTime` ist ein Objekt der Einheit (`HighResolutionSeconds`, `Minutes`, `Hours`), `fTime` darin steht
in **Millisekunden**, auch bei `Minutes`. Der Text am Block (`Rem=off`, `05:00s+`) ist getrennt gespeichert
(`ParameterTextFigure`) und muss mitgeändert werden. Zwei Zeiten: `fHTimer` und `fLTimer`.

Beim Wechsel der Einheit müssen `fParamTime` und `fPassedTime` dieselbe Klasse bekommen. Anzeige: `05:00s` = Sekunden:Hundertstel,
`02:00m` = Minuten:Sekunden, `12:30h` = Stunden:Minuten.

### Remanenz

`fRemanence.fRemanence` am Parameterobjekt, dazu der Text `Rem=on` oder `Rem=off`.

### Relais und Zähler

| Block | Felder am Parameterobjekt |
|---|---|
| Stromstoßrelais | `fPreference` = `RS` oder `SR` |
| Vor-/Rückwärtszähler | `fOn`/`fOff` → `fIntValueProperties.currentValue`, `fStartValue` |

### Analogblöcke

Gain und Offset stehen in `fMeasurement.fSensor`, Gain mit 100 multipliziert. `fMinMeasuredValue` und `fMaxMeasuredValue`
müssen dazu passen: innerer Wert × Gain / 100 + Offset. Schwellen stehen doppelt:

| Block | Schwellen |
|---|---|
| Schwellwertschalter | `fTrigger`/`fLowTrigger` und `fOnTrigger`/`fOffTrigger` |
| Komparator | `fOn`/`fOff` und `fOnTrigger`/`fOffTrigger` |

### Wochenschaltuhr

`ClockBlock` hat drei Parametereingänge `No 1` bis `No 3`, jeder mit einem `CamParameter`:

| Feld | Bedeutung |
|---|---|
| `fCurrentMode` | 11 = `ModeUniversal`, freie Wahl der Tage |
| `fAvailableModes[11].fLogoMode` | Bitmaske: So 1, Mo 2, Di 4, Mi 8, Do 16, Fr 32, Sa 64 |
| `fAvailableModes[11].fDays` | dieselben Tage als Zahlen, So 1 bis Sa 7 |
| `fOnTime`, `fOffTime` | `fTime` in ms ab Mitternacht, `fInactive` = true für `--:--` |

### Meldetext

`MessageBlock`, Eingang `P` → `MessageParameter`: `fMsgNumber` fortlaufend ab 0, `fPriority` als `Integer`, `fReceipt` = Quittierung.
`fMessageRTFs` enthält zwei `MessageText` mit je 6 Zeilen (`MessageLineRTF`). `fContents` sind 45 Zahlen:
32 Zeichencodes (ISO 8859-1, mit Leerzeichen aufgefüllt), danach Nullen.

Platzhalter stehen als Steuercodes im Text, die Position im Feld ist die Spalte in der Anzeige:

| Codes | Bedeutung | Breite |
|---|---|---|
| `20, k, art, nr, 0, 0, 0, 0` | Zustand einer Klemme. `k` = Schlüssel in `fIONameInfo`, `art` = 6 für I, 7 für Q, 10 für M, `nr` ab 0 | 8 Zeichen |
| `21, block, par, 0` | Wert eines Blocks. `block` = Blocknummer + 9 (B001 = 10) | Uhrzeit 5, Zeit und Zählerstand 6 Zeichen, Zählerstand rechtsbündig |

`fIONameInfo` ist eine `HashMap` von `k` (`Integer`) auf 16 Zeichencodes: 8 für den Zustand 0, 8 für den Zustand 1.
`k` läuft über alle Zeilen und Meldetexte weiter.
Von 32 Zeichen je Zeile zeigt die Simulation am LOGO!-Display 16 und am LOGO! TD 20.

| Block | `par` |
|---|---|
| Einschaltverzögerung | 0 = aktuelle Zeit |
| Vor-/Rückwärtszähler | 0 = Zählerstand |
| Wochenschaltuhr | 1 = Einschaltzeit, 2 = Ausschaltzeit von Nocken 1 |

### Blöcke aus älteren Dateien

Blöcke aus älteren Dateien haben fast denselben Aufbau. Beim Übernehmen: fehlende Felder mit `null`/0 auffüllen (bekannt:
`PrintImageFigure.lcdMessage`), Hardware und Schaltplan auf die Zieldatei umhängen, Verweise auf andere Blöcke lösen.

### Simulationsart der Eingänge

`fSimulationParameter` → `InputSimulationParameter.fSwitchMode`:

| Wert | Art |
|---|---|
| 0 | Schalter |
| 1 | Taster, Schließer |
| 2 | Frequenz (`fAnalogousValue` = 1.0 bei 1 Hz) |
| 8 | Taster, Öffner (`fBinaryValue` = true) |

Achtung: `fSimulationType` am Eingangsblock sieht passend aus, wirkt aber nicht.

### Verweise auf andere Blöcke

Parameter wie `On = B86` stecken in `AnalogOrBlockReference`/`IntegerOrBlockReference`. Das Ziel ist
`fReferenceItem.fParameter.fBlock`. Das direkte `fParameter` zeigt nur auf den **eigenen** Block.
Bei Zeiten ist `fParamTime` dann ein Objekt `Reference`.

Analoge Arithmetik: `operator` 0 = +, 1 = −, 2 = ×, 3 = ÷; `opPRI` = Rangfolge, höherer Wert zuerst.

### UDF

`UDFBlock` enthält seine inneren Blöcke in `children`. Ein- und Ausgänge laufen über `DeputyBlock`
(`fInDeputies`, `fOutDeputies`): Die Quelle einer Leitung ist der Deputy, nicht der UDF-Block selbst.
UDFs haben eigene Nummern, B2 und UDF 2 können gleichzeitig vorkommen.

## Kontaktplan (.lld)

Rahmen und Kopf wie bei `.lsc`.

| Objekt | Rolle |
|---|---|
| `LogoDrawingKOP`, `WiringDiagramKop` | ersetzen `LogoDrawing` und `WiringDiagram` |
| `LeftPowerRailBlock`, `LeftPowerRailFigure` | linke Stromschiene, erstes Zeichenobjekt, nicht in `fBlockVector` |
| `ContactBlock`, `NegativContactBlock` | Schließer und Öffner. `fNumberPrefix` (`I`, `Q`, `M`, `T`) und `fBlockNumber` nennen die Klemme |
| `CoilBlock`, `NegativCoilBlock` | Spule und negierte Spule. `fReferencedOutputBlock` zeigt auf `OutputBlock` oder `MarkerBlock` |
| `OnDelayBlock` | wie im Funktionsplan, aber mit `fBlockNumberPrefix` = `T` |

**Woher ein Kontakt seinen Wert hat:** `fValueSourceInConnector.fPreviousConnector` zeigt bei I auf einen gemeinsamen `InputBlock`,
bei Q und M auf den Ausgang der **Spule**, bei T auf den Ausgang des Zeitglieds. Der Ausgang dort führt den Kontakt in
`fNextConnectors`.

**Parallelzweige:** Enden mehrere Zweige an einem Eingang, steht der erste in `fPreviousConnector`, alle zusammen stehen in
`fPreviousConnectors`, und `fMultiConnection` ist `true`.

In `fBlockResource` sind alle Klemmen als belegt markiert. Bei B (Index 0) zählen die Zeitglieder.

Raster: Spalten bei x = 101, 196, 291, 386, 481, Zeilen ab y = 108 alle 95. Leitung von der Schiene beginnt bei x = 24.
Ihr Anfang ist ein `ShortestDistanceConnector` mit `fRequestionPoint`.

## Zeichnen

- Koordinaten beziehen sich auf die linke obere Ecke des Blocks (24 × 34).
- Ausgang bei `x+31, y+15`, erster Eingang bei `x-6, y+5` (Q: `y+15`), weitere Eingänge meist 10 tiefer.
- Kommentar bei `x-19, y-29`, Blocknummer etwa `y-14`, Parametertext ab `y+49`.
- Querformat A4: rund 780 × 500 nutzbar.

| Leitung | Verhalten von LOGO!Soft |
|---|---|
| nach rechts, eine senkrechte Strecke | Knickstelle bleibt |
| nach links mit Umweg (6 Punkte) | bleibt wie gespeichert |
| nach rechts mit Umweg | wird vereinfacht und kann dann durch Blöcke laufen |

Offene Fragen und Belege: [wissensstand.md](wissensstand.md)
