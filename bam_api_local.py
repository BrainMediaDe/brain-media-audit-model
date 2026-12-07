"""
Brain-Media Audit Model (BAM) Core - bam_api_local.py

Copyright (c) 2026 Dr. Holger Reibold / Brain-Media.de
https://brain-media.de

Lizenz: GNU Affero General Public License v3.0 (AGPLv3)
Siehe LICENSE-Datei im Repository-Root.

Teil von "Brain-Media Audit Model (BAM) Core"
https://github.com/BrainMediaDe/brain-media-audit-model

BAM Core 3.1

Lokale REST-API fuer bam_dashboard.html (Einzelplatz, ohne
Mandanten, ohne Authentifizierung). Liest den Kanon aus
bam_database.json und stellt ihn unter /api/v2 bereit; seit 3.1
schreibt sie ausserdem den Bewertungsstand, siehe bam_state.py.

Fuer produktiven Betrieb auf einem eigenen Server siehe
docs/DEPLOYMENT.md.

Starten:
    pip3 install flask flask-cors openpyxl --break-system-packages
    python3 bam_api_local.py
"""

import json
import os
from datetime import date, datetime
from pathlib import Path
from flask import Flask, jsonify, request, send_from_directory, Response
from flask_cors import CORS

import bam_export
import bam_state

BASE_DIR = Path(__file__).parent

# Der Kanon kann woanders liegen als neben diesem Skript.
#
# BAM Infrastructure bindet ihn nur lesend unter /app/kanon ein, damit
# ein Modell-Update nichts mitnimmt, was dem Betreiber gehoert, und
# setzt BAM_DB. Ohne diese Zeilen laese der Container das Exemplar,
# das beim Bauen ins Abbild kopiert wurde, und ein Update waere
# wirkungslos.
DB_PATH = Path(os.environ.get("BAM_DB") or (BASE_DIR / "bam_database.json"))

# Ordner fuer die Zustandsdateien. Eine Datei je Organisation, siehe
# bam_state.py. Ist der Ordner nicht beschreibbar, etwa weil ein
# Container ihn nur lesend eingebunden hat, antworten die schreibenden
# Endpunkte mit 503 und das Dashboard arbeitet wie vor 3.1 im Browser
# weiter.
STATE_DIR = Path(os.environ.get("BAM_STATE_DIR") or (BASE_DIR / "state"))

if not DB_PATH.is_file():
    raise SystemExit(
        f"Kanon nicht gefunden: {DB_PATH}\n"
        f"Entweder liegt bam_database.json nicht neben bam_api_local.py, "
        f"oder BAM_DB zeigt auf die falsche Stelle."
    )

app = Flask(__name__)
CORS(app)


def load_db():
    with open(DB_PATH, encoding="utf-8") as f:
        return json.load(f)


@app.route("/api/v2/objects")
def get_objects():
    data = load_db()
    return jsonify(data.get("objects", []))


@app.route("/api/v2/regulations")
def get_regulations():
    data = load_db()
    return jsonify(data.get("regulations", []))


@app.route("/api/v2/iso27001")
def get_iso27001():
    data = load_db()
    return jsonify(data.get("iso27001_2022", {}))


@app.route("/api/v2/deadlines")
def get_deadlines():
    """Fristen, Ereigniskatalog und Meldeketten (ab 2.1).

    Zusaetzlich wird die Rueckrichtung erzeugt: `by_bam_id` nennt je
    Anforderung die Fristen, die sie bemessen. Diese Zuordnung steht
    bewusst nicht in der Datenbank, sondern wird hier berechnet -
    zwei gepflegte Richtungen laufen auseinander.
    """
    data = load_db()
    block = dict(data.get("deadlines", {}))
    if not block:
        return jsonify({})
    rueck = {}
    for d in block.get("items", []):
        for bid in d.get("applies_to", []):
            rueck.setdefault(bid, []).append(d["deadline_id"])
    block["by_bam_id"] = rueck
    return jsonify(block)


