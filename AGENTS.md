# Regeln für KI-Assistenten

Dieses Repo ist ein gemeinsamer Wissensspeicher über das Dateiformat `.lsc` von Siemens LOGO!Soft Comfort.
Hier steht nur allgemeines Formatwissen, nichts über konkrete Anlagen, Personen oder Projekte.

## Einstieg

1. `README.md` (Benutzung), `docs/format.md` (Aufbau), `docs/wissensstand.md` (Belege und offene Fragen) lesen.
2. `python -m unittest discover -s tests -t .` muss fehlerfrei laufen.
3. In der Sprache des Nutzers antworten. Die Dokumentation bleibt deutsch.

## Arbeiten

- `.lsc` nie als Text bearbeiten, immer über `logolsc` laden und schreiben.
- Verschlüsselte Dateien (ab V8.3) nicht knacken, sondern um einen Export als V8.2 bitten.
- LOGO!Soft nicht dekompilieren und keine Teile davon ins Repo legen. Wissen entsteht nur durch den Vergleich
  selbst angelegter Dateien.
- Nach dem Erzeugen `python -m logolsc.zeige datei.lsc plan.png` ausführen und das Bild ansehen.
  Leitungen dürfen nicht durch Blöcke laufen.
- Dem Nutzer klar sagen, was nur berechnet und was in LOGO!Soft simuliert wurde.

## Wissen beitragen

- Befund mit Belegstufe in `docs/wissensstand.md` eintragen, Details in `docs/format.md`.
- Nichts als gesichert eintragen, was nicht an einer Datei oder in LOGO!Soft geprüft wurde.
- Neue Vorlagen klein halten: nur die nötigen Blöcke, neutrale Texte.

## Datenschutz

Dieses Repo ist **öffentlich**. Was einmal hochgeladen ist, bleibt im Verlauf sichtbar.

- Echte Projekte gehören in ein eigenes, privates Repo. Musterblöcke von dort nur über `Plan(weitere=[...])` benutzen.
- Keine Anlagen- oder Kundenprogramme, Namen, Pfade, IP-Adressen oder Kennwörter, auch nicht in Commit-Texten.
- Jede neue `.lsc` vor dem Commit mit `python -m logolsc.anonym datei.lsc` bereinigen. Kommentare, Meldetexte und
  Anschlussnamen zusätzlich selbst prüfen.
- Einen Test dafür gibt es, er findet aber nicht alles.
