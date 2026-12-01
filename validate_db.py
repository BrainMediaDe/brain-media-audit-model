#!/usr/bin/env python3
"""
Brain-Media Audit Model (BAM) Core - validate_db.py

Copyright (c) 2026 Dr. Holger Reibold / Brain-Media.de
Lizenz: GNU Affero General Public License v3.0 (AGPLv3)

Prueft bam_database.json gegen schema/bam-database.schema.json und
zusaetzlich die Regeln, die ein JSON Schema nicht ausdruecken kann:
Eindeutigkeit der Bezeichner, Zusammenhang von Praefix und Regulierung,
Konsistenz des Risikoscores, Aufloesbarkeit aller Verweise.

Diese Pruefung setzt die Zusagen aus docs/IDENTIFIERS.md maschinell
durch. Ein Schema, das nicht erzwungen wird, ist nach wenigen Monaten
falsch.

Aufruf:
    python3 validate_db.py [--db bam_database.json]
                           [--schema schema/bam-database.schema.json]

Rueckgabewert 0, wenn alles passt, sonst 1.

jsonschema ist optional. Fehlt das Paket, laufen die semantischen
Pruefungen trotzdem, und das Skript sagt, was uebersprungen wurde.
"""

import argparse
import json
import re
import sys
from pathlib import Path

# Praefix der bam_id je Regulierung. Neue Kuerzel hier und im Schema
# ergaenzen, siehe docs/IDENTIFIERS.md.
PREFIX = {
    "NIS2": "NIS-2",
    "DORA": "DORA",
    "CRA": "CRA",
    "AIACT": "EU AI Act",
    "DSGVO": "DSGVO",
    "CROSS": "CROSS",
}

# Nummernkreise: 001-899 Fundstelle, 900-999 synthetische Objekte.
SYNTHETIC = range(900, 1000)


class Report:
    def __init__(self):
        self.errors = []
        self.warnings = []

    def error(self, msg):
        self.errors.append(msg)

    def warn(self, msg):
        self.warnings.append(msg)

    def dump(self):
        for w in self.warnings:
            print(f"  Hinweis: {w}")
        for e in self.errors:
            print(f"  FEHLER:  {e}")
        return len(self.errors) == 0


def check_schema(db, schema_path, rep):
    try:
        import jsonschema
    except ImportError:
        rep.warn("jsonschema nicht installiert, Schemapruefung uebersprungen "
                 "(pip3 install jsonschema --break-system-packages)")
        return
    if not schema_path.exists():
        rep.error(f"Schema nicht gefunden: {schema_path}")
        return
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    validator = jsonschema.Draft202012Validator(schema)
    found = sorted(validator.iter_errors(db), key=lambda e: list(e.absolute_path))
    for err in found[:40]:
        where = "/".join(str(p) for p in err.absolute_path) or "(Wurzel)"
        rep.error(f"Schema: {where}: {err.message}")
    if len(found) > 40:
        rep.error(f"Schema: {len(found) - 40} weitere Verstoesse nicht aufgefuehrt")


def check_identifiers(db, rep):
    """Die Zusagen aus docs/IDENTIFIERS.md."""
    objects = db.get("objects", [])
    seen = {}
    for o in objects:
        bid = o.get("bam_id")
        if not bid:
            rep.error("Objekt ohne bam_id")
            continue
        if bid in seen:
            rep.error(f"Doppelte bam_id: {bid}")
        seen[bid] = o

        prefix = bid.split("-", 1)[0]
        expected = PREFIX.get(prefix)
        if expected is None:
            rep.error(f"{bid}: unbekanntes Regulierungskuerzel '{prefix}'")
        elif expected != o.get("regulation"):
            rep.error(f"{bid}: Praefix '{prefix}' passt nicht zu "
                      f"regulation '{o.get('regulation')}'")

        # Nummernkreis: synthetische Objekte ab 900
        m = re.match(r"^[A-Z]+-(\d+)", bid)
        if m:
            num = int(m.group(1))
            if num in SYNTHETIC and not bid.startswith("CROSS"):
                pass  # korrekt als synthetisches Objekt gekennzeichnet
    return seen


def check_lifecycle(db, by_id, rep):
    for o in db.get("objects", []):
        bid = o["bam_id"]
        lc = o.get("lifecycle", "active")
        if lc == "superseded" and not o.get("superseded_by"):
            rep.error(f"{bid}: lifecycle 'superseded' ohne superseded_by")
        for ref in o.get("superseded_by", []) or []:
            if ref not in by_id:
                rep.error(f"{bid}: superseded_by verweist auf unbekannte ID {ref}")
        for ref in o.get("supersedes", []) or []:
            if ref not in by_id:
                rep.error(f"{bid}: supersedes verweist auf unbekannte ID {ref}")