@app.route("/api/v2/regulatory-changes")
def get_regulatory_changes():
    """Liste aller getrackten regulatorischen Aenderungsverfahren."""
    data = load_db()
    return jsonify(data.get("regulatory_change_management", {}))


@app.route("/api/v2/regulatory-changes/<change_id>/impact")
def get_regulatory_change_impact(change_id):
    """
    Berechnet den Impact eines Regulatory-Change-Eintrags LIVE, statt
    sich auf eine manuell gepflegte Liste zu verlassen:

    1. Direkt betroffene Objekte (affected_bam_ids aus dem Change-Eintrag)
    2. Indirekt betroffene Objekte (ein Hop ueber cross_refs der direkt
       betroffenen Objekte) - das ist der Teil, der "Change Once, Trace
       Everywhere" tatsaechlich einloest: neue Objekte mit passendem
       cross_ref tauchen automatisch auf, ohne dass jemand die Liste
       von Hand nachpflegen muss.
    3. Falls vorhanden: die manuell kuratierten 'deltas' (change_type,
       Impact je Komponente) - siehe _delta_note im Wurzelobjekt.
    """
    data = load_db()
    rcm = data.get("regulatory_change_management", {})
    initiatives = rcm.get("tracked_initiatives", [])

    change = next((i for i in initiatives if i["change_id"] == change_id), None)
    if change is None:
        return jsonify({"error": f"change_id '{change_id}' nicht gefunden"}), 404

    objects_by_id = {o["bam_id"]: o for o in data.get("objects", [])}
    direct_ids = set(change.get("affected_bam_ids", []))

    # Ein Hop ueber cross_refs: cross_refs verweisen oft auf Artikel-Strings
    # ("CRA Art. 6", "ISO 27001 A.8.2.1"), nicht direkt auf bam_ids - daher
    # matchen wir ueber Regulation UND Artikel gemeinsam im cross_ref-String
    # (nicht nur die Regulation allein - siehe UPDATE_README zum urspruenglichen Bugfix).
    indirect_ids = set()
    for did in direct_ids:
        obj = objects_by_id.get(did)
        if not obj:
            continue
        for ref in obj.get("cross_refs", []):
            for other in data.get("objects", []):
                if other["bam_id"] in direct_ids:
                    continue
                art = other.get("article", "")
                if not art:
                    continue
                if other["regulation"] in ref and art in ref:
                    indirect_ids.add(other["bam_id"])

    return jsonify({
        "change_id": change_id,
        "title": change.get("title"),
        "status": change.get("status"),
        "direct_impact": [objects_by_id[i] for i in direct_ids if i in objects_by_id],
        "indirect_impact": [objects_by_id[i] for i in indirect_ids if i in objects_by_id],
        "direct_count": len(direct_ids),
        "indirect_count": len(indirect_ids),
        "deltas": change.get("deltas", []),
    })


@app.route("/api/v2/objects/<bam_id>/changes")
def get_object_changes(bam_id):
    """
    Alternative Routenform (siehe Paper Abschnitt 14): direkt die
    Aenderungen zu einem bestimmten BAM-Objekt abfragen, inkl. des
    dazugehoerigen Delta-Eintrags, falls vorhanden.
    """
    data = load_db()
    rcm = data.get("regulatory_change_management", {})
    result = []
    for init in rcm.get("tracked_initiatives", []):
        if bam_id in init.get("affected_bam_ids", []):
            delta = next((d for d in init.get("deltas", []) if d["bam_id"] == bam_id), None)
            result.append({
                "change_id": init["change_id"],
                "title": init["title"],
                "status": init["status"],
                "delta": delta,
            })
    return jsonify({"bam_id": bam_id, "changes": result})


