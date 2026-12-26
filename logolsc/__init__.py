"""LOGO!Soft-Comfort-Dateien (.lsc und .lld bis V8.2) lesen, ändern und erzeugen."""
from .stream import lade, schreibe, dumps, feld, setze, klasse, elemente, VerschluesseltError
from .plan import Plan, zustand, wert
from .kontaktplan import Kontaktplan
