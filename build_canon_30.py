#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_canon_30.py — fuehrt bam_database.json von 2.1 auf 3.0.

3.0 ist die Zustandswende. Der Kanon beschreibt ab dieser Version nur
noch den Rechtsakt, nicht mehr den Stand einer Organisation.

Am Kanon aendert sich dafuer genau eine Sache, und die ist ein Bruch:

**Das Feld `status` entfaellt.** Es fuehrte eine Bewertung
("ausstehend", "in_umsetzung", "erfuellt") in einer Datei, die frei
lizenziert, versioniert und mit einer DOI zitiert wird. Alle 59
Objekte standen auf "ausstehend". Der Wert trug also keine
Information und war trotzdem ein Versprechen an jeden Nutzer, er
koenne dort seinen Stand hinterlegen. Wer das tat, hatte seine
Bewertung in einer Datei, die beim naechsten Modell-Update
ueberschrieben wird. Der Stand gehoert in die Zustandsdatei nach
schema/bam-state.schema.json.

Was 3.0 ausmacht, steht deshalb nicht im Kanon, sondern daneben: das
Zustandsformat und der Evidence Layer. Der Kanon wird kleiner, nicht
groesser. Das ist der Punkt.

**Verworfen:** Ein erster Entwurf wollte `evidence.review_interval`
in den Kanon schreiben, also je Nachweisart ein Prueffintervall. Das
waere Erfindung gewesen. Fuer einen Berechtigungsreview nennt kein
Rechtsakt ein Intervall; die Frequenz ist eine Festlegung der
Organisation. Wo ein Rechtsakt doch eine nennt, steht sie schon im
Fristenmodell als `recurring` (DORA Art. 24 Abs. 6, DORA Art. 26
Abs. 1, § 39 BSIG). Das Intervall je Nachweis gehoert damit in die
Zustandsdatei, und dort traegt es die Angabe, woraus es sich ergibt.

Aufruf:  python3 build_canon_30.py [--dry-run]
"""

import json
import sys
from pathlib import Path

DB = Path(__file__).with_name("bam_database.json")
MODELL = "3.0"
SCHEMA = "2.0"
RELEASED = "2026-11-29"

# Feldnamen, die den Stand einer Organisation beschreiben und deshalb
# nicht in den Kanon gehoeren. Die Pruefung unten laeuft gegen diese
# Liste, damit ein solches Feld nicht beim naechsten Mal unbemerkt
# wieder hineinwaechst.
ZUSTANDSFELDER = {
    "status", "gap", "gap_status", "owner", "verantwortlicher",
    "assigned_to", "target_date", "zieldatum", "completed_at",
    "erledigt", "fortschritt", "progress", "evidence_uri",
    "evidence_file", "letzte_pruefung", "last_review", "kommentar",
    "comment", "note_intern",
}

# Begruendete Ausnahmen: Felder aus der Liste, die im Kanon doch eine
# Aussage ueber den Rechtsakt treffen.
ERLAUBT = {
    # remediation.deadline ist kein Datum, sondern ein Horizont
    # ("sofort", "kurzfristig", "mittelfristig") und damit eine
    # Einschaetzung der Dringlichkeit aus dem Rechtsakt.
    ("remediation", "deadline"),
}


def zustandsfelder_finden(db):
    """Sucht Felder, die eine Organisation beschreiben statt den Rechtsakt."""
    treffer = []

    def walk(node, pfad, eltern):
        if isinstance(node, dict):
            for k, v in node.items():
                if k in ZUSTANDSFELDER and (eltern, k) not in ERLAUBT:
                    treffer.append((f"{pfad}/{k}", v))
                walk(v, f"{pfad}/{k}", k)
        elif isinstance(node, list):
            for i, v in enumerate(node):
                walk(v, f"{pfad}[{i}]", eltern)

    for i, o in enumerate(db.get("objects", [])):
        walk(o, f"objects[{i}]:{o.get('bam_id')}", None)
    return treffer


def main():
    dry = "--dry-run" in sys.argv
    db = json.loads(DB.read_text(encoding="utf-8"))

    # Auch 3.0.1 und spaeter: nur pruefen, nie auf 3.0 zurueckschreiben.
    if int(str(db.get("version", "0")).split(".")[0]) >= 3:
        print(f"Datenbank steht schon auf {db.get('version')}.")
        rest = zustandsfelder_finden(db)
        if rest:
            print(f"FEHLER: {len(rest)} Zustandsfelder im Kanon:")
            for p, v in rest[:10]:
                print(f"  {p} = {v!r}")
            return 1
        print("Keine Zustandsfelder im Kanon.")
        return 0

    vorher = zustandsfelder_finden(db)
    print(f"Zustandsfelder im Kanon von {db.get('version')}: {len(vorher)}")
    gruppen = {}
    for p, v in vorher:
        feld = p.rsplit("/", 1)[-1]
        gruppen.setdefault(feld, []).append(v)
    for feld, werte in sorted(gruppen.items()):
        eindeutig = sorted({repr(w) for w in werte})
        print(f"  {feld}: {len(werte)}x, Werte {', '.join(eindeutig[:4])}")

    entfernt = 0
    for o in db.get("objects", []):
        if "status" in o:
            del o["status"]
            entfernt += 1

    db["version"] = MODELL
    db["schema_version"] = SCHEMA
    db["released"] = RELEASED
    db["description"] = (
        "BAM Core 3.0. Der Kanon beschreibt den Rechtsakt: Anforderung, "
        "Gap-Check, Remediation, Risiko, Control, Nachweisvorlage und "
        "Frist. Der Stand einer Organisation steht nicht hier, sondern "
        "in einer Zustandsdatei nach schema/bam-state.schema.json. Die "
        "Trennung ist der Bruch, der die Hauptversion begründet."
    )

    nachher = zustandsfelder_finden(db)
    print(f"\nstatus entfernt: {entfernt} Objekte")
    if nachher:
        print(f"ABBRUCH: {len(nachher)} Zustandsfelder sind noch im Kanon:")
        for p, v in nachher[:10]:
            print(f"  {p} = {v!r}")
        return 1
    print("Kanon frei von Zustandsfeldern.")

    if dry:
        print("\nDry-Run, nichts geschrieben.")
        return 0

    DB.write_text(json.dumps(db, ensure_ascii=False, indent=2) + "\n",
                  encoding="utf-8")
    print(f"geschrieben: {DB}  (Modell {MODELL}, Schema {SCHEMA})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
