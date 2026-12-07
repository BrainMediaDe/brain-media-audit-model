"""
Brain-Media Audit Model (BAM) Core - bam_state.py

Copyright (c) 2026 Dr. Holger Reibold / Brain-Media.de
https://brain-media.de

Lizenz: GNU Affero General Public License v3.0 (AGPLv3)
Siehe LICENSE-Datei im Repository-Root.

Teil von "Brain-Media Audit Model (BAM) Core"
https://github.com/BrainMediaDe/brain-media-audit-model

Zustandsspeicher: liest und schreibt die Zustandsdateien aus
schema/bam-state.schema.json.

Bis 3.0 entstand der Zustand im Browser und wurde von Hand
exportiert. Das war fuer die Einzeldatei stimmig und fuer eine
Betriebsumgebung nicht: Zwei Browser fuehrten zwei Staende, eine
Pruefung pruefte den zuletzt abgelegten statt den geltenden, und ein
abgelaufener Nachweis fiel niemandem auf. Dieses Modul macht den
Zustand zu etwas, das auf dem Server liegt.

Drei Festlegungen, jede mit ihrem Preis:

1. Eine Datei je Organisation, kein Datenbankserver. Sichern heisst
   kopieren. Preis: Gleichzeitige Schreibzugriffe gehen nur ueber die
   Sperre unten, nicht nebenlaeufig.
2. Geschrieben wird nur ueber lese-aendere-schreibe unter einer
   exklusiven Dateisperre, und der Austausch der Datei ist atomar.
   Preis: Ein haengender Prozess haelt die Sperre bis zu seinem Ende.
3. Jeder Schreibzugriff wird gegen das Schema geprueft, bevor er
   liegen bleibt. Preis: Laufzeit, und das Schema muss mitgeliefert
   werden.

Ohne beschreibbares Zustandsverzeichnis arbeitet BAM wie bisher. Die
Einzeldatei soll weiter funktionieren.
"""

import fcntl
import hashlib
import json
import os
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path

try:
    import jsonschema
except ImportError:  # pragma: no cover
    jsonschema = None

BASE_DIR = Path(__file__).parent
SCHEMA_PATH = BASE_DIR / "schema" / "bam-state.schema.json"

# Ein Bezeichner wird Teil eines Dateinamens. Deshalb eng gefasst und
# nicht nur von Pfadtrennern befreit: Was nicht auf dieses Muster
# passt, wird abgewiesen, statt zurechtgebogen zu werden.
ID_MUSTER = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")

FORMAT = "bam-state-2"
STATE_VERSION = "2.0"


class StateFehler(Exception):
    """Vorgang abgelehnt. Die Meldung ist fuer den Anwender gedacht."""

    def __init__(self, text, status=400, details=None):
        super().__init__(text)
        self.text = text
        self.status = status
        self.details = details or []


def jetzt():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace(
        "+00:00", "Z")


def _schema():
    if not SCHEMA_PATH.is_file():
        raise StateFehler(
            f"Zustandsschema nicht gefunden: {SCHEMA_PATH}", status=500)
    with open(SCHEMA_PATH, encoding="utf-8") as f:
        return json.load(f)


def pruefe_schema(daten):
    """Gibt eine Liste von Fundstellen zurueck, leer heisst sauber."""
    if jsonschema is None:
        return ["jsonschema ist nicht installiert, die Pruefung entfaellt"]
    fehler = []
    validator = jsonschema.Draft202012Validator(_schema())
    for f in sorted(validator.iter_errors(daten), key=lambda e: list(e.path)):
        pfad = "/".join(str(p) for p in f.path) or "(Wurzel)"
        fehler.append(f"{pfad}: {f.message}")
    return fehler