@app.route("/api/v2/objects/<bam_id>")
def get_object_detail(bam_id):
    """
    Einzelnes BAM-Objekt PLUS live berechnete aktive Regulatory Changes,
    die dieses Objekt betreffen - die eigentliche Umkehr-Abfrage, die im
    Dashboard als Warnhinweis angezeigt werden kann.
    """
    data = load_db()
    obj = next((o for o in data.get("objects", []) if o["bam_id"] == bam_id), None)
    if obj is None:
        return jsonify({"error": f"bam_id '{bam_id}' nicht gefunden"}), 404

    rcm = data.get("regulatory_change_management", {})
    active_changes = [
        {"change_id": i["change_id"], "title": i["title"], "status": i["status"]}
        for i in rcm.get("tracked_initiatives", [])
        if bam_id in i.get("affected_bam_ids", [])
    ]

    result = dict(obj)
    result["active_regulatory_changes"] = active_changes
    return jsonify(result)


@app.route("/api/v2/meta")
def get_meta():
    data = load_db()
    return jsonify({
        "version": data.get("version"),
        "released": data.get("released"),
        "schema_version": data.get("schema_version"),
        "description": data.get("description"),
        "publisher": data.get("_publisher"),
        "license": data.get("_license"),
    })


# ─────────────────────────────────────────────────────────────────
# EXPORT (ab 2.0.3)
#
# Die Endpunkte sind zustandslos: der Bewertungsstand wird im Request
# uebergeben, nicht gespeichert. Das bleibt so, auch neben der
# schreibenden Zustands-API weiter unten, denn ein Export soll sich
# auch aus einem Stand erzeugen lassen, der nirgends gespeichert ist.
# POST bedeutet hier also "Daten mitgeben", nicht "Daten anlegen".
# ─────────────────────────────────────────────────────────────────

MIME = {
    "csv": "text/csv; charset=utf-8",
    "json": "application/json; charset=utf-8",
    "xlsx": ("application/vnd.openxmlformats-officedocument"
             ".spreadsheetml.sheet"),
}


@app.route("/api/v2/export/formats")
def get_export_formats():
    """Welche Formate diese Installation ausliefern kann."""
    formats = ["csv", "json"]
    try:
        import openpyxl  # noqa: F401
        formats.append("xlsx")
    except ImportError:
        pass
    return jsonify({
        "formats": formats,
        "note": ("xlsx benoetigt openpyxl: "
                 "pip3 install openpyxl --break-system-packages"),
    })


def _export(payload):
    fmt = (payload.get("format") or "csv").lower()
    if fmt not in MIME:
        return jsonify({"error": f"Unbekanntes Format '{fmt}'. "
                                 f"Erlaubt: {', '.join(MIME)}"}), 400

    gaps = payload.get("gaps") or {}
    if not isinstance(gaps, dict):
        return jsonify({"error": "'gaps' muss ein Objekt "
                                 "{bam_id: 'ja'|'teil'|'nein'} sein"}), 400

    only_gaps = bool(payload.get("only_gaps"))
    data = load_db()

    rows = bam_export.build_rows(data, gaps, only_gaps=only_gaps)
    summary_rows, summary_total = bam_export.build_summary(data, gaps)
    # Nur die Fristen, die eine der exportierten Anforderungen bemessen.
    fristen = bam_export.build_deadline_rows(data, rows)
    meta = bam_export.build_meta(
        data,
        organisation=payload.get("organisation", ""),
        assessor=payload.get("assessor", ""),
        note=payload.get("note", ""),
    )

    if fmt == "csv":
        body = bam_export.to_csv(rows)
    elif fmt == "json":
        body = bam_export.to_json(rows, meta, summary_rows, summary_total,
                                  fristen)
    else:
        try:
            body = bam_export.to_xlsx(rows, meta, summary_rows, summary_total,
                                      fristen)
        except ImportError:
            return jsonify({
                "error": "xlsx benoetigt openpyxl. Installieren mit: "
                         "pip3 install openpyxl --break-system-packages, "
                         "oder format=csv verwenden."
            }), 501

    name = bam_export.filename(fmt, payload.get("organisation", ""), only_gaps)
    return Response(body, mimetype=MIME[fmt], headers={
        "Content-Disposition": f'attachment; filename="{name}"',
        "X-BAM-Rows": str(len(rows)),
        "X-BAM-Deadlines": str(len(fristen)),
    })