def check_risk(db, rep):
    for o in db.get("objects", []):
        r = o.get("risk") or {}
        li, im, sc = r.get("likelihood"), r.get("impact"), r.get("score")
        if None in (li, im, sc):
            continue
        if li + im != sc:
            rep.error(f"{o['bam_id']}: risk.score {sc} ist nicht "
                      f"likelihood {li} + impact {im}")


def check_iso(db, by_id, rep):
    """Die Zuordnung zum Annex A der Fassung 2022 ist die massgebliche."""
    cat = (db.get("iso27001_2022") or {}).get("controls") or {}
    used = set()
    for o in db.get("objects", []):
        ctrls = o.get("iso27001_2022_controls") or []
        if not ctrls:
            rep.warn(f"{o['bam_id']}: keine ISO-27001:2022-Zuordnung")
        for c in ctrls:
            used.add(c)
            if cat and c not in cat:
                rep.error(f"{o['bam_id']}: Control {c} steht nicht im "
                          f"ISO-Katalog iso27001_2022.controls")
    # Rueckrichtung: Verweise im Katalog muessen aufloesbar sein
    for ctrl, entry in cat.items():
        for bid in entry.get("bam_ids", []) or []:
            if bid not in by_id:
                rep.error(f"ISO-Katalog {ctrl}: unbekannte bam_id {bid}")

    # Ab 2.1 wird iso27001_2022.controls[].bam_ids aus den Objekten
    # erzeugt (build_iso_index.py). Eine Abweichung ist deshalb kein
    # Hinweis mehr, sondern ein vergessener Buildschritt.
    fwd = {}
    for o in db.get("objects", []):
        for c in o.get("iso27001_2022_controls") or []:
            fwd.setdefault(c, set()).add(o["bam_id"])
    abweichend = []
    for ctrl in sorted(cat, key=lambda s: [int(x) for x in s.split(".")]
                       if all(x.isdigit() for x in s.split(".")) else [999]):
        katalog = set(cat[ctrl].get("bam_ids") or [])
        vorwaerts = fwd.get(ctrl, set())
        if katalog != vorwaerts:
            abweichend.append((ctrl, sorted(vorwaerts - katalog),
                               sorted(katalog - vorwaerts)))
    if abweichend:
        rep.error(f"iso27001_2022.controls weicht bei {len(abweichend)} von "
                  f"{len(cat)} Controls vom Stand der Objekte ab. Die "
                  f"Verweise werden ab 2.1 erzeugt: "
                  f"python3 build_iso_index.py")
        for ctrl, fehlt, zuviel in abweichend[:6]:
            teile = []
            if fehlt:
                teile.append("im Katalog fehlt " + ", ".join(fehlt[:4]))
            if zuviel:
                teile.append("im Katalog zuviel " + ", ".join(zuviel[:4]))
            rep.error(f"  {ctrl}: " + "; ".join(teile))
        if len(abweichend) > 6:
            rep.error(f"  und {len(abweichend) - 6} weitere")

    # Die Zusammenfassung muss den Katalog treffen
    meta = db.get("iso27001_2022") or {}
    ist = {"vollständig": 0, "teilweise": 0}
    for entry in cat.values():
        c = entry.get("coverage")
        if c in ist:
            ist[c] += 1
    for feld, wert in (("covered_vollstaendig", ist["vollständig"]),
                       ("covered_teilweise", ist["teilweise"])):
        if meta.get(feld) is not None and meta[feld] != wert:
            rep.error(f"iso27001_2022.{feld} sagt {meta[feld]}, "
                      f"der Katalog enthaelt {wert}")
    if cat and meta.get("coverage_quote"):
        soll = round(100 * ist["vollständig"] / len(cat))
        try:
            ist_quote = int(str(meta["coverage_quote"]).rstrip("% "))
        except ValueError:
            ist_quote = None
        if ist_quote is not None and ist_quote != soll:
            rep.error(f"iso27001_2022.coverage_quote sagt "
                      f"{meta['coverage_quote']}, gerechnet sind {soll}%")


