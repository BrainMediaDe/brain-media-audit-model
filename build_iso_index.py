#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_iso_index.py — erzeugt iso27001_2022.controls[].bam_ids aus den
Objekten.

Entscheidung mit 2.1: Massgeblich ist `iso27001_2022_controls` je
Objekt. Die Rueckrichtung im Katalog wird daraus erzeugt und nicht mehr
von Hand gepflegt. Zwei handgepflegte Richtungen laufen auseinander,
und sie sind in 2.0.6 bei 13 von 93 Controls auseinandergelaufen.

Titel, Abdeckungsangabe und Kapitelzuordnung im Katalog bleiben
handgepflegt; nur die Verweise werden erzeugt.

Aufruf:  python3 build_iso_index.py [--check] [--db bam_database.json]

--check schreibt nicht, sondern gibt 1 zurueck, wenn der Katalog nicht
dem Stand der Objekte entspricht. Fuer die CI.
"""

import argparse
import json
import sys
from pathlib import Path


def forward(db):
    """Control -> Menge der Objekte, die es belegen."""
    fwd = {}
    for o in db.get("objects", []):
        for c in o.get("iso27001_2022_controls") or []:
            fwd.setdefault(c, set()).add(o["bam_id"])
    return fwd


def sortkey(bid):
    return bid


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default="bam_database.json")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()

    path = Path(args.db)
    db = json.loads(path.read_text(encoding="utf-8"))
    cat = (db.get("iso27001_2022") or {}).get("controls") or {}
    if not cat:
        print("Kein ISO-Katalog in iso27001_2022.controls gefunden.")
        return 1

    fwd = forward(db)

    unbekannt = sorted(set(fwd) - set(cat))
    if unbekannt:
        print("FEHLER: Objekte verweisen auf Controls, die der Katalog "
              "nicht kennt: " + ", ".join(unbekannt))
        return 1

    geaendert = []
    for ctrl, entry in cat.items():
        alt = list(entry.get("bam_ids") or [])
        neu = sorted(fwd.get(ctrl, set()), key=sortkey)
        if alt != neu:
            geaendert.append((ctrl, len(alt), len(neu)))
            if not args.check:
                entry["bam_ids"] = neu

    if args.check:
        if geaendert:
            print(f"FEHLER: {len(geaendert)} Controls im Katalog weichen vom "
                  f"Stand der Objekte ab. build_iso_index.py ausfuehren.")
            for ctrl, a, n in geaendert[:20]:
                print(f"  {ctrl}: {a} -> {n}")
            return 1
        print(f"Katalog aktuell: {len(cat)} Controls, "
              f"{sum(len(v) for v in fwd.values())} Verweise.")
        return 0

    if not geaendert:
        print(f"Keine Aenderung. {len(cat)} Controls.")
        return 0

    belegt = sum(1 for c in cat if fwd.get(c))
    path.write_text(json.dumps(db, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")
    print(f"{len(geaendert)} Controls aktualisiert. "
          f"{belegt} von {len(cat)} Controls durch mindestens ein Objekt "
          f"belegt.")
    for ctrl, a, n in geaendert:
        print(f"  {ctrl}: {a} -> {n}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