@app.route("/api/v2/export/gap", methods=["POST"])
def post_export_gap():
    """
    Export der Gap-Analyse. Body (alle Felder optional):

        {
          "gaps": {"NIS2-020-GOVERNANCE": "ja", "...": "teil"},
          "format": "csv" | "xlsx" | "json",
          "organisation": "Musterfirma GmbH",
          "assessor": "Interne Revision",
          "note": "Zwischenstand Q4",
          "only_gaps": false
        }

    only_gaps = true liefert nur Positionen mit Feststellung
    (teilweise/nicht erfuellt), also die eigentliche Maengelliste.
    """
    return _export(request.get_json(silent=True) or {})


@app.route("/api/v2/export/gap", methods=["GET"])
def get_export_gap():
    """
    Leeres Arbeitspapier: alle Objekte, Spalte 'Bewertung' auf
    'nicht bewertet'. Praktisch als Vorlage oder zum Ausdrucken.

        /api/v2/export/gap?format=xlsx&organisation=Musterfirma
    """
    return _export({
        "format": request.args.get("format", "csv"),
        "organisation": request.args.get("organisation", ""),
        "assessor": request.args.get("assessor", ""),
        "note": request.args.get("note", ""),
    })


# ─────────────────────────────────────────────────────────────────
# ZUSTAND (ab 3.1)
#
# Bis 3.0 lag der Bewertungsstand im Browser und wurde von Hand
# exportiert. Diese Endpunkte schreiben ihn dorthin, wo er hingehoert.
# Die Mechanik steht in bam_state.py, hier liegt nur die Zuordnung von
# Vorgang zu Historieneintrag.
#
# Ohne beschreibbares Zustandsverzeichnis antworten die schreibenden
# Endpunkte mit 503, und das Dashboard arbeitet weiter wie bisher.
# Die Einzeldatei soll funktionieren, auch wenn kein Server laeuft.
# ─────────────────────────────────────────────────────────────────

STORE = bam_state.Zustandsspeicher(STATE_DIR)


def _state_fehler(e):
    antwort = {"error": e.text}
    if e.details:
        antwort["details"] = e.details
    return jsonify(antwort), e.status


@app.errorhandler(bam_state.StateFehler)
def _handle_state_fehler(e):
    return _state_fehler(e)


def _rumpf():
    daten = request.get_json(silent=True)
    if not isinstance(daten, dict):
        raise bam_state.StateFehler(
            "Es wurde kein JSON-Objekt mitgeschickt.", status=400)
    return daten


def _if_match():
    wert = request.headers.get("If-Match", "").strip('"')
    return wert or None


def _pruefe_bam_ids(ids, wo):
    """Verweist der Vorgang auf Anforderungen, die es wirklich gibt?

    Das Schema prueft nur die Form eines Bezeichners. NIS2-999-ERFUNDEN
    besteht diese Pruefung und steht trotzdem in keinem Kanon. Geprueft
    wird nur, was dieser Vorgang anfasst, nicht die ganze Datei: Sonst
    liesse sich ein Zustand nach einem Modell-Update nicht mehr
    bearbeiten, nur weil er noch auf ein entferntes Objekt zeigt.
    """
    bekannt = {o.get("bam_id") for o in load_db().get("objects") or []}
    unbekannt = [i for i in ids if i not in bekannt]
    if unbekannt:
        raise bam_state.StateFehler(
            f"{wo}: im Kanon nicht vorhanden: {', '.join(sorted(unbekannt))}",
            status=422)


def _mit_etag(daten, etag, status=200):
    antwort = jsonify(daten)
    antwort.status_code = status
    antwort.headers["ETag"] = f'"{etag}"'
    return antwort


@app.route("/api/v2/state", methods=["GET"])
def get_state_liste():
    return jsonify({
        "writable": STORE.schreibbar(),
        "dir": str(STATE_DIR),
        "states": STORE.liste(),
    })