def check_rcm(db, by_id, rep):
    rcm = db.get("regulatory_change_management") or {}
    ids = set()
    for init in rcm.get("tracked_initiatives", []) or []:
        cid = init.get("change_id")
        if cid in ids:
            rep.error(f"Doppelte change_id: {cid}")
        ids.add(cid)
        for bid in init.get("affected_bam_ids", []) or []:
            if bid not in by_id:
                rep.error(f"{cid}: affected_bam_ids nennt unbekannte ID {bid}")
        for delta in init.get("deltas", []) or []:
            dbid = delta.get("bam_id")
            if dbid not in by_id:
                rep.error(f"{cid}: Delta nennt unbekannte ID {dbid}")
            elif dbid not in (init.get("affected_bam_ids") or []):
                rep.error(f"{cid}: Delta zu {dbid}, das nicht in "
                          f"affected_bam_ids steht")
        # Grundregel: keine spekulativen Objekte fuer offene Verfahren
        if init.get("status") in ("proposal", "negotiation") and not init.get("policy_rule"):
            rep.warn(f"{cid}: Status '{init.get('status')}' ohne policy_rule")


def check_deadlines(db, by_id, rep):
    """Fristen, Ereigniskatalog und Meldeketten (ab 2.1).

    Die Pruefung richtet sich gegen die drei Fehler, die in einem
    Fristenmodell teuer sind: eine Frist ohne Startpunkt, eine Kette,
    deren Reihenfolge an zwei Stellen unterschiedlich steht, und eine
    Zahl ohne Fundstelle.
    """
    block = db.get("deadlines")
    if not block:
        if str(db.get("version", "")) >= "2.1":
            rep.error("Modellversion 2.1 ohne Block 'deadlines'")
        return

    events = block.get("events") or {}
    chains = block.get("chains") or []
    items = block.get("items") or []
    ids = {}
    chain_by_id = {c.get("chain_id"): c for c in chains}

    for d in items:
        did = d.get("deadline_id")
        if not did:
            rep.error("Frist ohne deadline_id")
            continue
        if did in ids:
            rep.error(f"Doppelte deadline_id: {did}")
        ids[did] = d

        prefix = did.split("-")[1] if did.count("-") >= 2 else ""
        expected = PREFIX.get(prefix)
        if expected is None:
            rep.error(f"{did}: unbekanntes Regulierungskuerzel '{prefix}'")
        elif expected != d.get("regulation"):
            rep.error(f"{did}: Praefix '{prefix}' passt nicht zu "
                      f"regulation '{d.get('regulation')}'")

        for bid in d.get("applies_to") or []:
            if bid not in by_id:
                rep.error(f"{did}: applies_to nennt unbekannte bam_id {bid}")

        if not d.get("source"):
            rep.error(f"{did}: keine Fundstelle in 'source'")
        if not d.get("article") and not d.get("national_basis"):
            rep.error(f"{did}: weder article noch national_basis")

        typ = d.get("type")
        if typ == "event_triggered":
            t = d.get("trigger") or {}
            ev = t.get("event")
            if ev not in events:
                rep.error(f"{did}: Ereignis '{ev}' steht nicht in "
                          f"deadlines.events")
            cap = t.get("cap") or {}
            if cap and cap.get("event") not in events:
                rep.error(f"{did}: cap-Ereignis '{cap.get('event')}' steht "
                          f"nicht in deadlines.events")
            if t.get("anchor_of") and t["anchor_of"] not in events:
                rep.error(f"{did}: anchor_of '{t['anchor_of']}' steht nicht "
                          f"in deadlines.events")
            if t.get("offset") is None and not (t.get("on_request")
                                                or t.get("qualifier")):
                rep.error(f"{did}: kein offset, kein on_request und kein "
                          f"qualifier. Eine Frist ohne Dauer braucht die "
                          f"Begruendung aus dem Rechtsakt.")
        elif typ == "recurring":
            iv = d.get("interval") or {}
            if iv.get("anchor") not in events:
                rep.error(f"{did}: interval.anchor '{iv.get('anchor')}' "
                          f"steht nicht in deadlines.events")
            nb = (d.get("first_due") or {}).get("not_before") or {}
            if nb.get("anchor") and nb["anchor"] not in events:
                rep.error(f"{did}: first_due.not_before.anchor "
                          f"'{nb['anchor']}' steht nicht in deadlines.events")
        elif typ == "derived":
            rep.warn(f"{did}: Typ 'derived' im Kanon. Ein selbst gesetztes "
                     f"Zieldatum beschreibt eine Organisation und gehoert "
                     f"in das Zustandsformat.")

        cid = d.get("chain_id")
        if cid and cid not in chain_by_id:
            rep.error(f"{did}: unbekannte chain_id {cid}")
        if d.get("position") is not None and not cid:
            rep.error(f"{did}: position ohne chain_id")

        ref = d.get("change_ref")
        if ref:
            known = {i.get("change_id") for i in
                     (db.get("regulatory_change_management") or {})
                     .get("tracked_initiatives", []) or []}
            if ref not in known:
                rep.error(f"{did}: change_ref {ref} steht nicht im "
                          f"Regulatory Change Management")
            if not d.get("previous_date"):
                rep.warn(f"{did}: change_ref ohne previous_date. Eine "
                         f"verschobene Frist sollte sagen, von wann.")

    # Verweise zwischen Fristen
    for did, d in ids.items():
        for feld in ("alternative_to", "superseded_by"):
            ref = d.get(feld)
            if ref and ref not in ids:
                rep.error(f"{did}: {feld} verweist auf unbekannte Frist {ref}")

    # Ketten: die Reihenfolge in 'steps' ist massgeblich
    for c in chains:
        cid = c.get("chain_id")
        for n, sid in enumerate(c.get("steps") or [], 1):
            d = ids.get(sid)
            if d is None:
                rep.error(f"{cid}: Schritt {sid} existiert nicht")
                continue
            if d.get("chain_id") != cid:
                rep.error(f"{sid}: chain_id '{d.get('chain_id')}' "
                          f"widerspricht der Kette {cid}")
            if d.get("position") != n:
                rep.error(f"{sid}: position {d.get('position')}, in "
                          f"{cid} aber an Stelle {n}")
        for did, d in ids.items():
            if d.get("chain_id") == cid and did not in (c.get("steps") or []) \
                    and not d.get("alternative_to"):
                rep.error(f"{did}: gehoert zu {cid}, steht aber nicht in "
                          f"deren steps und ist keine Alternative")

    # Anker, die aus einer eigenen Meldung entstehen, muessen genau
    # einer Frist zuzuordnen sein. Sonst ist die Kette nicht
    # berechenbar: die Folgestufe haengt an einem Zeitpunkt, den
    # niemand bestimmen kann.
    erzeugt = {}
    for did, d in ids.items():
        pe = d.get("produces_event")
        if not pe:
            continue
        if pe not in events:
            rep.error(f"{did}: produces_event '{pe}' steht nicht in "
                      f"deadlines.events")
        if pe in erzeugt:
            rep.error(f"Ereignis '{pe}' wird von {erzeugt[pe]} und von "
                      f"{did} erzeugt")
        erzeugt[pe] = did
    for did, d in ids.items():
        ev = (d.get("trigger") or {}).get("event") or ""
        if ev.startswith("abgabe_") and ev not in erzeugt:
            rep.error(f"{did}: Anker '{ev}' wird von keiner Frist erzeugt, "
                      f"die Kette ist nicht berechenbar")

    # Ereignisse ohne Verwendung veralten unbemerkt
    used = set()
    for d in items:
        t = d.get("trigger") or {}
        for key in ("event", "anchor_of"):
            if t.get(key):
                used.add(t[key])
        if t.get("cap"):
            used.add((t["cap"] or {}).get("event"))
        if d.get("produces_event"):
            used.add(d["produces_event"])
        used.add(((d.get("interval") or {}).get("anchor")))
        used.add((((d.get("first_due") or {}).get("not_before")
                   or {}).get("anchor")))
    for ev in sorted(events):
        if ev not in used:
            rep.warn(f"Ereignis '{ev}' steht im Katalog, wird aber von "
                     f"keiner Frist verwendet")

    # Meldepflichten ohne Frist: der Befund, um den es in 2.1 geht
    covered = {b for d in items for b in d.get("applies_to") or []}
    for o in db.get("objects", []):
        bid = o["bam_id"]
        if ("MELDUNG" in bid or "MELDEPFLICHT" in bid) and bid not in covered:
            rep.error(f"{bid} ist eine Meldepflicht, hat aber keine Frist")


