#!/usr/bin/env python3
"""
Brain-Media Audit Model (BAM) Core - build_single.py

Copyright (c) 2026 Dr. Holger Reibold / Brain-Media.de
Lizenz: GNU Affero General Public License v3.0 (AGPLv3)

Erzeugt aus bam_dashboard.html und bam_database.json eine autarke
HTML-Datei. Diese Datei braucht keinen Server, keine Installation und
keine Administratorrechte: herunterladen, doppelklicken, arbeiten.

Was gegenueber der Server-Fassung entfaellt:
  - der XLSX-Export, der openpyxl auf der Serverseite benoetigt.
    CSV und JSON entstehen im Browser, der PDF-Bericht ueber den
    Druckdialog.

Was hinzukommt:
  - Umfangsauswahl beim ersten Oeffnen. Wer nicht unter DORA faellt,
    sieht die neun DORA-Objekte nicht.
  - Zustandsdatei. Der Bewertungsstand laesst sich als .bam.json
    sichern und wieder laden, womit er zwischen Rechnern und zwischen
    Einzeldatei und Container austauschbar wird.

Aufruf:
    python3 build_single.py [--db bam_database.json]
                            [--html bam_dashboard.html]
                            [--out bam-core.html]

Das Skript ersetzt verankerte Textstellen und bricht ab, wenn eine
Verankerung nicht genau einmal passt. Aendert sich das Dashboard, faellt
das hier auf und nicht erst beim Anwender.
"""

import argparse
import json
import sys
from pathlib import Path

# ─────────────────────────────────────────────────────────────────────
# Wer ist von welcher Regulierung betroffen. Diese Angaben sind eine
# Orientierung fuer die Umfangsauswahl, keine Rechtsberatung; der
# Hinweis steht auch im Startbildschirm.
# ─────────────────────────────────────────────────────────────────────
SCOPE_INFO = {
    "NIS-2": (
        "Einrichtungen in 18 Sektoren ab 50 Beschäftigten oder 10 Mio. "
        "Euro Jahresumsatz, dazu bestimmte kritische Einrichtungen ohne "
        "Größenschwelle. In Deutschland über das NIS2UmsuCG."),
    "DORA": (
        "Finanzunternehmen, also Banken, Versicherer, Zahlungs- und "
        "Wertpapierdienstleister, sowie deren IKT-Drittdienstleister."),
    "CRA": (
        "Hersteller, Importeure und Händler von Produkten mit digitalen "
        "Elementen. Die Meldepflichten gelten ab 11. Sept. 2026."),
    "EU AI Act": (
        "Anbieter und Betreiber von KI-Systemen, abgestuft nach "
        "Risikoklasse."),
    "DSGVO": (
        "Jede Organisation, die personenbezogene Daten verarbeitet. "
        "Trifft praktisch alle."),
}

CROSS_NOTE = (
    "Übergreifende Objekte kommen automatisch hinzu, sobald mindestens "
    "zwei Regulierungen gewählt sind. Sie beschreiben Pflichten, die "
    "sich überlagern, etwa Meldewege und Lieferkette.")

# ─────────────────────────────────────────────────────────────────────
# Betroffenheits-Check.
#
# Fragen und Bewertungslogik stammen aus dem Compliance-Stresstest auf
# brain-media.de, damit beide Werkzeuge dasselbe sagen. Gekuerzt auf
# die Frameworks, die BAM Core kennt: die Fragen zum Cyber Solidarity
# Act und zu ISO 42001 entfallen, weil es dazu keine BAM-Objekte gibt
# und eine Antwort ohne Folge nur Zeit kostet. Dafuer kommt eine Frage
# zu personenbezogenen Daten hinzu, denn die DSGVO fehlt dort.
#
# Ein Unterschied ist bewusst: Der Stresstest wertet "Unsicher" wie
# "Nein". Hier entscheidet die Antwort nur darueber, ob Objekte
# eingeblendet werden, und da ist Einblenden die sichere Richtung.
# ─────────────────────────────────────────────────────────────────────
CHECK_QUESTIONS = [
    {"key": "size", "area": "Unternehmensgröße",
     "text": "Hat Ihr Unternehmen mindestens 50 Mitarbeitende oder mehr "
             "als 10 Mio. Euro Jahresumsatz?",
     "hint": "Viele Pflichten greifen besonders für mittlere und große "
             "Unternehmen."},
    {"key": "sector", "area": "Kritischer Sektor",
     "text": "Ist Ihr Unternehmen in einem regulierten oder kritischen "
             "Bereich tätig, etwa Energie, Gesundheit, Transport, "
             "digitale Dienste oder öffentliche Verwaltung?",
     "hint": "Diese Sektoren sind besonders relevant für NIS-2."},
    {"key": "digital", "area": "Digitale Dienstleistungen",
     "text": "Erbringen Sie IT-, Cloud-, Managed-Service-, Hosting- oder "
             "Plattformdienste für Kunden?",
     "hint": "Digitale Dienstleister können direkt oder über Kunden "
             "unter NIS-2 und DORA fallen."},
    {"key": "finance", "area": "Finanzsektor-Bezug",
     "text": "Arbeiten Sie für Banken, Versicherungen, Finanzdienstleister "
             "oder andere regulierte Finanzunternehmen?",
     "hint": "DORA betrifft Finanzunternehmen direkt, Dienstleister über "
             "die Vertragsanforderungen ihrer Kunden."},
    {"key": "product", "area": "Produkte mit digitalen Elementen",
     "text": "Entwickeln, vertreiben oder importieren Sie Produkte mit "
             "Software oder digitalen Komponenten?",
     "hint": "Der Cyber Resilience Act betrifft solche Produkte. Die "
             "Meldepflichten gelten ab 11. Sept. 2026."},
    {"key": "ai", "area": "KI-Nutzung",
     "text": "Nutzen, entwickeln oder integrieren Sie KI-Systeme, intern, "
             "in Produkten oder für Kunden?",
     "hint": "Der EU AI Act kann je nach Rolle und Risikoklasse Pflichten "
             "auslösen."},
    {"key": "personal", "area": "Personenbezogene Daten",
     "text": "Verarbeiten Sie personenbezogene Daten, auch solche von "
             "Beschäftigten?",
     "hint": "Die DSGVO trifft damit praktisch jede Organisation. Die "
             "Frage steht hier, weil die Antwort fast immer ja lautet "
             "und der Umfang dann vollständig ist."},
    {"key": "isms", "area": "Informationssicherheit (ISO 27001)",
     "text": "Betreiben Sie ein ISMS nach ISO 27001 oder planen Sie "
             "dessen Einführung?",
     "hint": "ISO 27001 ist kein EU-Pflichtrecht, deckt aber einen großen "
             "Teil der technischen Anforderungen ab. Wenn ja, können Sie "
             "Ihre umgesetzten Annex-A-Controls im Reiter ISO 27001 "
             "ankreuzen und daraus Prüffragen vorbelegen."},
]


# Schriftschnitte, die eingebettet werden. Ohne sie holt die Datei die
# Schriften von Google, was in abgeschotteten Netzen scheitert und die
# Datei eben nicht autark macht. Quelle: @fontsource/dm-sans und
# @fontsource/dm-mono, SIL Open Font License 1.1, siehe fonts/.
FONTS = [
    ("DM Sans", 300, "dm-sans-latin-300-normal.woff2"),
    ("DM Sans", 400, "dm-sans-latin-400-normal.woff2"),
    ("DM Sans", 500, "dm-sans-latin-500-normal.woff2"),
    ("DM Sans", 600, "dm-sans-latin-600-normal.woff2"),
    ("DM Mono", 400, "dm-mono-latin-400-normal.woff2"),
    ("DM Mono", 500, "dm-mono-latin-500-normal.woff2"),
]