@app.route("/api/v2/state", methods=["POST"])
def post_state():
    rumpf = _rumpf()
    sid = (rumpf.get("id") or "").strip()
    organisation = (rumpf.get("organisation") or "").strip()
    if not organisation:
        raise bam_state.StateFehler(
            "Ohne Namen der Organisation nicht anlegbar.", status=400)
    db = load_db()
    canon = rumpf.get("canon") or {
        "model_version": db.get("version"),
        "released": db.get("released"),
    }
    daten, etag = STORE.neu(sid, organisation, canon, rumpf.get("note"))
    return _mit_etag(daten, etag, status=201)


@app.route("/api/v2/state/<sid>", methods=["GET"])
def get_state(sid):
    daten, etag = STORE.lies(sid)
    return _mit_etag(daten, etag)


@app.route("/api/v2/state/<sid>", methods=["PUT"])
def put_state(sid):
    """Vollstaendiger Austausch, etwa nach einem Import.

    Die vorhandene Historie wird nicht verworfen, sondern dem neuen
    Stand vorangestellt. Eine Historie, die ein Import loeschen kann,
    traegt nichts.
    """
    neu = _rumpf()

    def ersetzen(alt):
        if alt is not None:
            vorher = alt.get("history") or []
            nachher = neu.get("history") or []
            if len(nachher) < len(vorher):
                neu["history"] = vorher + nachher
        return neu, bam_state.eintrag(
            "scope_set", note="Zustand vollstaendig ersetzt.")

    daten, etag = STORE.aendere(sid, ersetzen, if_match=_if_match(),
                                anlegen=True)
    return _mit_etag(daten, etag)


@app.route("/api/v2/state/<sid>/assessments", methods=["PUT"])
def put_assessments(sid):
    """Alle Bewertungen auf einmal.

    Das Dashboard haelt den Stand waehrend der Sitzung im Browser und
    speichert ihn gesammelt. Ein Aufruf je Anforderung waere bei 59
    Objekten eine Flut von Anfragen fuer einen einzigen Vorgang des
    Anwenders. Die Historie bleibt trotzdem fein: Sie bekommt einen
    Eintrag je tatsaechlich geaenderter Bewertung, nicht einen fuer
    den Schwung.
    """
    rumpf = _rumpf()
    neu = rumpf.get("assessments")
    if not isinstance(neu, dict):
        raise bam_state.StateFehler(
            "Es fehlt das Feld 'assessments' mit den Bewertungen.", status=400)
    _pruefe_bam_ids(list(neu), "Bewertungen")
    by = rumpf.get("assessed_by")

    def setzen(z):
        alt = z.get("assessments") or {}
        eintraege = []
        for bid, a in neu.items():
            vorher = alt.get(bid, {}).get("gap")
            nachher = (a or {}).get("gap")
            if vorher != nachher:
                eintraege.append(bam_state.eintrag(
                    "assessment_set", bid, vorher, nachher, by=by))
        for bid in alt:
            if bid not in neu:
                eintraege.append(bam_state.eintrag(
                    "assessment_cleared", bid, alt[bid].get("gap"), None))
        z["assessments"] = neu
        return z, eintraege

    daten, etag = STORE.aendere(sid, setzen, if_match=_if_match())
    return _mit_etag(daten, etag)


@app.route("/api/v2/state/<sid>/assessments/<bam_id>", methods=["PUT"])
def put_assessment(sid, bam_id):
    rumpf = _rumpf()
    if "gap" not in rumpf:
        raise bam_state.StateFehler(
            "Eine Bewertung ohne Feld 'gap' ist keine Bewertung.", status=400)
    _pruefe_bam_ids([bam_id], "Bewertung")

    def setzen(z):
        vorher = (z.get("assessments") or {}).get(bam_id, {}).get("gap")
        z.setdefault("assessments", {})[bam_id] = rumpf
        return z, bam_state.eintrag(
            "assessment_set", bam_id, vorher, rumpf.get("gap"),
            by=rumpf.get("assessed_by"))

    daten, etag = STORE.aendere(sid, setzen, if_match=_if_match())
    return _mit_etag(daten, etag)