class Zustandsspeicher:
    """Ein Verzeichnis mit Zustandsdateien."""

    def __init__(self, verzeichnis):
        self.dir = Path(verzeichnis)

    # -- Grundlagen ---------------------------------------------------

    def schreibbar(self):
        """Kann hier wirklich geschrieben werden?

        Nicht geraten, sondern ausprobiert. Ein Ordner kann vorhanden
        und trotzdem schreibgeschuetzt sein, etwa wenn ein Container
        ihn nur lesend eingebunden hat. Dann soll BAM das vorher
        wissen und nicht erst beim Speichern.
        """
        try:
            self.dir.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=self.dir, prefix=".probe-"):
                pass
            return True
        except OSError:
            return False

    def _pfad(self, sid):
        if not ID_MUSTER.match(sid or ""):
            raise StateFehler(
                "Ungueltiger Bezeichner. Erlaubt sind Kleinbuchstaben, "
                "Ziffern, Bindestrich und Unterstrich, bis 64 Zeichen.",
                status=400)
        return self.dir / f"{sid}.json"

    def _sperrpfad(self, sid):
        return self.dir / f".{sid}.lock"

    @staticmethod
    def _etag(rohdaten):
        return hashlib.sha256(rohdaten).hexdigest()[:32]

    # -- Lesen --------------------------------------------------------

    def liste(self):
        if not self.dir.is_dir():
            return []
        eintraege = []
        for p in sorted(self.dir.glob("*.json")):
            if p.name.startswith("."):
                continue
            try:
                with open(p, "rb") as f:
                    roh = f.read()
                d = json.loads(roh.decode("utf-8"))
            except (OSError, ValueError):
                continue
            eintraege.append({
                "id": p.stem,
                "organisation": (d.get("organisation") or {}).get("name"),
                "canon": (d.get("canon") or {}).get("model_version"),
                "assessments": len(d.get("assessments") or {}),
                "updated": d.get("updated"),
                "etag": self._etag(roh),
            })
        return eintraege

    def lies(self, sid):
        p = self._pfad(sid)
        if not p.is_file():
            raise StateFehler(f"Kein Zustand mit dem Bezeichner {sid}.",
                              status=404)
        with open(p, "rb") as f:
            roh = f.read()
        try:
            return json.loads(roh.decode("utf-8")), self._etag(roh)
        except ValueError as e:
            raise StateFehler(f"Zustandsdatei {sid} ist kein gueltiges JSON: {e}",
                              status=500)

    # -- Schreiben ----------------------------------------------------

    def _schreibe_atomar(self, p, daten):
        text = json.dumps(daten, ensure_ascii=False, indent=2) + "\n"
        roh = text.encode("utf-8")
        fd, tmp = tempfile.mkstemp(dir=self.dir, prefix=f".{p.stem}-", suffix=".tmp")
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(roh)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, p)
        except BaseException:
            try:
                os.unlink(tmp)
            except OSError:
                pass
            raise
        return self._etag(roh)

    def aendere(self, sid, aenderung, if_match=None, anlegen=False):
        """Lese-aendere-schreibe unter exklusiver Sperre.

        `aenderung` bekommt den Zustand und gibt entweder None zurueck
        oder einen Historieneintrag beziehungsweise eine Liste davon.
        Ein Vorgang ohne Historieneintrag ist erlaubt, aber selten
        richtig: Die Historie ist der Grund, warum der Zustand
        pruefbar ist.
        """
        if not self.schreibbar():
            raise StateFehler(
                "Dieser BAM-Stand hat kein beschreibbares "
                "Zustandsverzeichnis. Setzen Sie BAM_STATE_DIR auf einen "
                "Ordner, in den geschrieben werden darf.", status=503)

        p = self._pfad(sid)
        sperre = self._sperrpfad(sid)
        with open(sperre, "a+") as lock:
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
            try:
                if p.is_file():
                    with open(p, "rb") as f:
                        roh = f.read()
                    daten = json.loads(roh.decode("utf-8"))
                    etag = self._etag(roh)
                elif anlegen:
                    daten, etag = None, None
                else:
                    raise StateFehler(
                        f"Kein Zustand mit dem Bezeichner {sid}.", status=404)

                # Verlorene Aenderung verhindern: Wer einen Stand
                # mitschickt, bekommt die Aenderung nur, wenn sie noch
                # auf denselben Stand trifft. Zwei offene Browserfenster
                # sind der Normalfall, nicht der Sonderfall.
                if if_match and etag and if_match != etag:
                    raise StateFehler(
                        "Der Zustand wurde zwischenzeitlich von anderer "
                        "Stelle geaendert. Laden Sie ihn neu und wiederholen "
                        "Sie den Vorgang.", status=409)

                eintraege = aenderung(daten)
                if isinstance(eintraege, tuple):
                    daten, eintraege = eintraege
                if daten is None:
                    raise StateFehler("Die Aenderung hat keinen Zustand "
                                      "hinterlassen.", status=500)

                if eintraege:
                    if isinstance(eintraege, dict):
                        eintraege = [eintraege]
                    daten.setdefault("history", []).extend(eintraege)
                daten["updated"] = jetzt()

                fehler = pruefe_schema(daten)
                if fehler:
                    raise StateFehler(
                        "Die Aenderung haette eine ungueltige Zustandsdatei "
                        "ergeben und wurde nicht gespeichert.",
                        status=422, details=fehler[:20])

                neuer_etag = self._schreibe_atomar(p, daten)
                return daten, neuer_etag
            finally:
                fcntl.flock(lock.fileno(), fcntl.LOCK_UN)

    # -- Anlegen ------------------------------------------------------

    def neu(self, sid, organisation, canon, note=None):
        def anlegen(vorhanden):
            if vorhanden is not None:
                raise StateFehler(
                    f"Es gibt bereits einen Zustand mit dem Bezeichner {sid}.",
                    status=409)
            daten = {
                "format": FORMAT,
                "state_version": STATE_VERSION,
                "canon": canon,
                "organisation": {"name": organisation},
                "assessments": {},
                "history": [],
            }
            if note:
                daten["organisation"]["note"] = note
            return daten, {
                "at": jetzt(),
                "action": "scope_set",
                "note": f"Zustand angelegt fuer {organisation}.",
            }

        return self.aendere(sid, anlegen, anlegen=True)


def eintrag(action, target=None, von=None, nach=None, note=None, by=None):
    """Historieneintrag. `von` und `nach` heissen im Schema from/to."""
    e = {"at": jetzt(), "action": action}
    if by:
        e["by"] = by
    if target:
        e["target"] = target
    if von is not None:
        e["from"] = von
    if nach is not None:
        e["to"] = nach
    if note:
        e["note"] = note
    return e