OLD_FONTLINKS = """<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@300;400;500;600&family=DM+Mono:wght@400;500&display=swap" rel="stylesheet">"""


def font_css(font_dir):
    """Baut @font-face-Regeln mit eingebetteten woff2-Dateien."""
    import base64
    rules = []
    for family, weight, name in FONTS:
        p = font_dir / name
        if not p.exists():
            return None, name
        b64 = base64.b64encode(p.read_bytes()).decode("ascii")
        rules.append(
            "@font-face{font-family:'%s';font-style:normal;font-weight:%d;"
            "font-display:swap;src:url(data:font/woff2;base64,%s) "
            "format('woff2')}" % (family, weight, b64))
    return ("<!-- DM Sans und DM Mono, SIL Open Font License 1.1.\n"
            "     Eingebettet, damit die Datei ohne Netz richtig aussieht. -->\n"
            "<style>\n" + "\n".join(rules) + "\n</style>"), None


def anchor(text, old, new, label):
    """Ersetzt genau ein Vorkommen und bricht sonst ab."""
    n = text.count(old)
    if n != 1:
        print(f"FEHLER: Verankerung '{label}' passt {n}-mal, erwartet 1.")
        sys.exit(1)
    return text.replace(old, new, 1)


def leere_funktion(text, name):
    """Ersetzt eine async function auf oberster Ebene durch eine leere."""
    kopf = f"async function {name}() {{\n"
    if text.count(kopf) != 1:
        print(f"FEHLER: Funktion '{name}' nicht genau einmal gefunden.")
        sys.exit(1)
    a = text.index(kopf)
    e = text.index("\n}\n", a) + 3
    return text[:a] + f"async function {name}() {{}}\n" + text[e:]


# ─────────────────────────────────────────────────────────────────────
# Verankerte Ersetzungen
# ─────────────────────────────────────────────────────────────────────

OLD_HINT = """  HINWEIS: Dieses Dashboard erwartet ein lokales REST-API-Backend
  unter /api/v2 (z. B. ein einfaches Flask-Skript, das
  bam_database.json einliest). Eine einfache Beispiel-API fuer den
  lokalen Gebrauch finden Sie unter deploy/ bzw. in bam_api_local.py.

  Kein Login, kein Tarif-Modell: BAM Core ist Single-User und lokal.
  Gap-Check-Antworten und Score-Verlauf werden im Browser
  (localStorage) gespeichert, nicht auf einem Server."""

NEW_HINT = """  EINZELDATEI-FASSUNG. Erzeugt von build_single.py. Diese Datei ist
  autark: das Datenmodell steckt in ihr, es gibt keinen Server und
  keine Netzanfrage ausser den Schriftarten. Herunterladen,
  doppelklicken, arbeiten.

  Kein Login, keine Tarife, keine Mandanten. Der Bewertungsstand liegt
  im localStorage dieses Browsers und laesst sich zusaetzlich als
  Zustandsdatei (.bam.json) sichern. Wer die Datei auf einen anderen
  Rechner mitnimmt, nimmt die Zustandsdatei mit, nicht den Browser.

  Nichts verlaesst diesen Rechner. Es gibt keine Stelle im Code, die
  Bewertungen irgendwohin sendet."""

OLD_TITLE = "<title>BAM Compliance Dashboard | Brain-Media.de</title>"
NEW_TITLE = "<title>BAM Core · Einzeldatei | Brain-Media.de</title>"

OLD_NAV = """      <span class="plan-tag">BAM CORE · LOKAL</span>
      <button class="logout-btn" onclick="init()">Neu laden</button>"""

NEW_NAV = """      <span class="plan-tag" id="nav-tag">BAM CORE · EINZELDATEI</span>
      <button class="logout-btn" onclick="openScope()">Umfang</button>
      <button class="logout-btn" onclick="stateSave()">Zustand sichern</button>
      <button class="logout-btn" onclick="document.getElementById('state-file').click()">Zustand laden</button>
      <input type="file" id="state-file" accept=".json,.bam.json" style="display:none" onchange="stateLoad(this)">"""

OLD_CONFIG = """// Ab 2.0.6 relativ, sobald die Seite von einem Server kommt. Vorher
// stand hier fest localhost:5000, was ein leeres Dashboard ergab,
// sobald der Container auf einem anderen Port lief.
// Nur beim Oeffnen per file:// bleibt der Rueckfall auf Port 5000;
// fuer diesen Fall gibt es seit 2.0.6 die Einzeldatei, die gar keinen
// Server braucht.
const IS_FILE = location.protocol === 'file:';
const API_BASE = IS_FILE ? 'http://localhost:5000/api/v2' : '/api/v2';

let OBJECTS = [], REGCHANGES = [], GAPS = {}, META = {};
// Annex-A-Katalog und die vom Anwender als umgesetzt markierten
// Controls (ab 2.0.6, siehe buildISO).
let DB_ISO = {}, ISOIMPL = new Set();
// Fristenblock aus der Datenbank (ab 2.1, siehe buildDeadlines).
let DB_DL = {};"""

NEW_CONFIG = """// Einzeldatei-Fassung: das Datenmodell steckt in dieser Datei.
// Es gibt kein API_BASE und keinen req(), weil es keinen Server gibt.
//
// IS_FILE bleibt stehen und ist hier immer wahr. Damit kehrt
// initState() sofort zurueck, STATE_ID bleibt null, und der
// Bewertungsstand liegt wie gehabt im Browser. Die Einzeldatei
// braucht keinen Server und bekommt auch keinen.
const IS_FILE = true;
const DB = JSON.parse(document.getElementById('bam-db').textContent);

// ALL_OBJECTS ist das vollstaendige Modell, OBJECTS der gewaehlte
// Umfang. Alle Ansichten und der Export arbeiten auf OBJECTS, sodass
// die Umfangsauswahl ueberall gleichzeitig greift.
const ALL_OBJECTS = DB.objects || [];
let OBJECTS = [], REGCHANGES = [], GAPS = {}, META = {}, SCOPE = null;
// Annex-A-Katalog und die vom Anwender als umgesetzt markierten
// Controls (ab 2.0.6, siehe buildISO).
let DB_ISO = {}, ISOIMPL = new Set();
// Fristenblock aus der Datenbank (ab 2.1, siehe buildDeadlines).
let DB_DL = {};"""

OLD_REQ = """async function req(path, method='GET', body=null) {
  const r = await fetch(API_BASE+path, {
    method,
    headers:{'Content-Type':'application/json'},
    body: body ? JSON.stringify(body) : undefined
  });
  const d = await r.json();
  if (!r.ok) throw new Error(d.error || r.statusText);
  return d;
}"""

NEW_REQ = """// In der Einzeldatei-Fassung gibt es keine API. Die Funktion bleibt
// nur stehen, damit eine vergessene Aufrufstelle sofort auffaellt und
// nicht still ins Netz greift.
function req() {
  throw new Error('Die Einzeldatei-Fassung kennt keine API.');
}"""

OLD_INIT = """async function init() {
  try {
    const [objects, rc, meta, iso, dl] = await Promise.all([
      req('/objects'),
      req('/regulatory-changes').catch(()=>({tracked_initiatives:[]})),
      req('/meta').catch(()=>({})),
      req('/iso27001').catch(()=>({})),
      req('/deadlines').catch(()=>({}))
    ]);
    OBJECTS = Array.isArray(objects) ? objects : (objects.objects||[]);
    REGCHANGES = rc.tracked_initiatives||[];
    META = meta||{};
    DB_ISO = iso||{};
    DB_DL = dl||{};
    GAPS = loadGaps();
    ISOIMPL = loadIsoImpl();
    await initState();
    buildOverview();
    buildControls();
    buildGapCheck();
    buildRemediation(currentGaps());
    buildISO();
    buildDeadlines();
    buildRegChanges();
    buildHistory();
    buildExport();
  } catch(e) { msg('err', e.message); }
}"""