@app.route("/api/v2/state/<sid>/assessments/<bam_id>", methods=["DELETE"])
def delete_assessment(sid, bam_id):
    def loeschen(z):
        vorher = (z.get("assessments") or {}).pop(bam_id, None)
        if vorher is None:
            raise bam_state.StateFehler(
                f"Fuer {bam_id} liegt keine Bewertung vor.", status=404)
        return z, bam_state.eintrag(
            "assessment_cleared", bam_id, vorher.get("gap"), None)

    daten, etag = STORE.aendere(sid, loeschen, if_match=_if_match())
    return _mit_etag(daten, etag)


@app.route("/api/v2/state/<sid>/scope", methods=["PUT"])
def put_scope(sid):
    rumpf = _rumpf()

    def setzen(z):
        z.setdefault("organisation", {})["scope"] = rumpf.get("scope", rumpf)
        return z, bam_state.eintrag(
            "scope_set", note=rumpf.get("note") or "Anwendungsbereich gesetzt.")

    daten, etag = STORE.aendere(sid, setzen, if_match=_if_match())
    return _mit_etag(daten, etag)


@app.route("/api/v2/state/<sid>/evidence", methods=["POST"])
def post_evidence(sid):
    rumpf = _rumpf()
    eid = (rumpf.get("evidence_id") or "").strip()
    if not eid:
        raise bam_state.StateFehler("Ohne evidence_id nicht anlegbar.",
                                    status=400)
    _pruefe_bam_ids(rumpf.get("covers") or [], f"Nachweis {eid}, covers")

    def anlegen(z):
        liste = z.setdefault("evidence", [])
        if any(e.get("evidence_id") == eid for e in liste):
            raise bam_state.StateFehler(
                f"Nachweis {eid} ist bereits vorhanden.", status=409)
        liste.append(rumpf)
        return z, bam_state.eintrag("evidence_added", eid)

    daten, etag = STORE.aendere(sid, anlegen, if_match=_if_match())
    return _mit_etag(daten, etag, status=201)


@app.route("/api/v2/state/<sid>/evidence/<eid>", methods=["PUT"])
def put_evidence(sid, eid):
    rumpf = _rumpf()
    _pruefe_bam_ids(rumpf.get("covers") or [], f"Nachweis {eid}, covers")

    def aendern(z):
        liste = z.setdefault("evidence", [])
        for i, e in enumerate(liste):
            if e.get("evidence_id") == eid:
                liste[i] = {**rumpf, "evidence_id": eid}
                return z, bam_state.eintrag("evidence_updated", eid)
        raise bam_state.StateFehler(f"Kein Nachweis {eid}.", status=404)

    daten, etag = STORE.aendere(sid, aendern, if_match=_if_match())
    return _mit_etag(daten, etag)


@app.route("/api/v2/state/<sid>/evidence/<eid>/withdraw", methods=["POST"])
def post_evidence_withdraw(sid, eid):
    """Nachweise werden zurueckgezogen, nicht geloescht.

    Was einmal eine Bewertung getragen hat, verschwindet nicht
    spurlos, sonst laesst sich spaeter nicht mehr sagen, worauf die
    Bewertung beruhte.
    """
    note = (request.get_json(silent=True) or {}).get("note")

    def zurueckziehen(z):
        for e in z.get("evidence") or []:
            if e.get("evidence_id") == eid:
                e["withdrawn_at"] = bam_state.jetzt()
                return z, bam_state.eintrag("evidence_withdrawn", eid,
                                            note=note)
        raise bam_state.StateFehler(f"Kein Nachweis {eid}.", status=404)

    daten, etag = STORE.aendere(sid, zurueckziehen, if_match=_if_match())
    return _mit_etag(daten, etag)


@app.route("/api/v2/state/<sid>/incidents", methods=["POST"])
def post_incident(sid):
    rumpf = _rumpf()
    iid = (rumpf.get("incident_id") or "").strip()
    if not iid:
        raise bam_state.StateFehler("Ohne incident_id nicht anlegbar.",
                                    status=400)

    def anlegen(z):
        liste = z.setdefault("incidents", [])
        if any(v.get("incident_id") == iid for v in liste):
            raise bam_state.StateFehler(
                f"Vorfall {iid} ist bereits angelegt.", status=409)
        liste.append(rumpf)
        return z, bam_state.eintrag("incident_opened", iid)

    daten, etag = STORE.aendere(sid, anlegen, if_match=_if_match())
    return _mit_etag(daten, etag, status=201)


