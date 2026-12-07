#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
validate_state.py — prueft eine BAM-Zustandsdatei gegen Schema und Kanon.

Zwei Pruefungen, die ein Schema allein nicht leisten kann:

1. **Gegen den Kanon.** Jede bam_id, deadline_id und jedes Ereignis in
   der Zustandsdatei muss im Kanon existieren. Ein Tippfehler in einer
   Bewertung ist sonst eine Bewertung, die niemand sieht.

2. **Fachlich.** Eine Bewertung "ja" ohne Nachweisverweis ist eine
   Selbstauskunft. Ein abgelaufener Nachweis ist eine Luecke, auch
   wenn die Bewertung noch steht. Eine Meldung nach Fristablauf ist
   ein Befund. Diese drei Dinge sind der Grund, warum es den
   Instanz-Layer gibt, also sagt der Validator sie.

Aufruf:
    python3 validate_state.py STATE.json [--db bam_database.json]
                              [--schema schema/bam-state.schema.json]
                              [--heute YYYY-MM-DD]

Rueckgabewert 0, wenn keine Fehler gefunden wurden, sonst 1.
Hinweise aendern den Rueckgabewert nicht.
"""

import argparse
import json
import sys
from datetime import date, datetime, timedelta
from pathlib import Path


class Bericht:
    def __init__(self):
        self.fehler = []
        self.hinweise = []
        self.befunde = []

    def error(self, text):
        self.fehler.append(text)

    def warn(self, text):
        self.hinweise.append(text)

    def befund(self, text):
        """Fachlich auffaellig, aber kein Formfehler der Datei."""
        self.befunde.append(text)


def lese_zeitpunkt(wert):
    """RFC-3339-Zeitpunkt in ein datetime, oder None."""
    if not isinstance(wert, str):
        return None
    text = wert.replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(text)
    except ValueError:
        return None


def plus_intervall(d, intervall):
    """Datum plus Intervall. Monate und Jahre als Kalenderschritte."""
    if not intervall:
        return None
    n, einheit = intervall["every"], intervall["unit"]
    if einheit == "days":
        return d + timedelta(days=n)
    if einheit == "weeks":
        return d + timedelta(weeks=n)
    if einheit == "months":
        monat = d.month - 1 + n
        jahr = d.year + monat // 12
        monat = monat % 12 + 1
        tag = min(d.day, [31, 29 if jahr % 4 == 0 and (jahr % 100 != 0 or jahr % 400 == 0)
                          else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][monat - 1])
        return date(jahr, monat, tag)
    if einheit == "years":
        try:
            return d.replace(year=d.year + n)
        except ValueError:          # 29. Februar
            return d.replace(year=d.year + n, day=28)
    return None


def dauer_als_delta(offset):
    """Fristdauer aus dem Kanon als timedelta, soweit exakt moeglich."""
    if not offset:
        return None
    n, einheit = offset.get("value"), offset.get("unit")
    if einheit == "hours":
        return timedelta(hours=n)
    if einheit == "days":
        return timedelta(days=n)
    if einheit == "weeks":
        return timedelta(weeks=n)
    # Monate und Jahre sind keine festen Spannen. Fuer die Pruefung
    # unten genuegt eine Untergrenze: 28 Tage je Monat, 365 je Jahr.
    # Nur eine Meldung, die auch danach zu spaet ist, wird gemeldet.
    if einheit == "months":
        return timedelta(days=28 * n)
    if einheit == "years":
        return timedelta(days=365 * n)
    return None


def pruefe_gegen_kanon(state, db, rep):
    bam_ids = {o["bam_id"] for o in db.get("objects", [])}
    block = db.get("deadlines") or {}
    deadline_ids = {d["deadline_id"] for d in block.get("items") or []}
    events = set((block.get("events") or {}).keys())
    regs = set(db.get("regulations") or {})

    kanon_version = (state.get("canon") or {}).get("model_version")
    if kanon_version and kanon_version != str(db.get("version")):
        rep.warn(f"Die Datei wurde gegen Modellversion {kanon_version} "
                 f"bewertet, geprueft wird gegen {db.get('version')}. "
                 f"Die Bewertungen koennen sich auf einen anderen Wortlaut "
                 f"beziehen.")

    for bid in (state.get("assessments") or {}):
        if bid not in bam_ids:
            rep.error(f"assessments: {bid} steht nicht im Kanon")

    for did in (state.get("deadline_state") or {}):
        if did not in deadline_ids:
            rep.error(f"deadline_state: {did} steht nicht im Kanon")

    for ev in state.get("evidence") or []:
        for bid in ev.get("covers") or []:
            if bid not in bam_ids:
                rep.error(f"{ev['evidence_id']}: covers nennt {bid}, das "
                          f"nicht im Kanon steht")
        dd = ev.get("derived_from_deadline")
        if dd and dd not in deadline_ids:
            rep.error(f"{ev['evidence_id']}: derived_from_deadline {dd} "
                      f"steht nicht im Kanon")

    for inc in state.get("incidents") or []:
        for name in (inc.get("events") or {}):
            if name not in events:
                rep.error(f"{inc['incident_id']}: Ereignis '{name}' steht "
                          f"nicht in deadlines.events des Kanons")
        for did in (inc.get("submissions") or {}):
            if did not in deadline_ids:
                rep.error(f"{inc['incident_id']}: Meldung zu {did}, das "
                          f"nicht im Kanon steht")

    for reg in ((state.get("organisation") or {}).get("scope") or {}) \
            .get("regulations") or []:
        if reg not in regs:
            rep.warn(f"scope nennt die Regulierung '{reg}', die der Kanon "
                     f"nicht fuehrt")


def pruefe_verweise(state, rep):
    ids = [e.get("evidence_id") for e in state.get("evidence") or []]
    doppelt = {i for i in ids if ids.count(i) > 1}
    for i in sorted(doppelt):
        rep.error(f"evidence_id doppelt vergeben: {i}")
    vorhanden = set(ids)

    def pruefe(refs, wo):
        for r in refs or []:
            if r not in vorhanden:
                rep.error(f"{wo}: evidence_refs nennt {r}, das die Datei "
                          f"nicht fuehrt")

    for bid, a in (state.get("assessments") or {}).items():
        pruefe(a.get("evidence_refs"), f"assessments/{bid}")
    for did, d in (state.get("deadline_state") or {}).items():
        pruefe(d.get("evidence_refs"), f"deadline_state/{did}")
    for inc in state.get("incidents") or []:
        for did, s in (inc.get("submissions") or {}).items():
            pruefe(s.get("evidence_refs"), f"{inc['incident_id']}/{did}")

    inc_ids = [i.get("incident_id") for i in state.get("incidents") or []]
    for i in {x for x in inc_ids if inc_ids.count(x) > 1}:
        rep.error(f"incident_id doppelt vergeben: {i}")

    # Historie: Korrektur muss auf einen vorhandenen Eintrag zeigen
    hist = state.get("history") or []
    for n, h in enumerate(hist):
        if h.get("action") == "correction":
            ziel = h.get("corrects")
            if ziel is None or ziel >= len(hist):
                rep.error(f"history[{n}]: corrects zeigt auf {ziel}, das "
                          f"es nicht gibt")
            elif ziel >= n:
                rep.error(f"history[{n}]: corrects zeigt auf {ziel} und "
                          f"damit nicht nach hinten. Eine Korrektur folgt "
                          f"auf den Eintrag, den sie berichtigt.")

    # Historie muss zeitlich aufsteigen, sonst ist sie nicht append-only
    letzter = None
    for n, h in enumerate(hist):
        t = lese_zeitpunkt(h.get("at"))
        if t is None:
            continue
        if letzter is not None and t < letzter:
            rep.error(f"history[{n}]: {h.get('at')} liegt vor dem "
                      f"vorherigen Eintrag. Die Historie ist append-only "
                      f"und damit aufsteigend.")
        letzter = t


def pruefe_fachlich(state, db, rep, heute):
    nach_id = {e["evidence_id"]: e for e in state.get("evidence") or []}
    dl = {d["deadline_id"]: d for d in (db.get("deadlines") or {}).get("items") or []}

    # 1. Selbstauskunft: erfuellt, aber kein Nachweis
    #
    # Ein zurueckgezogener Nachweis zaehlt hier nicht mehr. Er bleibt
    # in der Datei, damit nachvollziehbar bleibt, worauf die Bewertung
    # einmal beruhte, aber er traegt sie nicht weiter.
    for bid, a in (state.get("assessments") or {}).items():
        tragend = [r for r in (a.get("evidence_refs") or [])
                   if not nach_id.get(r, {}).get("withdrawn_at")]
        if a.get("gap") == "ja" and not tragend:
            zurueck = [r for r in (a.get("evidence_refs") or [])
                       if nach_id.get(r, {}).get("withdrawn_at")]
            zusatz = (f" Der einzige Verweis zeigt auf einen "
                      f"zurueckgezogenen Nachweis ({', '.join(zurueck)})."
                      if zurueck else "")
            rep.befund(f"{bid}: als erfuellt bewertet, aber kein Nachweis "
                       f"hinterlegt. Das ist eine Selbstauskunft, kein "
                       f"prueffaehiges Ergebnis.{zusatz}")
        if a.get("gap") in ("nein", "teil") and not a.get("owner"):
            rep.befund(f"{bid}: Luecke ohne Verantwortlichen.")
        if a.get("gap") in ("nein", "teil") and not a.get("target_date"):
            rep.befund(f"{bid}: Luecke ohne Zieldatum.")

    # 2. Abgelaufene Nachweise
    for eid, ev in nach_id.items():
        if ev.get("withdrawn_at"):
            continue
        bis = ev.get("valid_until")
        if bis and bis < heute.isoformat():
            betroffen = ", ".join(ev.get("covers") or [])
            rep.befund(f"{eid}: Nachweis am {bis} abgelaufen, belegt aber "
                       f"{betroffen}.")
        if ev.get("approval", {}).get("status") in ("entwurf", "abgelehnt"):
            rep.befund(f"{eid}: Nachweis ist nicht freigegeben "
                       f"({ev['approval']['status']}), wird aber als Beleg "
                       f"gefuehrt.")
        # Gueltigkeit und Intervall muessen zueinander passen
        von, iv = ev.get("valid_from"), ev.get("review_interval")
        if von and iv and bis:
            soll = plus_intervall(date.fromisoformat(von), iv)
            if soll and soll.isoformat() != bis:
                rep.warn(f"{eid}: valid_until {bis} passt nicht zu "
                         f"valid_from plus Intervall ({soll.isoformat()}).")

    # 3. Meldungen nach Fristablauf
    for inc in state.get("incidents") or []:
        zeiten = {k: lese_zeitpunkt(v)
                  for k, v in (inc.get("events") or {}).items()}
        for did, s in (inc.get("submissions") or {}).items():
            frist = dl.get(did)
            ab = lese_zeitpunkt(s.get("submitted_at"))
            if not frist or not ab:
                continue
            t = frist.get("trigger") or {}
            start = zeiten.get(t.get("event"))
            delta = dauer_als_delta(t.get("offset"))
            grenzen = []
            if start and delta:
                grenzen.append(("Frist", start + delta))
            cap = t.get("cap") or {}
            if cap:
                cs = zeiten.get(cap.get("event"))
                cd = dauer_als_delta(cap.get("offset"))
                if cs and cd:
                    grenzen.append(("Obergrenze", cs + cd))
            if not grenzen:
                continue
            name, grenze = min(grenzen, key=lambda x: x[1])
            if ab > grenze:
                spaet = ab - grenze
                rep.befund(f"{inc['incident_id']}/{did}: gemeldet am "
                           f"{s['submitted_at']}, {name} lief am "
                           f"{grenze.isoformat()} ab. "
                           f"{int(spaet.total_seconds() // 3600)} Stunden "
                           f"zu spaet.")
            else:
                rest = grenze - ab
                if rest < timedelta(hours=2):
                    rep.warn(f"{inc['incident_id']}/{did}: fristgerecht, "
                             f"aber nur {int(rest.total_seconds() // 60)} "
                             f"Minuten vor Ablauf.")

        # Offene Stufen einer begonnenen Kette
        chains = (db.get("deadlines") or {}).get("chains") or []
        gemeldet = set((inc.get("submissions") or {}).keys())
        for c in chains:
            schritte = c.get("steps") or []
            if not (gemeldet & set(schritte)):
                continue
            offen = [s for s in schritte if s not in gemeldet
                     and (dl.get(s, {}).get("trigger") or {}).get("offset")]
            if offen and inc.get("status") != "abgeschlossen":
                rep.warn(f"{inc['incident_id']}: Kette {c['chain_id']} "
                         f"begonnen, offen sind {', '.join(offen)}.")

    # 4. Wiederkehrende Fristen ohne letzten Termin
    for did, d in (state.get("deadline_state") or {}).items():
        frist = dl.get(did)
        if not frist or frist.get("type") != "recurring":
            continue
        letzte = d.get("last_fulfilled")
        if not letzte:
            continue
        t = lese_zeitpunkt(letzte)
        if not t:
            continue
        faellig = plus_intervall(t.date(), {
            "every": frist["interval"]["every"],
            "unit": frist["interval"]["unit"]})
        if faellig and faellig < heute:
            rep.befund(f"{did}: zuletzt am {t.date().isoformat()} erfuellt, "
                       f"faellig war {faellig.isoformat()}.")

    # 5. Bewertete Anforderungen ausserhalb des Umfangs
    scope = ((state.get("organisation") or {}).get("scope") or {}) \
        .get("regulations")
    if scope:
        reg_je_id = {o["bam_id"]: o.get("regulation")
                     for o in db.get("objects", [])}
        draussen = sorted({bid for bid in state.get("assessments") or {}
                           if reg_je_id.get(bid) not in set(scope)})
        if draussen:
            rep.warn(f"{len(draussen)} Anforderungen sind bewertet, liegen "
                     f"aber ausserhalb des Umfangs: "
                     f"{', '.join(draussen[:5])}"
                     f"{' ...' if len(draussen) > 5 else ''}")


def abdeckung(state, db):
    """Wie viel des Umfangs ist bewertet."""
    scope = ((state.get("organisation") or {}).get("scope") or {}) \
        .get("regulations")
    objekte = db.get("objects", [])
    if scope:
        objekte = [o for o in objekte if o.get("regulation") in set(scope)]
    a = state.get("assessments") or {}
    bewertet = sum(1 for o in objekte
                   if a.get(o["bam_id"], {}).get("gap") not in (None, "offen"))
    return bewertet, len(objekte)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("state")
    ap.add_argument("--db", default="bam_database.json")
    ap.add_argument("--schema", default="schema/bam-state.schema.json")
    ap.add_argument("--heute", default=None,
                    help="Bezugsdatum fuer Ablauf und Faelligkeit, "
                         "Vorgabe ist heute. Macht die Pruefung "
                         "wiederholbar.")
    args = ap.parse_args()

    heute = date.fromisoformat(args.heute) if args.heute else date.today()
    state = json.loads(Path(args.state).read_text(encoding="utf-8"))
    db = json.loads(Path(args.db).read_text(encoding="utf-8"))
    rep = Bericht()

    try:
        import jsonschema
    except ImportError:
        rep.warn("jsonschema ist nicht installiert, die Formpruefung "
                 "entfaellt: pip install jsonschema")
    else:
        schema = json.loads(Path(args.schema).read_text(encoding="utf-8"))
        jsonschema.Draft202012Validator.check_schema(schema)
        for e in sorted(jsonschema.Draft202012Validator(schema)
                        .iter_errors(state), key=lambda x: list(x.path)):
            pfad = "/".join(str(x) for x in e.path) or "(Wurzel)"
            rep.error(f"Schema: {pfad}: {e.message}")

    if state.get("format") == "bam-state-1":
        rep.warn("Format bam-state-1 ist der Entwurf aus der Einzeldatei. "
                 "Er wird gelesen, aber nicht mehr geschrieben.")

    pruefe_gegen_kanon(state, db, rep)
    pruefe_verweise(state, rep)
    pruefe_fachlich(state, db, rep, heute)

    bewertet, gesamt = abdeckung(state, db)
    org = (state.get("organisation") or {}).get("name", "ohne Namen")
    print(f"BAM State, Pruefung von {args.state}")
    print(f"  {org}, Kanon {(state.get('canon') or {}).get('model_version')}, "
          f"Bezugsdatum {heute.isoformat()}")
    print(f"  {bewertet} von {gesamt} Anforderungen im Umfang bewertet, "
          f"{len(state.get('evidence') or [])} Nachweise, "
          f"{len(state.get('incidents') or [])} Vorfaelle, "
          f"{len(state.get('history') or [])} Protokolleintraege")

    for text in rep.fehler:
        print(f"  FEHLER:  {text}")
    for text in rep.befunde:
        print(f"  BEFUND:  {text}")
    for text in rep.hinweise:
        print(f"  HINWEIS: {text}")

    if rep.fehler:
        print(f"  Ergebnis: {len(rep.fehler)} Fehler")
        return 1
    print(f"  Ergebnis: in Ordnung"
          + (f", {len(rep.befunde)} fachliche Befunde" if rep.befunde else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