# Woerter, in denen ae, oe oder ue zu Recht stehen. Die Pruefung
# unten ist bewusst gross-/kleinschreibungsunabhaengig: Beim Umlautlauf
# in 2.0.6 wurde case-sensitiv gesucht, und deshalb blieben
# "Aenderung", "Uebersicht" und "Uebergangsfrist" unentdeckt stehen,
# waehrend "aenderung" gefunden wurde.
UMLAUT_OK = {
    "aktuell", "aktuelle", "aktuellen", "aktueller", "aktuelles",
    "angriffsquelle", "aufbauen", "ausbauen", "bauen", "dauer",
    "dauerhaft", "dauerpflicht", "dauert", "datenquelle", "due",
    "fortdauer", "frequenz", "konsequenz", "konsequenzen", "laufzeit",
    "manuell", "manuelle", "manuellen", "neu", "neue", "neuem", "neuen",
    "neuer", "neues", "nutzungsdauer", "punktuell", "quelle", "quellen",
    "quellcode", "speicherdauer", "steuerung", "verweildauer",
    # Abkuerzungen und Eigennamen
    "aes", "ueba", "ipsec", "oauth",
}

# Schluessel, deren Werte Bezeichner sind und absichtlich ASCII bleiben.
ASCII_KEYS = {
    "bam_id", "deadline_id", "chain_id", "event", "anchor",
    "produces_event", "alternative_to", "superseded_by", "supersedes",
    "change_ref", "change_id", "type", "unit", "clock", "kind",
    "lifecycle", "offset_kind", "change_type", "status_at_release",
    "schema_version", "version", "released", "verified", "valid_from",
    "date", "previous_date", "effective_date", "last_update",
    # Listen, deren Elemente Bezeichner sind
    "steps", "bam_ids", "applies_to", "affected_bam_ids",
}