NEW_INIT = """function init() {
  try {
    REGCHANGES = (DB.regulatory_change_management||{}).tracked_initiatives || [];
    META = {version: DB.version, released: DB.released,
            objects: ALL_OBJECTS.length};
    DB_ISO = DB.iso27001_2022 || {};
    DB_DL = DB.deadlines || {};
    GAPS = loadGaps();
    ISOIMPL = loadIsoImpl();
    SCOPE = loadScope();
    if (!SCOPE) { openCheck(); return; }
    render();
  } catch(e) { msg('err', e.message); }
}

// Baut alle Ansichten aus dem aktuellen Umfang neu auf.
function render() {
  OBJECTS = ALL_OBJECTS.filter(inScope);
  document.getElementById('scope-screen').style.display = 'none';
  document.getElementById('app-screen').style.display = '';
  document.getElementById('nav-tag').textContent =
    'BAM CORE ' + (DB.version||'') + ' · ' + OBJECTS.length + ' von '
    + ALL_OBJECTS.length + ' Objekten';
  buildOverview();
  buildControls();
  buildGapCheck();
  buildRemediation(currentGaps());
  buildISO();
  buildDeadlines();
  buildRegChanges();
  buildHistory();
  buildExport();
}"""

OLD_RUNEXPORT = """async function runExport() {
  const btn = document.getElementById('exp-run');
  const org = document.getElementById('exp-org').value.trim();
  const assessor = document.getElementById('exp-assessor').value.trim();
  const note = document.getElementById('exp-note').value.trim();
  const fmt = document.getElementById('exp-format').value;
  const onlyGaps = document.getElementById('exp-only').checked;

  localStorage.setItem('bam_exp_org', org);
  localStorage.setItem('bam_exp_assessor', assessor);

  btn.setAttribute('disabled','');
  btn.textContent = 'Export läuft …';
  try {
    const r = await fetch(API_BASE+'/export/gap', {
      method:'POST',
      headers:{'Content-Type':'application/json'},
      body: JSON.stringify({gaps:GAPS, format:fmt, organisation:org,
                            assessor:assessor, note:note, only_gaps:onlyGaps})
    });
    if (!r.ok) {
      let detail = r.statusText;
      try { detail = (await r.json()).error || detail; } catch(e) {}
      throw new Error(detail);
    }
    const cd = r.headers.get('Content-Disposition')||'';
    const m = cd.match(/filename="([^"]+)"/);
    const stamp = new Date().toISOString().slice(0,10);
    _download(await r.blob(), m ? m[1] : `bam-gap-analyse-${stamp}.${fmt}`);
    msg('ok', `Export erzeugt: ${r.headers.get('X-BAM-Rows')||''} Positionen.`);
  } catch(e) {
    const stamp = new Date().toISOString().slice(0,10);
    _download(_csvLocal(onlyGaps), `bam-gap-analyse-${stamp}.csv`);
    msg('err', 'Export über die API nicht möglich ('+e.message+'). Es wurde stattdessen eine CSV im Browser erzeugt.');
  } finally {
    btn.removeAttribute('disabled');
    btn.textContent = 'Export erzeugen →';
  }
}"""

NEW_RUNEXPORT = """function runExport() {
  const org = document.getElementById('exp-org').value.trim();
  const assessor = document.getElementById('exp-assessor').value.trim();
  const note = document.getElementById('exp-note').value.trim();
  const fmt = document.getElementById('exp-format').value;
  const onlyGaps = document.getElementById('exp-only').checked;

  localStorage.setItem('bam_exp_org', org);
  localStorage.setItem('bam_exp_assessor', assessor);

  const rows = exportRows(onlyGaps);
  if (!rows.length) {
    msg('err', 'Keine Positionen im Export. Ohne Haken bei „Nur '
      + 'Feststellungen" sind es alle Objekte des gewählten Umfangs.');
    return;
  }
  const stamp = new Date().toISOString().slice(0,10);
  const dl = exportDeadlineRows(rows);
  if (fmt === 'json') {
    // Im JSON stehen die Fristen als eigener Block, genau wie in der
    // Server-Fassung.
    _download(exportJson(rows, org, assessor, note),
              `bam-gap-analyse-${stamp}.json`);
  } else {
    _download(exportCsv(rows), `bam-gap-analyse-${stamp}.csv`);
    // Zweite Datei statt zweiter Tabelle, damit die CSV eine CSV
    // bleibt. Serverseitig ist es ein zweites Arbeitsblatt.
    if (dl.length) {
      setTimeout(() => _download(exportDeadlineCsv(dl),
                 `bam-fristen-${stamp}.csv`), 350);
    }
  }
  msg('ok', `Export erzeugt: ${rows.length} Positionen`
    + (dl.length ? `, ${dl.length} Fristen` : '') + '.');
}"""

# Die 12-spaltige Rueckfallebene wird von exportCsv() mit 22 Spalten
# ersetzt. Toter Code in einer ausgelieferten Datei ist genau der
# Firlefanz, den die Einzeldatei nicht haben soll.
OLD_CSVLOCAL = """function _csvLocal(onlyGaps) {
  // Rückfallebene ohne API: dieselben Kernspalten, als CSV mit BOM.
  const head = ['BAM-ID','Regulierung','Fundstelle','Anforderung','Prüffrage','Bewertung','Feststellung','Priorität','Risikoscore','Maßnahme','Control','Referenz'];
  const label = {ja:'erfüllt', teil:'teilweise erfüllt', nein:'nicht erfüllt'};
  const q = v => '"' + String(v==null?'':v).replace(/"/g,'""') + '"';
  const lines = [head.map(q).join(';')];
  OBJECTS.forEach(o => {
    const a = GAPS[o.bam_id];
    if (onlyGaps && a!=='teil' && a!=='nein') return;
    const g = o.gap_check||{};
    const finding = a==='nein'?g.if_no : a==='teil'?g.if_partial : a==='ja'?g.if_yes : '';
    lines.push([o.bam_id, o.regulation, o.article, (o.requirement||{}).text, g.question,
      label[a]||'nicht bewertet', finding, (o.control||{}).priority, (o.risk||{}).score,
      (o.remediation||{}).summary, (o.control||{}).measure,
      'https://bam.brain-media.de/id/'+o.bam_id].map(q).join(';'));
  });
  return new Blob(['﻿'+lines.join('\\r\\n')], {type:'text/csv;charset=utf-8'});
}"""

NEW_CSVLOCAL = """// Der Export der Einzeldatei steht weiter unten in exportCsv() und
// exportJson() mit denselben 23 Spalten wie bam_export.py."""

OLD_FORMAT = """          <select id="exp-format">
            <option value="xlsx">Excel (.xlsx)</option>
            <option value="csv">CSV (.csv)</option>
            <option value="json">JSON (.json)</option>
          </select></div>"""

NEW_FORMAT = """          <select id="exp-format">
            <option value="csv">CSV (.csv), öffnet in Excel</option>
            <option value="json">JSON (.json)</option>
          </select></div>"""

OLD_EXPALERT = ('<div class="alert a-info">Export der Gap-Analyse als '
                'Arbeitspapier. Der Bewertungsstand dieses Browsers wird '
                'mitgegeben, nicht auf dem Server gespeichert.</div>')

NEW_EXPALERT = ('<div class="alert a-info">Export der Gap-Analyse als '
                'Arbeitspapier, erzeugt im Browser. Es wird nichts '
                'übertragen und nichts gespeichert außer der Datei, die '
                'Sie herunterladen.</div>')