@app.route("/api/v2/state/<sid>/incidents/<iid>", methods=["PUT"])
def put_incident(sid, iid):
    rumpf = _rumpf()

    def aendern(z):
        for i, v in enumerate(z.get("incidents") or []):
            if v.get("incident_id") == iid:
                vorher = set((v.get("submissions") or {}).keys())
                z["incidents"][i] = {**rumpf, "incident_id": iid}
                nachher = set((rumpf.get("submissions") or {}).keys())
                eintraege = [bam_state.eintrag(
                    "incident_submitted", f"{iid}/{s}")
                    for s in sorted(nachher - vorher)]
                if rumpf.get("status") == "abgeschlossen" \
                        and v.get("status") != "abgeschlossen":
                    eintraege.append(bam_state.eintrag("incident_closed", iid))
                if not eintraege:
                    eintraege = [bam_state.eintrag("incident_opened", iid,
                                                   note="Vorfall geaendert.")]
                return z, eintraege
        raise bam_state.StateFehler(f"Kein Vorfall {iid}.", status=404)

    daten, etag = STORE.aendere(sid, aendern, if_match=_if_match())
    return _mit_etag(daten, etag)


@app.route("/api/v2/state/<sid>/corrections", methods=["POST"])
def post_correction(sid):
    """Eine Berichtigung nimmt nichts zurueck, sie stellt richtig.

    Deshalb verlangt das Schema an dieser Stelle beides: auf welchen
    Eintrag sie sich bezieht, und warum.
    """
    rumpf = _rumpf()
    if "corrects" not in rumpf or not rumpf.get("note"):
        raise bam_state.StateFehler(
            "Eine Berichtigung braucht 'corrects' und 'note'.", status=400)

    def berichtigen(z):
        hist = z.get("history") or []
        idx = rumpf["corrects"]
        if not isinstance(idx, int) or not 0 <= idx < len(hist):
            raise bam_state.StateFehler(
                f"Es gibt keinen Historieneintrag {idx}.", status=404)
        e = bam_state.eintrag("correction", rumpf.get("target"),
                              note=rumpf["note"], by=rumpf.get("by"))
        e["corrects"] = idx
        return z, e

    daten, etag = STORE.aendere(sid, berichtigen, if_match=_if_match())
    return _mit_etag(daten, etag, status=201)


@app.route("/api/v2/state/<sid>/findings", methods=["GET"])
def get_findings(sid):
    """Die fachliche Pruefung aus validate_state.py ueber HTTP.

    Dieselbe Pruefung, die das Skript auf der Kommandozeile macht,
    damit die zeitgesteuerte Pruefung in BAM Infrastructure nicht eine
    zweite Umsetzung derselben Regeln braucht.
    """
    import validate_state

    daten, etag = STORE.lies(sid)
    db = load_db()
    heute = request.args.get("heute")
    heute = (datetime.strptime(heute, "%Y-%m-%d").date() if heute
             else date.today())

    rep = validate_state.Bericht()
    validate_state.pruefe_gegen_kanon(daten, db, rep)
    validate_state.pruefe_verweise(daten, rep)
    validate_state.pruefe_fachlich(daten, db, rep, heute)

    return jsonify({
        "state": sid,
        "heute": heute.isoformat(),
        "canon": (daten.get("canon") or {}).get("model_version"),
        "errors": rep.fehler,
        "warnings": rep.hinweise,
        "findings": rep.befunde,
        "coverage": validate_state.abdeckung(daten, db),
        "ok": not rep.fehler and not rep.befunde,
    })


@app.route("/")
def dashboard():
    return send_from_directory(BASE_DIR, "bam_dashboard.html")


if __name__ == "__main__":
    print("BAM Core lokale API laeuft auf http://localhost:5000")
    print("Dashboard: http://localhost:5000/")
    app.run(host="127.0.0.1", port=5000, debug=True)