def check_umlaute(db, rep):
    """Findet ASCII-Umschriften wie 'Aenderung' statt 'Änderung'.

    Diese Texte gehen ins Dashboard, in den Export und auf Compliance
    Trace. Eine Umschrift faellt dort jedem Leser auf.
    """
    verdacht = re.compile(r"ae|oe|ue", re.IGNORECASE)
    umlaut = re.compile(r"[ÄÖÜäöüß]")
    wort = re.compile(r"[A-Za-zÄÖÜäöüß]+")
    gefunden = {}

    def walk(node, key=None, pfad=""):
        if isinstance(node, dict):
            for k, v in node.items():
                walk(v, k, f"{pfad}/{k}")
        elif isinstance(node, list):
            for i, v in enumerate(node):
                walk(v, key, f"{pfad}[{i}]")
        elif isinstance(node, str) and key not in ASCII_KEYS:
            for w in wort.findall(node):
                if not verdacht.search(w):
                    continue
                if w.lower() in UMLAUT_OK:
                    continue
                # Enthaelt das Wort bereits einen Umlaut, hat es
                # jemand mit Umlauten geschrieben; dann ist das ae, oe
                # oder ue darin fast immer eine Silbengrenze
                # ("Risikoeinschätzung", "übersteuern"). Umgekehrt
                # traegt eine Umschrift nie einen Umlaut.
                if umlaut.search(w):
                    continue
                # Durchgaengige Grossschreibung bedeutet hier
                # Bezeichner oder Abkuerzung, nicht Fliesstext.
                if w.isupper():
                    continue
                gefunden.setdefault(w, []).append(pfad)

    walk(db)
    for w in sorted(gefunden):
        orte = gefunden[w]
        rep.error(f"Moegliche ASCII-Umschrift '{w}' an {len(orte)} Stelle(n), "
                  f"z. B. {orte[0]}. Richtig schreiben oder das Wort in "
                  f"UMLAUT_OK aufnehmen.")


def check_meta(db, rep):
    ver, rel = db.get("version"), db.get("released")
    if not ver:
        rep.error("Feld 'version' fehlt (Modellversion)")
    if not rel:
        rep.error("Feld 'released' fehlt (Modellstand)")
    cat = db.get("iso27001_2022") or {}
    total = cat.get("total_controls")
    actual = len(cat.get("controls") or {})
    if total and actual and total != actual:
        rep.warn(f"iso27001_2022.total_controls sagt {total}, "
                 f"der Katalog enthaelt {actual} Controls")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default="bam_database.json")
    ap.add_argument("--schema", default="schema/bam-database.schema.json")
    args = ap.parse_args()

    db_path = Path(args.db)
    if not db_path.exists():
        print(f"Datenbank nicht gefunden: {db_path}")
        return 1
    try:
        db = json.loads(db_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(f"FEHLER: {db_path} ist kein gueltiges JSON: {exc}")
        return 1

    rep = Report()
    check_schema(db, Path(args.schema), rep)
    by_id = check_identifiers(db, rep)
    check_lifecycle(db, by_id, rep)
    check_risk(db, rep)
    check_iso(db, by_id, rep)
    check_rcm(db, by_id, rep)
    check_deadlines(db, by_id, rep)
    check_umlaute(db, rep)
    check_meta(db, rep)

    fristen = len((db.get("deadlines") or {}).get("items") or [])
    print(f"BAM Core, Pruefung von {db_path}")
    print(f"  Modellversion {db.get('version')}, Stand {db.get('released')}, "
          f"{len(db.get('objects', []))} Objekte"
          + (f", {fristen} Fristen" if fristen else ""))
    ok = rep.dump()
    print("  Ergebnis: in Ordnung" if ok else
          f"  Ergebnis: {len(rep.errors)} Fehler")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