OLD_EXPCOUNT = ("Ohne Haken enthält der Export alle ${OBJECTS.length} "
                "Objekte, auch die nicht bewerteten.")
NEW_EXPCOUNT = ("Ohne Haken enthält der Export alle ${OBJECTS.length} "
                "Objekte des gewählten Umfangs, auch die nicht "
                "bewerteten.")

# Die Einzeldatei exportiert 22 Spalten wie bam_export.py. Die alte
# Notiz nennt den Weg ueber die API, den es hier nicht gibt.
OLD_EXPNOTE = ("Jede Zeile trägt ihre BAM-ID und deren dauerhafte Adresse, "
               "sodass Prüfer eine Position jederzeit nachschlagen können.")
NEW_EXPNOTE = ("Jede Zeile trägt ihre BAM-ID und deren dauerhafte Adresse, "
               "sodass Prüfer eine Position jederzeit nachschlagen können. "
               "Die CSV hat dieselben 23 Spalten wie der Export der "
               "Server-Fassung und ein BOM, sodass Excel die Umlaute "
               "richtig liest. Die Fristen zu den exportierten "
               "Anforderungen kommen als zweite CSV, im JSON als eigener "
               "Block.")


# ─────────────────────────────────────────────────────────────────────
# Zusaetzliches CSS fuer Startbildschirm und Umfangsauswahl
# ─────────────────────────────────────────────────────────────────────
EXTRA_CSS = """
/* ── EINZELDATEI: Startbildschirm und Umfangsauswahl ───────────── */
#scope-screen{display:none;min-height:100vh;background:var(--bg);
  padding:48px 24px}
.sc-wrap{max-width:760px;margin:0 auto}
.sc-brand{font-size:13px;letter-spacing:.12em;text-transform:uppercase;
  color:var(--muted);margin-bottom:28px}
.sc-brand b{color:var(--ink);font-weight:600}
.sc-h1{font-size:30px;line-height:1.25;font-weight:600;color:var(--ink);
  margin:0 0 12px}
.sc-lead{font-size:16px;line-height:1.6;color:var(--steel);margin:0 0 32px}
.sc-list{display:flex;flex-direction:column;gap:10px;margin-bottom:24px}
.sc-item{display:flex;gap:14px;padding:16px 18px;background:var(--white);
  border:1px solid var(--border);border-radius:10px;cursor:pointer;
  transition:border-color .12s,background .12s}
.sc-item:hover{border-color:var(--blue)}
.sc-item.on{border-color:var(--blue);background:var(--blue-lt)}
.sc-item input{margin-top:3px;width:17px;height:17px;flex:0 0 auto;
  accent-color:var(--blue)}
.sc-body{flex:1}
.sc-name{font-weight:600;color:var(--ink);font-size:15px;
  display:flex;align-items:baseline;gap:9px;margin-bottom:3px}
.sc-count{font-family:var(--mono);font-size:11px;color:var(--muted);
  font-weight:400}
.sc-desc{font-size:13.5px;line-height:1.5;color:var(--steel)}
.sc-cross{font-size:13px;line-height:1.55;color:var(--steel);
  background:var(--white);border:1px solid var(--border);
  border-left:3px solid var(--blue);border-radius:0 8px 8px 0;
  padding:14px 16px;margin-bottom:28px}
.sc-actions{display:flex;align-items:center;gap:16px;flex-wrap:wrap}
.sc-go{background:var(--blue);color:#fff;border:none;border-radius:8px;
  padding:13px 26px;font-family:var(--sans);font-size:15px;font-weight:500;
  cursor:pointer}
.sc-go:hover{background:var(--blue2)}
.sc-go[disabled]{background:var(--muted);cursor:not-allowed}
.sc-all{background:none;border:none;color:var(--blue);font-size:14px;
  font-family:var(--sans);cursor:pointer;text-decoration:underline;padding:0}
.sc-note{font-size:12.5px;line-height:1.55;color:var(--muted);
  margin-top:28px;padding-top:20px;border-top:1px solid var(--border)}
@media print{#scope-screen{display:none!important}}

/* ── Betroffenheits-Check ──────────────────────────────────────── */
.ck-prog{height:3px;background:var(--border);border-radius:3px;
  overflow:hidden;margin-bottom:10px}
.ck-prog-fill{height:100%;background:var(--blue);border-radius:3px;
  transition:width .2s}
.ck-step{font-family:var(--mono);font-size:10.5px;letter-spacing:.1em;
  text-transform:uppercase;color:var(--muted);margin-bottom:20px}
.ck-card{background:var(--white);border:1px solid var(--border);
  border-radius:10px;padding:26px 24px;margin-bottom:26px}
.ck-q{font-size:19px;line-height:1.45;font-weight:500;color:var(--ink);
  margin-bottom:10px}
.ck-hint{font-size:13.5px;line-height:1.55;color:var(--steel);
  margin-bottom:22px}
.ck-opts{display:flex;gap:10px;flex-wrap:wrap}
.ck-opt{flex:1;min-width:110px;padding:13px 18px;background:var(--bg);
  border:1px solid var(--border);border-radius:8px;font-family:var(--sans);
  font-size:15px;color:var(--ink);cursor:pointer;transition:all .12s}
.ck-opt:hover{border-color:var(--blue);background:var(--white)}
.ck-opt.on{background:var(--blue);border-color:var(--blue);color:#fff;
  font-weight:500}
.ck-badge{font-family:var(--mono);font-size:10px;font-weight:400;
  padding:2px 8px;border-radius:20px}
.ck-badge.high{background:var(--red-lt);color:var(--red)}
.ck-badge.medium{background:var(--amber-lt);color:var(--amber)}
.ck-badge.low{background:var(--green-lt);color:var(--green)}
.ck-unsure{font-size:13px;line-height:1.55;color:var(--steel);
  background:var(--amber-lt);border-radius:8px;padding:13px 16px;
  margin-bottom:24px}
"""


