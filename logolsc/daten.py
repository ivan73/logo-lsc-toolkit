"""Tabellen: Kurznamen, Anschlüsse, Speicherbedarf und Gerätegrenzen (LOGO! 8, 0BA8).

Klassennamen, Anschlussnamen, Speicherbedarf und Grenzen sind übernommen aus
https://github.com/SmailG/plc-programming (Pull Request 14, Stand 641d4cb),
MIT License, Copyright (c) 2026 SmailG, siehe docs/quellen.md.
"""

# Kurzname: (Klasse in LOGO!Soft, Programmbytes, Remanenzbytes, Remanenz wählbar)
FUNKTIONEN = {
    "UND": ("AndBlock", 12, 0, False),
    "UND_FLANKE": ("PecAndBlock", 12, 0, False),
    "NAND": ("NandBlock", 12, 0, False),
    "NAND_FLANKE": ("PecNandBlock", 12, 0, False),
    "ODER": ("OrBlock", 12, 0, False),
    "NOR": ("NorBlock", 12, 0, False),
    "XOR": ("XorBlock", 8, 0, False),
    "NICHT": ("NotBlock", 8, 0, False),
    "EINSCHALTVERZ": ("OnDelayBlock", 12, 3, True),
    "AUSSCHALTVERZ": ("OffDelayBlock", 16, 3, True),
    "EINAUSVERZ": ("OnOffDelayBlock", 16, 3, True),
    "SPEICHERNDE_EINSCHALTVERZ": ("RetentiveOnDelayBlock", 16, 3, True),
    "WISCHRELAIS": ("WipingRelayBlock", 12, 3, True),
    "WISCHRELAIS_FLANKE": ("WipingRelayPECBlock", 20, 4, True),
    "IMPULSGEBER": ("AsymPulseGeneratorBlock", 16, 3, True),
    "ZUFALL": ("RandomBlock", 16, 0, False),
    "TREPPENLICHT": ("StairsSwitchBlock", 16, 3, True),
    "KOMFORTSCHALTER": ("ComfortSwitchBlock", 20, 3, True),
    "WOCHENSCHALTUHR": ("ClockBlock", 24, 0, False),
    "JAHRESSCHALTUHR": ("YearClockBlock", 12, 0, False),
    "ASTROUHR": ("AstronomicalClockBlock", 40, 0, False),
    "STOPPUHR": ("StopWatchBlock", 28, 19, True),
    "ZAEHLER": ("CounterBlock", 32, 5, True),
    "SCHWELLWERT": ("AnalogTriggerBlock", 20, 0, False),
    "KOMPARATOR": ("AnalogComparatorBlock", 24, 0, False),
    "VERSTAERKER": ("AmplifierBlock", 12, 0, False),
    "SELBSTHALTERELAIS": ("LatchingRelayBlock", 12, 1, True),
    "STROMSTOSSRELAIS": ("PulseRelayBlock", 12, 1, True),
    "MELDETEXT": ("MessageBlock", 12, 0, False),
}

# Klemmen: Kürzel -> (Klasse, Index in WiringDiagram.fBlockResource, höchste Nummer)
KLEMMEN = {
    "I": ("InputBlock", 6, 24), "Q": ("OutputBlock", 7, 20), "M": ("MarkerBlock", 10, 64),
    "AI": ("AnalogInputBlock", 11, 8), "AM": ("AnalogMarkerBlock", 16, 64),
    "X": ("VirtualOutputBlock", 20, 64),
}
MAX_BLOECKE, MAX_BYTES, MAX_REMANENZ = 400, 8500, 250

# Zeitfelder in der Reihenfolge der Anzeige
ZEITFELDER = {
    "OnDelayBlock": ["fTimer"], "OffDelayBlock": ["fTimer"], "WipingRelayBlock": ["fTimer"],
    "RetentiveOnDelayBlock": ["fTimer"], "OnOffDelayBlock": ["fHTimer", "fLTimer"],
    "AsymPulseGeneratorBlock": ["fHTimer", "fLTimer"], "RandomBlock": ["fHTimer", "fLTimer"],
    "StairsSwitchBlock": ["fTimer", "fTimerToWarning", "fWarningTimer"],
}
# fSwitchMode in InputSimulationParameter
SIMULATION = {"schalter": 0, "schliesser": 1, "frequenz": 2, "oeffner": 8}