# ─────────────────────────────────────────────────────────────────────
# Zusaetzliches JavaScript. Wird vor dem Aufruf von init() eingefuegt.
# ─────────────────────────────────────────────────────────────────────
EXTRA_JS = r"""
// ═════════════════════════════════════════════════════════════════
// EINZELDATEI-FASSUNG: UMFANG, ZUSTANDSDATEI, EXPORT
// ═════════════════════════════════════════════════════════════════

const SCOPE_INFO = __SCOPE_INFO__;
const CROSS_NOTE = __CROSS_NOTE__;
const CHECK_Q = __CHECK_QUESTIONS__;

// ─────────────────────────────────────────────────────────────────
// BETROFFENHEITS-CHECK
//
// Dieselben Fragen und dieselbe Bewertung wie der Compliance-
// Stresstest auf brain-media.de, damit beide Werkzeuge nicht
// auseinanderlaufen. Ergebnis ist ein Vorschlag fuer den Umfang, den
// der Anwender im naechsten Schritt aendern kann.
// ─────────────────────────────────────────────────────────────────
const JA = 0, NEIN = 1, UNSICHER = 2;
let checkAnswers = new Array(CHECK_Q.length).fill(null);
let checkCurrent = 0;

// Welche Fragen eine Regulierung ueberhaupt treiben. Gebraucht, um
// "Unsicher" in die sichere Richtung aufzuloesen.
const CHECK_DRIVERS = {
  'NIS-2':     ['size','sector','digital'],
  'DORA':      ['finance','digital'],
  'CRA':       ['product'],
  'EU AI Act': ['ai'],
  'DSGVO':     ['personal']
};

function checkCalc() {
  const a = {};
  CHECK_Q.forEach((q,i) => { a[q.key] = checkAnswers[i]; });
  const ja = k => a[k] === JA;
  const size=ja('size'), sector=ja('sector'), digital=ja('digital'),
        finance=ja('finance'), product=ja('product'), ai=ja('ai'),
        personal=ja('personal');

  // Bewertung wie im Stresstest
  const r = {'NIS-2':'low','DORA':'low','CRA':'low','EU AI Act':'low',
             'DSGVO':'low'};
  if ((size && sector) || digital) r['NIS-2']='high';
  else if (sector || size) r['NIS-2']='medium';
  if (finance) r['DORA']='medium';
  if (finance && digital) r['DORA']='high';
  if (product) r['CRA']='high';
  if (ai) r['EU AI Act']='medium';
  if (ai && (product || digital)) r['EU AI Act']='high';
  if (personal) r['DSGVO']='high';

  // Unsicher hebt 'low' auf 'medium'. Wer seinen Sektor nicht
  // einschaetzen kann, soll die Objekte sehen und nicht verlieren.
  // Welche Regulierungen das betraf, wird gemerkt: der Hinweis im
  // Ergebnis soll nur erscheinen, wenn er auch etwas erklaert.
  const lifted = [];
  Object.entries(CHECK_DRIVERS).forEach(([reg, keys]) => {
    if (r[reg]==='low' && keys.some(k => a[k]===UNSICHER)) {
      r[reg]='medium'; lifted.push(reg);
    }
  });
  return {status: r, lifted};
}

function openCheck() {
  document.getElementById('app-screen').style.display = 'none';
  document.getElementById('scope-screen').style.display = 'block';
  checkRender();
}

function checkRender() {
  const q = CHECK_Q[checkCurrent], n = CHECK_Q.length;
  const done = checkAnswers[checkCurrent] !== null;
  document.getElementById('scope-screen').innerHTML = `
    <div class="sc-wrap">
      <div class="sc-brand">Brain-Media<b>.</b>de &nbsp;·&nbsp; BAM Core ${DB.version||''}</div>
      <h1 class="sc-h1">Betroffenheits-Check</h1>
      <p class="sc-lead">Acht Fragen, etwa eine Minute. Daraus schlägt
        BAM vor, welche Regulierungen Sie im Blick behalten sollten,
        und blendet den Rest aus. Ändern können Sie das jederzeit.</p>

      <div class="ck-prog"><div class="ck-prog-fill"
        style="width:${checkCurrent/n*100}%"></div></div>
      <div class="ck-step">Frage ${checkCurrent+1} von ${n} &nbsp;·&nbsp; ${q.area}</div>

      <div class="ck-card">
        <div class="ck-q">${q.text}</div>
        <div class="ck-hint">${q.hint}</div>
        <div class="ck-opts">
          ${['Ja','Nein','Unsicher'].map((lab,i) => `
            <button class="ck-opt${checkAnswers[checkCurrent]===i?' on':''}"
              onclick="checkPick(${i})">${lab}</button>`).join('')}
        </div>
      </div>

      <div class="sc-actions">
        <button class="sc-go" onclick="checkNext()" ${done?'':'disabled'}>
          ${checkCurrent === n-1 ? 'Auswertung →' : 'Weiter →'}</button>
        <button class="sc-all" onclick="checkBack()"
          ${checkCurrent?'':'style="visibility:hidden"'}>← Zurück</button>
        <button class="sc-all" onclick="openScope()">Überspringen und
          direkt auswählen</button>
      </div>

      <p class="sc-note">Eine Ersteinschätzung auf Basis allgemeiner
        Kriterien, keine Rechtsberatung und kein Audit. Die Betroffenheit
        hängt an Sektor, Größe und Tätigkeit; im Zweifel prüfen Sie sie
        mit Ihrer Rechtsabteilung. Was Sie hier angeben, bleibt auf
        diesem Rechner.</p>
    </div>`;
}

function checkPick(i) {
  checkAnswers[checkCurrent] = i;
  checkRender();
}
function checkBack() {
  if (checkCurrent > 0) { checkCurrent--; checkRender(); }
}
function checkNext() {
  if (checkAnswers[checkCurrent] === null) return;
  if (checkCurrent < CHECK_Q.length-1) { checkCurrent++; checkRender(); }
  else checkResult();
}

const CK_LABEL = {high:'wahrscheinlich relevant', medium:'prüfen empfohlen',
                  low:'derzeit gering'};

function checkResult() {
  const {status: r, lifted} = checkCalc();
  const counts = regCounts();
  const picked = Object.keys(r).filter(k => r[k] !== 'low');
  const isms = checkAnswers[CHECK_Q.findIndex(q=>q.key==='isms')] === JA;
  const objs = ALL_OBJECTS.filter(o => o.regulation === 'CROSS'
    ? picked.length > 1 : picked.includes(o.regulation)).length;

  const rows = Object.keys(r).map(reg => `
    <label class="sc-item${picked.includes(reg)?' on':''}" data-reg="${reg}">
      <input type="checkbox" value="${reg}" ${picked.includes(reg)?'checked':''}
             onchange="scopeToggle(this)">
      <div class="sc-body">
        <div class="sc-name">${reg}
          <span class="ck-badge ${r[reg]}">${CK_LABEL[r[reg]]}</span>
          <span class="sc-count">${counts[reg]||0} Objekte</span></div>
        <div class="sc-desc">${SCOPE_INFO[reg]}</div>
      </div></label>`).join('');

  document.getElementById('scope-screen').innerHTML = `
    <div class="sc-wrap">
      <div class="sc-brand">Brain-Media<b>.</b>de &nbsp;·&nbsp; BAM Core ${DB.version||''}</div>
      <h1 class="sc-h1">${picked.length
        ? 'Das sollten Sie im Blick behalten'
        : 'Keine klare Betroffenheit erkennbar'}</h1>
      <p class="sc-lead">${picked.length
        ? `Vorgeschlagen sind ${picked.length} Regulierungen mit zusammen
           ${objs} von ${ALL_OBJECTS.length} Anforderungsobjekten. Haken
           setzen oder entfernen, dann weiter.`
        : `Auf Basis Ihrer Angaben ergibt sich keine deutliche
           Betroffenheit. Sie können trotzdem auswählen, was Sie ansehen
           möchten.`}</p>

      <div class="sc-list">${rows}</div>

      ${isms ? `<div class="sc-cross" style="border-left-color:var(--green)">
        <b>Sie betreiben ein ISMS.</b> Im Reiter ISO 27001 können Sie
        ankreuzen, welche Annex-A-Controls bereits umgesetzt sind. BAM
        belegt daraus die zugehörigen Prüffragen vor, sodass Sie nicht
        bei null anfangen.</div>` : ''}

      <div class="sc-cross">${CROSS_NOTE}</div>

      ${lifted.length ? `<p class="ck-unsure">${lifted.join(' und ')}
        ${lifted.length === 1 ? 'steht' : 'stehen'} nur wegen einer
        unsicheren Antwort auf „prüfen empfohlen". Lieber eingeblendet
        als verloren: Sie können ${lifted.length === 1 ? 'die Regulierung'
        : 'sie'} hier abwählen, wenn Sie sicher sind.</p>` : ''}

      <div class="sc-actions">
        <button class="sc-go" id="sc-go" onclick="scopeApply()"
          ${picked.length?'':'disabled'}>Weiter →</button>
        <button class="sc-all" onclick="scopeAll()">Alle auswählen</button>
        <button class="sc-all" onclick="checkRestart()">↺ Check neu starten</button>
      </div>

      <p class="sc-note">Eine Ersteinschätzung auf Basis allgemeiner
        Kriterien, keine Rechtsberatung und kein Audit. Ausgeblendete
        Objekte sind nicht gelöscht, nur unsichtbar, und ihre BAM-IDs
        bleiben unter bam.brain-media.de auflösbar.</p>
    </div>`;
}

function checkRestart() {
  checkAnswers = new Array(CHECK_Q.length).fill(null);
  checkCurrent = 0;
  checkRender();
}

// ─────────────────────────────────────────────────────────────────
// UMFANG
//
// Wer nicht unter DORA faellt, soll die neun DORA-Objekte nicht
// sehen. Der Umfang filtert ALL_OBJECTS zu OBJECTS; uebergreifende
// Objekte kommen hinzu, sobald zwei Regulierungen gewaehlt sind,
// weil sie erst dann etwas beschreiben.
// ─────────────────────────────────────────────────────────────────
function loadScope() {
  try {
    const s = JSON.parse(localStorage.getItem('bam_scope')||'null');
    return Array.isArray(s) && s.length ? s : null;
  } catch(e) { return null; }
}

function inScope(o) {
  if (!SCOPE) return true;
  if (o.regulation === 'CROSS') return SCOPE.length > 1;
  return SCOPE.includes(o.regulation);
}

function regCounts() {
  const c = {};
  ALL_OBJECTS.forEach(o => { c[o.regulation] = (c[o.regulation]||0) + 1; });
  return c;
}

function openScope() {
  const counts = regCounts();
  const sel = SCOPE || [];
  const regs = Object.keys(SCOPE_INFO).filter(r => counts[r]);
  document.getElementById('app-screen').style.display = 'none';
  const el = document.getElementById('scope-screen');
  el.style.display = 'block';
  el.innerHTML = `
    <div class="sc-wrap">
      <div class="sc-brand">Brain-Media<b>.</b>de &nbsp;·&nbsp; BAM Core ${DB.version||''}</div>
      <h1 class="sc-h1">Welche Regulierungen betreffen Sie?</h1>
      <p class="sc-lead">
        BAM Core enthält ${ALL_OBJECTS.length} Anforderungsobjekte über
        fünf Regulierungen. Die meisten Organisationen fallen unter zwei
        oder drei davon. Wählen Sie aus, was auf Sie zutrifft, dann
        bleibt der Rest aus dem Weg. Wenn Sie unsicher sind, führt der
        Betroffenheits-Check in acht Fragen zu einem Vorschlag.
      </p>
      <div class="sc-list">
        ${regs.map(r => `
          <label class="sc-item${sel.includes(r)?' on':''}" data-reg="${r}">
            <input type="checkbox" value="${r}" ${sel.includes(r)?'checked':''}
                   onchange="scopeToggle(this)">
            <div class="sc-body">
              <div class="sc-name">${r}<span class="sc-count">${counts[r]} Objekte</span></div>
              <div class="sc-desc">${SCOPE_INFO[r]}</div>
            </div>
          </label>`).join('')}
      </div>
      <div class="sc-cross">${CROSS_NOTE}</div>
      <div class="sc-actions">
        <button class="sc-go" id="sc-go" onclick="scopeApply()"
          ${sel.length?'':'disabled'}>Weiter →</button>
        <button class="sc-all" onclick="scopeAll()">Alle auswählen</button>
        <button class="sc-all" onclick="checkRestart()">Betroffenheits-Check
          durchlaufen</button>
      </div>
      <p class="sc-note">
        Diese Zuordnung ist eine Orientierung, keine Rechtsberatung. Die
        Betroffenheit hängt an Sektor, Größe und Tätigkeit; im Zweifel
        prüfen Sie sie mit Ihrer Rechtsabteilung. Ausgeblendete Objekte
        sind nicht gelöscht, nur unsichtbar, und ihre BAM-IDs bleiben
        unter bam.brain-media.de auflösbar.
      </p>
    </div>`;
}

function scopeToggle(cb) {
  cb.closest('.sc-item').classList.toggle('on', cb.checked);
  const any = [...document.querySelectorAll('#scope-screen input:checked')].length;
  document.getElementById('sc-go').toggleAttribute('disabled', !any);
}

function scopeAll() {
  document.querySelectorAll('#scope-screen input[type=checkbox]')
    .forEach(cb => { cb.checked = true; cb.closest('.sc-item').classList.add('on'); });
  document.getElementById('sc-go').removeAttribute('disabled');
}

function scopeApply() {
  const picked = [...document.querySelectorAll('#scope-screen input:checked')]
    .map(cb => cb.value);
  if (!picked.length) return;
  SCOPE = picked;
  localStorage.setItem('bam_scope', JSON.stringify(SCOPE));
  render();
}

// ─────────────────────────────────────────────────────────────────
// ZUSTANDSDATEI
//
// Der Bewertungsstand im localStorage ist an diesen Browser gebunden
// und verschwindet mit dem Loeschen der Browserdaten. Die
// Zustandsdatei macht ihn zu einer Datei, die sich sichern,
// versionieren, weitergeben und zwischen Einzeldatei und Container
// austauschen laesst.
//
// Das Format ist absichtlich flach und lesbar. Es ist der Entwurf
// dessen, was mit 2.2 das dokumentierte Zustandsformat wird.
// ─────────────────────────────────────────────────────────────────
const STATE_FORMAT = 'bam-state-1';

function stateSave() {
  const state = {
    format: STATE_FORMAT,
    model_version: DB.version || null,
    model_released: DB.released || null,
    saved: new Date().toISOString(),
    organisation: localStorage.getItem('bam_exp_org') || '',
    assessor: localStorage.getItem('bam_exp_assessor') || '',
    scope: SCOPE || [],
    iso_implemented: [...ISOIMPL].sort(),
    gaps: GAPS,
    history: loadHistory()
  };
  const blob = new Blob([JSON.stringify(state, null, 2)],
                        {type:'application/json'});
  const org = (state.organisation || 'bam').toLowerCase()
    .replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'') || 'bam';
  _download(blob, `${org}-${new Date().toISOString().slice(0,10)}.bam.json`);
  msg('ok', `Zustand gesichert: ${Object.keys(GAPS).length} Bewertungen. `
    + 'Legen Sie die Datei dorthin, wo Ihre übrigen Nachweise liegen.');
}

function stateLoad(input) {
  const file = input.files && input.files[0];
  input.value = '';
  if (!file) return;
  const rd = new FileReader();
  rd.onload = () => {
    let s;
    try { s = JSON.parse(rd.result); }
    catch(e) { msg('err', 'Die Datei ist kein gültiges JSON.'); return; }
    if (s.format !== STATE_FORMAT) {
      msg('err', 'Unbekanntes Format. Erwartet wird eine Zustandsdatei '
        + `im Format ${STATE_FORMAT}.`);
      return;
    }
    const known = new Set(ALL_OBJECTS.map(o => o.bam_id));
    const gaps = {}, unknown = [];
    Object.entries(s.gaps||{}).forEach(([k,v]) => {
      if (known.has(k)) gaps[k] = v; else unknown.push(k);
    });
    GAPS = gaps;
    saveGaps();
    if (Array.isArray(s.history)) {
      localStorage.setItem('bam_history', JSON.stringify(s.history));
    }
    if (s.organisation) localStorage.setItem('bam_exp_org', s.organisation);
    if (s.assessor) localStorage.setItem('bam_exp_assessor', s.assessor);
    if (Array.isArray(s.scope) && s.scope.length) {
      SCOPE = s.scope;
      localStorage.setItem('bam_scope', JSON.stringify(SCOPE));
    }
    if (Array.isArray(s.iso_implemented)) {
      ISOIMPL = new Set(s.iso_implemented);
      saveIsoImpl();
    }
    render();
    let t = `Zustand geladen: ${Object.keys(GAPS).length} Bewertungen`;
    if (s.model_version && s.model_version !== DB.version) {
      t += `. Die Datei wurde mit Modellversion ${s.model_version} `
        + `gesichert, diese Datei enthält ${DB.version}`;
    }
    if (unknown.length) {
      t += `. ${unknown.length} Bewertungen betreffen BAM-IDs, die dieses `
        + 'Modell nicht kennt, und wurden nicht übernommen';
    }
    msg(unknown.length ? 'err' : 'ok', t + '.');
  };
  rd.readAsText(file);
}

// ─────────────────────────────────────────────────────────────────
// EXPORT IM BROWSER
//
// Dieselben 23 Spalten wie bam_export.py, damit die Einzeldatei beim
// Arbeitspapier nicht schlechter ist als die Server-Fassung. Nur die
// XLSX-Mappe entfaellt, weil sie openpyxl braucht; dort steht das
// Fristenblatt, hier kommt es als zweite CSV.
// ─────────────────────────────────────────────────────────────────
const EXP_COLS = [
  ['bam_id','BAM-ID'], ['regulation','Regulierung'], ['article','Fundstelle'],
  ['requirement','Anforderung'], ['gap_question','Prüffrage'],
  ['answer','Bewertung'], ['finding','Feststellung / Hinweis'],
  ['priority','Priorität'], ['risk_score','Risikoscore'],
  ['fine_max','Bußgeldrahmen'], ['remediation','Maßnahme'],
  ['effort','Aufwand'], ['pt_min','PT min'], ['pt_max','PT max'],
  ['deadline','Zeithorizont'], ['control','Control'],
  ['control_type','Control-Art'], ['evidence_type','Nachweis'],
  ['iso27001','ISO 27001:2022'], ['iso27001_coverage','ISO-Abdeckung'],
  ['cross_refs','Querverweise'], ['fristen','Fristen'],
  ['bam_uri','Referenz']
];

// Spalten des Fristenblatts, identisch zu DEADLINE_COLUMNS in
// bam_export.py, damit Einzeldatei und Server dasselbe Papier liefern.
const DL_COLS = [
  ['deadline_id','Frist-ID'], ['regulation','Regulierung'],
  ['title','Frist'], ['type','Typ'], ['start','Startpunkt'],
  ['dauer','Dauer'], ['obergrenze','Zweite Uhr'], ['kette','Meldekette'],
  ['stufe','Stufe'], ['recipient','Adressat'], ['obligation','Zu liefern'],
  ['applies_to','Bemisst'], ['fundstelle','Fundstelle'],
  ['hinweis','Hinweis'], ['deadline_uri','Referenz']
];
const DL_TYPE_LABEL = {statutory:'Stichtag', recurring:'wiederkehrend',
  event_triggered:'ereignisgesteuert', derived:'selbst gesetzt'};
const EXP_LABEL = {ja:'erfüllt', teil:'teilweise erfüllt', nein:'nicht erfüllt'};
const BAM_BASE = 'https://bam.brain-media.de';

function _fine(risk) {
  const f = (risk||{}).regulatory_fine || {};
  const parts = [];
  if (typeof f.max_eur === 'number') {
    parts.push(f.max_eur.toLocaleString('de-DE') + ' EUR');
  } else if (f.max_eur) { parts.push(String(f.max_eur)); }
  if (f.max_pct) parts.push(String(f.max_pct));
  return parts.join(' oder ');
}

function exportRows(onlyGaps) {
  const rows = [];
  OBJECTS.forEach(o => {
    const req = o.requirement||{}, gap = o.gap_check||{}, rem = o.remediation||{};
    const risk = o.risk||{}, ctrl = o.control||{}, evid = o.evidence||{};
    // Ab 2.0.5 ist iso27001_2022_controls das massgebliche Feld;
    // iso27001_mapping liefert nur noch die Abdeckungsangabe.
    const iso = o.iso27001_mapping||{}, iso2022 = o.iso27001_2022_controls||[];
    const cost = rem.cost_estimate||{};
    const a = GAPS[o.bam_id];
    if (onlyGaps && a !== 'teil' && a !== 'nein') return;
    const finding = a==='nein' ? (gap.if_no||'')
                  : a==='teil' ? (gap.if_partial||'')
                  : a==='ja'   ? (gap.if_yes||'') : '';
    rows.push({
      bam_id:o.bam_id||'', regulation:o.regulation||'', article:o.article||'',
      requirement:req.text||'', gap_question:gap.question||'',
      answer:EXP_LABEL[a]||'nicht bewertet', finding:finding,
      priority:ctrl.priority||req.priority||'',
      risk_score:risk.score??'', fine_max:_fine(risk),
      remediation:rem.summary||'', effort:rem.effort||'',
      pt_min:cost.pt_min??'', pt_max:cost.pt_max??'',
      deadline:rem.deadline||'', control:ctrl.measure||'',
      control_type:ctrl.type||'', evidence_type:evid.type||'',
      iso27001:iso2022.join(', '), iso27001_coverage:iso.coverage||'',
      cross_refs:(o.cross_refs||[]).join(', '),
      fristen:(_dlBack()[o.bam_id]||[]).join(', '),
      bam_uri:o.bam_id ? BAM_BASE+'/id/'+o.bam_id : ''
    });
  });
  return rows;
}

// Rueckrichtung Anforderung -> Fristen, berechnet statt gepflegt.
function _dlBack() {
  const m = {};
  (DB_DL.items||[]).forEach(d =>
    (d.applies_to||[]).forEach(b => (m[b] = m[b]||[]).push(d.deadline_id)));
  return m;
}

// Fristen zu den exportierten Anforderungen, in denselben Spalten wie
// bam_export.build_deadline_rows().
function exportDeadlineRows(rows) {
  const items = DB_DL.items||[];
  if (!items.length) return [];
  const events = DB_DL.events||{};
  const chains = {};
  (DB_DL.chains||[]).forEach(c => chains[c.chain_id]=c);
  const nur = new Set((rows||[]).map(r=>r.bam_id));
  // Zusaetzlich die Regulierung pruefen: die Cross-Objekte stehen in
  // fast allen Meldeketten, weil ein Vorfall mehrere gleichzeitig
  // startet. Ohne diese Bedingung bekaeme ein Export ueber NIS-2 und
  // DSGVO auch die DORA-Fristen.
  const regs = new Set((rows||[]).map(r=>r.regulation));
  const lbl = k => (events[k]||{}).label || k || '';
  return items.filter(d => (d.applies_to||[]).some(b=>nur.has(b))
                        && regs.has(d.regulation)).map(d => {
    const t = d.trigger||{}, iv = d.interval||{};
    let start='', dauer='';
    if (d.type==='statutory') { start='Stichtag'; dauer=d.date||''; }
    else if (d.type==='recurring') {
      start=lbl(iv.anchor);
      dauer='alle '+dlOffsetLabel({value:iv.every, unit:iv.unit});
    } else {
      start=lbl(t.event);
      dauer = t.offset ? dlOffsetLabel(t.offset)
            : (t.on_request ? 'auf Ersuchen' : (t.qualifier||''));
    }
    const ober = t.cap
      ? dlOffsetLabel(t.cap.offset)+' ab '+lbl(t.cap.event) : '';
    const c = chains[d.chain_id]||{};
    const hin = [];
    if (d.scope) hin.push(d.scope);
    if (d.exemption) hin.push(d.exemption);
    if ((d.first_due||{}).note) hin.push(d.first_due.note);
    if (d.previous_date) hin.push('vorher '+d.previous_date
      +', geändert durch '+(d.change_ref||''));
    if (t.extension) hin.push('verlängerbar um '
      +dlOffsetLabel(t.extension.offset)+' ('+(t.extension.condition||'')+')');
    if (d.alternative_to) hin.push('tritt an die Stelle von '+d.alternative_to);
    return {
      deadline_id:d.deadline_id, regulation:d.regulation||'',
      title:d.title||'', type:DL_TYPE_LABEL[d.type]||d.type||'',
      start:start, dauer:dauer, obergrenze:ober,
      kette:c.title||'',
      stufe:d.position ? d.position+' von '+((c.steps||[]).length) : '',
      recipient:d.recipient||'', obligation:d.obligation||'',
      applies_to:(d.applies_to||[]).join(', '),
      fundstelle:[d.article, d.national_basis].filter(Boolean).join(' · '),
      hinweis:hin.join(' | '),
      deadline_uri:BAM_BASE+'/id/'+d.deadline_id
    };
  });
}

function exportCsv(rows) {
  const q = v => '"' + String(v==null?'':v).replace(/"/g,'""')
    .replace(/\r?\n/g,' ') + '"';
  const lines = [EXP_COLS.map(c => q(c[1])).join(';')];
  rows.forEach(r => lines.push(EXP_COLS.map(c => q(r[c[0]])).join(';')));
  // Die Fristen stehen bewusst nicht hier, sondern in einer eigenen
  // Datei (exportDeadlineCsv). Zwei Tabellen in einer CSV sind keine
  // CSV mehr: jeder Parser liest den zweiten Kopf als Datenzeile der
  // ersten Tabelle. Dieselbe Aufteilung gilt serverseitig, wo die
  // Fristen ein eigenes Arbeitsblatt bekommen.
  // BOM, damit Excel die Umlaute als UTF-8 liest
  return new Blob(['﻿'+lines.join('\r\n')],
                  {type:'text/csv;charset=utf-8'});
}

function exportDeadlineCsv(dl) {
  const q = v => '"' + String(v==null?'':v).replace(/"/g,'""')
    .replace(/\r?\n/g,' ') + '"';
  const lines = [DL_COLS.map(c => q(c[1])).join(';')];
  dl.forEach(r => lines.push(DL_COLS.map(c => q(r[c[0]])).join(';')));
  return new Blob(['\ufeff'+lines.join('\r\n')],
                  {type:'text/csv;charset=utf-8'});
}

function exportJson(rows, org, assessor, note) {
  const {rows:summary, tot} = reportSummary();
  const payload = {
    generated: new Date().toISOString(),
    generator: 'BAM Core Einzeldatei',
    model_version: DB.version || null,
    model_released: DB.released || null,
    scope: SCOPE || [],
    organisation: org || '', assessor: assessor || '', note: note || '',
    summary: {per_regulation: summary, total: tot},
    rows: rows,
    fristen: exportDeadlineRows(rows)
  };
  return new Blob([JSON.stringify(payload, null, 2)],
                  {type:'application/json'});
}
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default="bam_database.json")
    ap.add_argument("--html", default="bam_dashboard.html")
    ap.add_argument("--out", default="bam-core.html")
    ap.add_argument("--fonts", default="fonts",
                    help="Ordner mit den woff2-Dateien, siehe FONTS")
    args = ap.parse_args()

    db_path, html_path = Path(args.db), Path(args.html)
    for p in (db_path, html_path):
        if not p.exists():
            print(f"Nicht gefunden: {p}")
            return 1

    db = json.loads(db_path.read_text(encoding="utf-8"))
    html = html_path.read_text(encoding="utf-8")

    # Das Modell wird als JSON-Block eingebettet. '<' wird maskiert,
    # damit kein '</script' im Text den Block vorzeitig schliesst.
    payload = json.dumps(db, ensure_ascii=False, separators=(",", ":"))
    payload = payload.replace("<", "\\u003c")

    # ── CSS ──────────────────────────────────────────────────────────
    # Vor dem Einbetten der Schriften, denn das bringt ein zweites
    # </style> mit und die Verankerung hier erwartet genau eines.
    html = anchor(html, "</style>", EXTRA_CSS + "</style>", "style-ende")

    # ── Schriftarten einbetten ───────────────────────────────────────
    css, missing = font_css(Path(args.fonts))
    if css:
        html = anchor(html, OLD_FONTLINKS, css, "schriftarten")
        fonts_ok = True
    else:
        print(f"  Hinweis: {missing} fehlt in {args.fonts}/, die Schriften "
              "werden von Google geladen. Die Datei ist damit nicht "
              "offline-vollstaendig.")
        fonts_ok = False

    # ── Kopf, Titel, Navigation ──────────────────────────────────────
    html = anchor(html, OLD_HINT, NEW_HINT, "kopfkommentar")
    html = anchor(html, OLD_TITLE, NEW_TITLE, "titel")
    html = anchor(html, OLD_NAV, NEW_NAV, "navigation")

    # ── Startbildschirm und eingebettetes Modell ─────────────────────
    html = anchor(
        html, "<body>\n",
        '<body>\n\n<!-- UMFANGSAUSWAHL (Einzeldatei) -->\n'
        '<div id="scope-screen"></div>\n\n',
        "body-anfang")
    html = anchor(
        html, "<script>\n// ─",
        '<script type="application/json" id="bam-db">' + payload
        + "</script>\n\n<script>\n// ─",
        "modell-einbettung")

    # ── Datenzugriff ─────────────────────────────────────────────────
    html = anchor(html, OLD_CONFIG, NEW_CONFIG, "config")
    html = anchor(html, OLD_REQ, NEW_REQ, "req")
    html = anchor(html, OLD_INIT, NEW_INIT, "init")
    # Die Zustands-API (ab 3.1) spricht mit einem Server. In der
    # Einzeldatei sind beide Funktionen leer, damit das Versprechen
    # "keine Netzanfrage" am Text pruefbar bleibt.
    html = leere_funktion(html, "persistGaps")
    html = leere_funktion(html, "initState")

    # ── Export ───────────────────────────────────────────────────────
    html = anchor(html, OLD_RUNEXPORT, NEW_RUNEXPORT, "runexport")
    html = anchor(html, OLD_CSVLOCAL, NEW_CSVLOCAL, "csv-rueckfallebene")
    html = anchor(html, OLD_FORMAT, NEW_FORMAT, "exportformate")
    html = anchor(html, OLD_EXPALERT, NEW_EXPALERT, "exporthinweis")
    html = anchor(html, OLD_EXPCOUNT, NEW_EXPCOUNT, "exportanzahl")
    html = anchor(html, OLD_EXPNOTE, NEW_EXPNOTE, "exportnotiz")

    # ── Zusaetzliches JavaScript vor dem Start ───────────────────────
    extra = (EXTRA_JS
             .replace("__SCOPE_INFO__",
                      json.dumps(SCOPE_INFO, ensure_ascii=False))
             .replace("__CROSS_NOTE__",
                      json.dumps(CROSS_NOTE, ensure_ascii=False))
             .replace("__CHECK_QUESTIONS__",
                      json.dumps(CHECK_QUESTIONS, ensure_ascii=False)))
    html = anchor(html, "\ninit();\n</script>",
                  extra + "\ninit();\n</script>", "init-aufruf")

    for verboten in ("fetch(", "XMLHttpRequest", "const API_BASE"):
        if verboten in html:
            print(f"FEHLER: '{verboten}' steht noch in der Einzeldatei, "
                  "sie waere nicht autark.")
            sys.exit(1)

    out = Path(args.out)
    out.write_text(html, encoding="utf-8")
    kb = out.stat().st_size / 1024
    print(f"BAM Core Einzeldatei erzeugt: {out}")
    print(f"  Modellversion {db.get('version')}, Stand {db.get('released')}")
    print(f"  {len(db.get('objects', []))} Objekte eingebettet")
    print(f"  {kb:.0f} kB, keine Installation, kein Server")
    print("  Schriften eingebettet, keine Netzanfrage" if fonts_ok
          else "  Schriften von Google, also eine Netzanfrage")
    return 0


if __name__ == "__main__":
    sys.exit(main())
