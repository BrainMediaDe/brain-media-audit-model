#!/usr/bin/env python3
"""
build_ids.py – erzeugt Compliance Trace, die auflösbaren Seiten für
bam.brain-media.de.

Liest bam_database.json und schreibt nach ./public:

    public/index.html                   Verzeichnis aller BAM-IDs
    public/id/<BAM-ID>/index.html       Menschenlesbare Seite
    public/id/<BAM-ID>/index.json       Maschinenlesbares Objekt
    public/id/index.json                Index aller IDs
    public/assets/trace.css             Stylesheet (RAMS BASE v2)
    public/404.html, .htaccess, sitemap.xml, robots.txt

Aufruf:
    python3 build_ids.py [--db bam_database.json] [--out public] [--css trace_base.css]

Die erzeugten Dateien sind statisch. Es wird kein Server benötigt.
"""

import argparse
import html
import json
import os
import shutil
import sys
from datetime import date

BASE_URL = "https://bam.brain-media.de"
SITE_URL = "https://www.brain-media.de"
SERVICE = "Compliance Trace"

EXTRA_CSS = """
/* Compliance Trace */
.trace-sub{font-family:var(--mono);font-size:11px;color:var(--gray-400);letter-spacing:.02em}
.id-title{font-family:var(--mono);font-size:30px;font-weight:500;letter-spacing:-.02em;word-break:break-word;margin-bottom:.4rem}
.id-lead{font-size:19px;color:var(--gray-800);line-height:1.5;margin-bottom:1.25rem;max-width:720px}
.tag-row{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:1.5rem}
.tag-row .tag{background:var(--gray-50);color:var(--gray-600);border:1px solid var(--gray-100)}
.q-line{font-size:16px;font-weight:500;margin-bottom:.75rem}
.steps-ol{margin:0 0 1rem 1.15rem;font-size:15px;color:var(--gray-800)}
.steps-ol li{margin-bottom:.35rem}
.cite-box{font-family:var(--mono);font-size:14px;background:var(--gray-50);border:1px solid var(--gray-100);border-radius:var(--rmd);padding:.75rem 1rem;margin-bottom:.5rem;overflow-x:auto;word-break:break-all}
.idlist{list-style:none;margin:0;padding:0}
.idlist li{border-bottom:1px solid var(--gray-100)}
.idlist a{display:block;padding:.75rem 0;text-decoration:none;color:var(--black)}
.idlist a:hover{background:var(--gray-50)}
.idlist .code{font-family:var(--mono);font-size:14px;display:block}
.idlist .desc{font-size:14px;color:var(--gray-600);margin-top:2px;line-height:1.45;display:block}
.group-head{font-family:var(--mono);font-size:11px;letter-spacing:.1em;text-transform:uppercase;color:var(--gray-400);margin:2.25rem 0 .5rem;padding-bottom:.5rem;border-bottom:1px solid var(--gray-100)}
.group-head:first-of-type{margin-top:0}
"""


def e(value):
    if value is None:
        return ""
    return html.escape(str(value), quote=True)


def page(title, description, canonical, body, depth):
    up = "../" * depth
    return f"""<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title}</title>
<meta name="description" content="{description}">
<link rel="canonical" href="{canonical}">
<meta name="robots" content="index, follow">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=DM+Mono:wght@300;400;500&family=DM+Sans:ital,opsz,wght@0,9..40,300;0,9..40,400;0,9..40,500;0,9..40,600;1,9..40,300&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{up}assets/trace.css">
</head>
<body>
<nav>
  <a class="nav-brand" href="{BASE_URL}/">{SERVICE} <span class="trace-sub">&middot; Brain-Media Audit Model</span></a>
  <ul class="nav-links">
    <li><a href="{BASE_URL}/">Alle BAM-IDs</a></li>
    <li><a href="{SITE_URL}/executable_compliance.html">Executable Compliance</a></li>
    <li><a href="{SITE_URL}/compliance-complete.html">Compliance Complete</a></li>
    <li><a href="{SITE_URL}/compliance-delta.html">Compliance Delta</a></li>
    <li><a href="{SITE_URL}/" class="nav-cta">Brain-Media.de &rarr;</a></li>
  </ul>
  <button class="nav-toggle" aria-label="Men&uuml;" onclick="toggleNav()">
    <span id="bar1"></span><span id="bar2"></span><span id="bar3"></span>
  </button>
</nav>
<nav class="nav-drawer" id="nav-drawer">
  <a href="{BASE_URL}/">Alle BAM-IDs</a>
  <a href="{SITE_URL}/executable_compliance.html">Executable Compliance</a>
  <a href="{SITE_URL}/compliance-complete.html">Compliance Complete</a>
  <a href="{SITE_URL}/compliance-delta.html">Compliance Delta</a>
  <a href="{SITE_URL}/bibliothek.html">Bibliothek</a>
  <a href="{SITE_URL}/blog.html">Blog</a>
  <a href="https://github.com/BrainMediaDe/brain-media-audit-model">GitHub-Repository</a>
</nav>
<main>
<section><div class="section-inner">
{body}
</div></section>
</main>
<footer>
  <span class="footer-left">{SERVICE} &middot; Brain-Media Audit Model &middot; Dr. Holger Reibold &middot; Datenmodell unter CC BY-SA 4.0</span>
  <div class="footer-right">
    <a href="https://github.com/BrainMediaDe/brain-media-audit-model">Repository</a>
    <a href="{SITE_URL}/kontakt.html">Kontakt</a>
    <a href="{SITE_URL}/impressum.html">Impressum</a>
    <a href="{SITE_URL}/datenschutz.html">Datenschutz</a>
  </div>
</footer>
<script>
function toggleNav(){{
  var d=document.getElementById('nav-drawer');
  var b1=document.getElementById('bar1'),b2=document.getElementById('bar2'),b3=document.getElementById('bar3');
  var open=d.classList.toggle('open');
  if(b1){{b1.style.transform=open?'translateY(5.5px) rotate(45deg)':'';}}
  if(b2){{b2.style.opacity=open?'0':'';}}
  if(b3){{b3.style.transform=open?'translateY(-5.5px) rotate(-45deg)':'';}}
}}
</script>
</body>
</html>
"""


def render_object(obj, model_version, released, fristen=()):
    bid = obj["bam_id"]
    req = obj.get("requirement") or {}
    gap = obj.get("gap_check") or {}
    rem = obj.get("remediation") or {}
    risk = obj.get("risk") or {}
    ctrl = obj.get("control") or {}
    evid = obj.get("evidence") or {}
    # Ab 2.0.5: Control-Nummern aus iso27001_2022_controls. Das Altfeld
    # iso27001_mapping.controls ist nur halb auf die Fassung 2022 migriert
    # und liefert hier nur noch die Abdeckungsangabe.
    iso = obj.get("iso27001_mapping") or {}
    iso_2022 = obj.get("iso27001_2022_controls") or []

    summary = rem.get("summary") or req.get("text", "")
    canonical = f"{BASE_URL}/id/{bid}"
    p = []
    a = p.append

    a('<div class="breadcrumb">'
      f'<a href="{BASE_URL}/">{SERVICE}</a><span>/</span>'
      f'<a href="{BASE_URL}/">BAM-IDs</a><span>/</span>{e(bid)}</div>')
    a(f'<p class="section-eyebrow">{e(obj.get("regulation"))} &middot; {e(obj.get("article"))}</p>')
    a(f'<h1 class="id-title">{e(bid)}</h1>')
    if summary:
        a(f'<p class="id-lead">{e(summary)}</p>')

    a('<div class="meta-row">')
    a(f'<div class="meta-item"><p class="meta-label">Modellversion</p><p class="meta-val">{e(model_version)}</p></div>')
    a(f'<div class="meta-item"><p class="meta-label">Stand</p><p class="meta-val">{e(released)}</p></div>')
    a(f'<div class="meta-item"><p class="meta-label">Lebenszyklus</p><p class="meta-val">{e(obj.get("lifecycle", "active"))}</p></div>')
    if req.get("priority"):
        a(f'<div class="meta-item"><p class="meta-label">Priorit&auml;t</p><p class="meta-val">{e(req["priority"])}</p></div>')
    a("</div>")

    if obj.get("tags"):
        a('<div class="tag-row">' +
          "".join(f'<span class="tag">{e(t)}</span>' for t in obj["tags"]) + "</div>")

    def feat(label, value):
        if not value:
            return
        a(f'<div class="feature-item"><p class="feature-name">{label}</p>'
          f'<p class="feature-desc">{value}</p></div>')

    a('<div class="page-section"><p class="section-label">Anforderung</p>')
    a(f'<p class="section-body">{e(req.get("text"))}</p>')
    a('<div class="features-list">')
    feat("Fundstelle", e(req.get("source")))
    a("</div></div>")

    if gap:
        a('<div class="page-section"><p class="section-label">Gap-Check</p>')
        a(f'<p class="q-line">{e(gap.get("question"))}</p>')
        a('<div class="features-list">')
        feat("Wenn ja", e(gap.get("if_yes")))
        feat("Teilweise", e(gap.get("if_partial")))
        feat("Wenn nein", e(gap.get("if_no")))
        a("</div></div>")

    if rem:
        a('<div class="page-section"><p class="section-label">Ma&szlig;nahme</p>')
        if rem.get("steps"):
            a('<ol class="steps-ol">' +
              "".join(f"<li>{e(s)}</li>" for s in rem["steps"]) + "</ol>")
        a('<div class="features-list">')
        feat("Aufwand", e(rem.get("effort")))
        cost = rem.get("cost_estimate") or {}
        if cost.get("pt_min") is not None:
            note = f" ({e(cost['note'])})" if cost.get("note") else ""
            feat("Sch&auml;tzung",
                 f"{e(cost['pt_min'])} bis {e(cost.get('pt_max'))} Personentage{note}")
        feat("Zeithorizont", e(rem.get("deadline")))
        if rem.get("tools"):
            feat("Hilfsmittel", e(", ".join(rem["tools"])))
        book = rem.get("book_reference") or {}
        if book.get("book"):
            chap = f", {e(book['chapter'])}" if book.get("chapter") else ""
            feat("Vertiefung",
                 f'<a href="{SITE_URL}/compliance-complete.html">{e(book["book"])}</a>{chap}')
        a("</div></div>")

    if risk:
        a('<div class="page-section"><p class="section-label">Risiko</p>')
        if risk.get("description"):
            a(f'<p class="section-body">{e(risk["description"])}</p>')
        a('<div class="features-list">')
        if risk.get("likelihood") is not None:
            feat("Eintritt", f"{e(risk['likelihood'])} von 5")
        if risk.get("impact") is not None:
            feat("Auswirkung", f"{e(risk['impact'])} von 5")
        fine = risk.get("regulatory_fine") or {}
        if fine:
            mx = fine.get("max_eur")
            mx = f"{mx:,.0f} EUR".replace(",", ".") if isinstance(mx, (int, float)) else e(mx)
            pct = f" oder {e(fine['max_pct'])}" if fine.get("max_pct") else ""
            basis = f'<br><span class="trace-sub">{e(fine.get("basis"))}</span>' if fine.get("basis") else ""
            feat("Bu&szlig;geldrahmen", f"{mx}{pct}{basis}")
        a("</div></div>")

    if ctrl or evid:
        a('<div class="page-section"><p class="section-label">Control und Nachweis</p>')
        a('<div class="features-list">')
        feat("Control", e(ctrl.get("measure")))
        feat("Art", e(ctrl.get("type")))
        feat("Dringlichkeit", e(ctrl.get("priority")))
        feat("Nachweis", e(evid.get("type")))
        feat("Vorlage", e(evid.get("template")))
        a("</div></div>")

    if obj.get("cross_refs") or iso_2022:
        a('<div class="page-section"><p class="section-label">Verkn&uuml;pfungen</p>')
        a('<div class="features-list">')
        if obj.get("cross_refs"):
            feat("Querverweise", e(", ".join(obj["cross_refs"])))
        if iso_2022:
            cov = f" ({e(iso['coverage'])})" if iso.get("coverage") else ""
            feat("ISO 27001:2022", e(", ".join(iso_2022)) + cov)
        a("</div></div>")

    # Rueckrichtung zu den Fristen. Sie steht nicht im Objekt, sondern
    # wird aus applies_to erzeugt; zwei gepflegte Richtungen laufen
    # auseinander.
    if fristen:
        a('<div class="page-section"><p class="section-label">'
          "Fristen zu dieser Anforderung</p><ul class=\"steps-ol\">")
        for f in fristen:
            a(f'<li><a href="{BASE_URL}/id/{e(f["deadline_id"])}">'
              f'{e(f["deadline_id"])}</a> &ndash; {e(f.get("title"))}</li>')
        a("</ul></div>")

    a('<div class="page-section"><p class="section-label">Diesen Bezeichner zitieren</p>')
    a(f'<div class="cite-box">BAM:{e(bid)}@{e(model_version)}</div>')
    a(f'<div class="cite-box">{canonical}</div>')
    a('<div class="note-box"><p class="note-label">Stabilit&auml;tszusage</p>'
      "<p>BAM-IDs sind stabil und werden nicht wiederverwendet. Regulierungsk&uuml;rzel, "
      "Nummer und Slug sind Lesehilfen, keine Aussage &uuml;ber den aktuellen Inhalt. "
      'Die vollst&auml;ndigen Zusagen stehen in <a href="https://github.com/BrainMediaDe/'
      'brain-media-audit-model/blob/main/docs/IDENTIFIERS.md">docs/IDENTIFIERS.md</a>.</p></div>')
    a(f'<p class="buy-hint">Maschinenlesbar: <a href="{canonical}/index.json">index.json</a></p>')
    a("</div>")

    ld = {
        "@context": "https://schema.org",
        "@type": "DefinedTerm",
        "@id": canonical,
        "identifier": bid,
        "name": f"{bid}: {summary}"[:110],
        "description": (req.get("text") or "")[:300],
        "inDefinedTermSet": {
            "@type": "DefinedTermSet",
            "name": SERVICE + " \u00b7 Brain-Media Audit Model",
            "url": BASE_URL,
        },
        "url": canonical,
    }
    a('<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + "</script>")

    return page(
        title=f"{bid} &middot; {e(obj.get('regulation'))} {e(obj.get('article'))} &middot; {SERVICE}",
        description=e((req.get("text") or "")[:180]),
        canonical=canonical,
        body="\n".join(p),
        depth=2,
    )


# ----------------------------------------------------------------------
# Fristen (ab 2.1)
#
# Eine Frist-ID, die nicht aufloest, waere eine gebrochene Zusage: Der
# Export schreibt sie als dauerhafte Adresse in jedes Arbeitspapier.
# Deshalb bekommen Fristen dieselben Seiten wie die Objekte.
# ----------------------------------------------------------------------

DL_TYP = {
    "statutory": "Stichtag",
    "recurring": "wiederkehrende Pflicht",
    "event_triggered": "ereignisgesteuert",
    "derived": "selbst gesetzt",
}

DL_EINHEIT = {
    "hours": ("Stunde", "Stunden"),
    "days": ("Tag", "Tage"),
    "weeks": ("Woche", "Wochen"),
    "months": ("Monat", "Monate"),
    "years": ("Jahr", "Jahre"),
}


def dl_dauer(off):
    if not off:
        return ""
    ein, viele = DL_EINHEIT.get(off.get("unit"), (off.get("unit"),) * 2)
    v = off.get("value")
    return f"{v} {ein if v == 1 else viele}"


def render_deadline(d, block, model_version, released):
    did = d["deadline_id"]
    events = block.get("events") or {}
    chains = {c.get("chain_id"): c for c in block.get("chains") or []}
    t = d.get("trigger") or {}
    iv = d.get("interval") or {}
    lbl = lambda k: (events.get(k) or {}).get("label", k or "")
    canonical = f"{BASE_URL}/id/{did}"
    fund = " · ".join(x for x in (d.get("article"), d.get("national_basis")) if x)

    p = []
    a = p.append
    a('<div class="breadcrumb">'
      f'<a href="{BASE_URL}/">{SERVICE}</a><span>/</span>'
      f'<a href="{BASE_URL}/">BAM-IDs</a><span>/</span>{e(did)}</div>')
    a(f'<p class="section-eyebrow">{e(d.get("regulation"))} &middot; '
      f'{e(fund)}</p>')
    a(f'<h1 class="id-title">{e(did)}</h1>')
    a(f'<p class="id-lead">{e(d.get("title"))}</p>')

    a('<div class="meta-row">')
    a(f'<div class="meta-item"><p class="meta-label">Modellversion</p>'
      f'<p class="meta-val">{e(model_version)}</p></div>')
    a(f'<div class="meta-item"><p class="meta-label">Stand</p>'
      f'<p class="meta-val">{e(released)}</p></div>')
    a(f'<div class="meta-item"><p class="meta-label">Typ</p>'
      f'<p class="meta-val">{e(DL_TYP.get(d.get("type"), d.get("type")))}</p></div>')
    if d.get("verified"):
        a(f'<div class="meta-item"><p class="meta-label">Fundstelle gepr&uuml;ft</p>'
          f'<p class="meta-val">{e(d["verified"])}</p></div>')
    a("</div>")

    def feat(label, value):
        if not value:
            return
        a(f'<div class="feature-item"><p class="feature-name">{label}</p>'
          f'<p class="feature-desc">{value}</p></div>')

    a('<div class="page-section"><p class="section-label">Was gilt</p>')
    a(f'<p class="section-body">{e(d.get("description"))}</p>')
    a('<div class="features-list">')
    feat("Fundstelle", e(fund))
    feat("Adressat", e(d.get("recipient")))
    feat("Zu liefern", e(d.get("obligation")))
    feat("Geltungsbereich", e(d.get("scope")))
    feat("Ausnahme", e(d.get("exemption")))
    a("</div></div>")

    a('<div class="page-section"><p class="section-label">Wann sie l&auml;uft</p>')
    a('<div class="features-list">')
    if d.get("type") == "statutory":
        feat("Stichtag", e(d.get("date")))
        if d.get("previous_date"):
            feat("Vorher", e(d["previous_date"]) + ", ge&auml;ndert durch "
                 + e(d.get("change_ref")))
    elif d.get("type") == "recurring":
        feat("Intervall", "alle " + e(dl_dauer({"value": iv.get("every"),
                                                "unit": iv.get("unit")})))
        feat("Gerechnet ab", e(lbl(iv.get("anchor"))))
        fd = d.get("first_due") or {}
        if fd:
            nb = fd.get("not_before") or {}
            teile = []
            if fd.get("determined_by"):
                teile.append(e(fd["determined_by"]))
            if nb:
                teile.append("nicht vor " + e(dl_dauer(nb)) + " ab "
                             + e(lbl(nb.get("anchor"))))
            if fd.get("note"):
                teile.append(e(fd["note"]))
            feat("Erster Termin", ". ".join(teile))
    else:
        feat("Startpunkt", e(lbl(t.get("event"))))
        note = (events.get(t.get("event")) or {}).get("note")
        if note:
            feat("Zum Startpunkt", e(note))
        if t.get("offset"):
            kind = (" (Mindestdauer)" if t.get("offset_kind") == "minimum"
                    else "")
            feat("Dauer", e(dl_dauer(t["offset"])) + kind)
        elif t.get("on_request"):
            feat("Dauer", "Keine Frist im Rechtsakt; die Pflicht entsteht "
                          "erst mit dem Ersuchen der Beh&ouml;rde.")
        if t.get("qualifier"):
            feat("Wortlaut", e(t["qualifier"]))
        cap = t.get("cap") or {}
        if cap:
            feat("Zweite Uhr", e(dl_dauer(cap.get("offset"))) + " ab "
                 + e(lbl(cap.get("event")))
                 + '<br><span class="trace-sub">Beide laufen gleichzeitig. '
                   "Ma&szlig;geblich ist, welche zuerst abl&auml;uft.</span>")
        ext = t.get("extension") or {}
        if ext:
            hin = ("um " + e(dl_dauer(ext.get("offset"))) + " ("
                   + e(ext.get("condition")) + ")")
            if ext.get("notice_within"):
                hin += (", Mitteilung binnen "
                        + e(dl_dauer(ext["notice_within"])))
            feat("Verl&auml;ngerbar", hin)
        if t.get("clock_note"):
            feat("Zum Fristlauf", e(t["clock_note"]))
    a("</div></div>")

    kette = chains.get(d.get("chain_id"))
    if kette:
        art = {"alternatives": "Alternativen, keine Stufenfolge",
               "parallel": "parallele Adressaten"}.get(kette.get("kind"),
                                                       "Stufenfolge")
        a('<div class="page-section"><p class="section-label">Meldekette</p>')
        a(f'<p class="section-body">{e(kette.get("title"))} '
          f'({e(art)}). {e(kette.get("note") or "")}</p>')
        a('<ol class="steps-ol">')
        for sid in kette.get("steps") or []:
            marke = " &larr; diese Frist" if sid == did else ""
            a(f'<li><a href="{BASE_URL}/id/{e(sid)}">{e(sid)}</a>{marke}</li>')
        a("</ol>")
        if d.get("alternative_to"):
            a(f'<p class="section-body">Tritt an die Stelle von '
              f'<a href="{BASE_URL}/id/{e(d["alternative_to"])}">'
              f'{e(d["alternative_to"])}</a>.</p>')
        a("</div>")

    if d.get("applies_to"):
        a('<div class="page-section"><p class="section-label">'
          "Bemisst diese Anforderungen</p><ul class=\"steps-ol\">")
        for bid in d["applies_to"]:
            a(f'<li><a href="{BASE_URL}/id/{e(bid)}">{e(bid)}</a></li>')
        a("</ul></div>")

    a('<div class="page-section"><p class="section-label">'
      "Diesen Bezeichner zitieren</p>")
    a(f'<div class="cite-box">BAM:{e(did)}@{e(model_version)}</div>')
    a(f'<div class="cite-box">{canonical}</div>')
    a('<div class="note-box"><p class="note-label">Was hier nicht steht</p>'
      "<p>Diese Seite nennt die Frist, nicht ihren Stand. Restlaufzeit, "
      "Zieldatum, Verantwortlicher und Erledigungsstatus beschreiben eine "
      "Organisation und geh&ouml;ren nicht in den Kanon. "
      'Die Zusagen zu den Bezeichnern stehen in <a href="https://github.com/'
      'BrainMediaDe/brain-media-audit-model/blob/main/docs/IDENTIFIERS.md">'
      "docs/IDENTIFIERS.md</a>.</p></div>")
    a(f'<p class="buy-hint">Maschinenlesbar: '
      f'<a href="{canonical}/index.json">index.json</a></p>')
    a("</div>")

    ld = {
        "@context": "https://schema.org",
        "@type": "DefinedTerm",
        "@id": canonical,
        "identifier": did,
        "name": f"{did}: {d.get('title', '')}"[:110],
        "description": (d.get("description") or "")[:300],
        "inDefinedTermSet": {
            "@type": "DefinedTermSet",
            "name": SERVICE + " \u00b7 Brain-Media Audit Model",
            "url": BASE_URL,
        },
        "url": canonical,
    }
    a('<script type="application/ld+json">'
      + json.dumps(ld, ensure_ascii=False) + "</script>")

    return page(
        title=f"{did} &middot; {e(d.get('regulation'))} &middot; {SERVICE}",
        description=e((d.get("description") or "")[:180]),
        canonical=canonical,
        body="\n".join(p),
        depth=2,
    )


def render_index(objects, model_version, released):
    p = []
    a = p.append

    a(f'<div class="breadcrumb"><a href="{SITE_URL}/">Brain-Media.de</a>'
      f"<span>/</span>{SERVICE}</div>")
    a('<p class="section-eyebrow">Verzeichnis</p>')
    a(f"<h1>{SERVICE}.</h1>")
    a('<p class="page-subtitle">Stabile Bezeichner f&uuml;r regulatorische Anforderungen, '
      "dauerhaft aufl&ouml;sbar.</p>")
    a('<p class="section-body">F&uuml;r Schwachstellen gibt es CVE, f&uuml;r '
      "Angriffstechniken ATT&amp;CK. F&uuml;r regulatorische Anforderungen gibt es keinen "
      "etablierten Bezeichner. Es fehlt eine gemeinsame Sprache f&uuml;r Sachverhalte wie "
      "&bdquo;die Anforderung, die NIS-2 Art. 21 Abs. 2 Buchst. d und DORA Art. 28 "
      "gleichzeitig abdeckt&ldquo;.</p>")
    a(f'<p class="section-body">{SERVICE} l&ouml;st diese Bezeichner auf. Jede Anforderung '
      "des Brain-Media Audit Model tr&auml;gt eine eigene BAM-ID, die stabil bleibt, nicht "
      "wiederverwendet wird und dauerhaft unter einer festen Adresse erreichbar ist. "
      "Berichte, Ausschreibungen und Pr&uuml;fdokumente k&ouml;nnen damit auf eine konkrete "
      "Anforderung verweisen, statt sie zu umschreiben.</p>")

    a('<div class="meta-row">')
    a(f'<div class="meta-item"><p class="meta-label">Modellversion</p><p class="meta-val">{e(model_version)}</p></div>')
    a(f'<div class="meta-item"><p class="meta-label">Stand</p><p class="meta-val">{e(released)}</p></div>')
    a(f'<div class="meta-item"><p class="meta-label">Bezeichner</p><p class="meta-val">{len(objects)}</p></div>')
    a('<div class="meta-item"><p class="meta-label">Lizenz</p><p class="meta-val">CC BY-SA 4.0</p></div>')
    a("</div>")

    a('<div class="note-box"><p class="note-label">Was eine BAM-ID zusagt</p>'
      "<p>Regulierungsk&uuml;rzel, Nummer und Slug sind Lesehilfen. Wird ein Rechtsakt neu "
      "gefasst und die Fundstelle umnummeriert, bleibt die ID unver&auml;ndert. Die aktuelle "
      "Fundstelle steht im Objekt.</p></div>")

    by_reg = {}
    for o in objects:
        by_reg.setdefault(o.get("regulation", "Sonstige"), []).append(o)

    a('<div class="page-section"><p class="section-label">Alle Bezeichner</p>')
    for reg in sorted(by_reg, key=lambda r: (r == "CROSS", r)):
        group = sorted(by_reg[reg], key=lambda o: o["bam_id"])
        a(f'<p class="group-head">{e(reg)} &middot; {len(group)} Objekte</p>')
        a('<ul class="idlist">')
        for o in group:
            rem = o.get("remediation") or {}
            req = o.get("requirement") or {}
            desc = rem.get("summary") or req.get("text", "")
            a(f'<li><a href="{BASE_URL}/id/{e(o["bam_id"])}">'
              f'<span class="code">{e(o["bam_id"])}</span>'
              f'<span class="desc">{e(desc[:130])}</span></a></li>')
        a("</ul>")
    a("</div>")

    a('<div class="page-section"><p class="section-label">Zitierweise</p>')
    a(f'<div class="cite-box">BAM:NIS2-023-MELDUNG@{e(model_version)}</div>')
    a(f'<div class="cite-box">{BASE_URL}/id/NIS2-023-MELDUNG</div>')
    a('<p class="section-body">Die Regeln f&uuml;r Aufbau, Stabilit&auml;t und Zitierweise '
      'stehen in <a href="https://github.com/BrainMediaDe/brain-media-audit-model/blob/main/'
      'docs/IDENTIFIERS.md">docs/IDENTIFIERS.md</a>. Welche Anforderungen von einer '
      f'Rechts&auml;nderung betroffen sind, ordnet <a href="{SITE_URL}/compliance-delta.html">'
      "Compliance Delta</a> ein.</p></div>")

    return page(
        title=f"{SERVICE} &middot; Verzeichnis der BAM-IDs",
        description=("Stabile, dauerhaft aufl&ouml;sbare Bezeichner f&uuml;r regulatorische "
                     "Anforderungen aus NIS-2, DORA, Cyber Resilience Act, EU AI Act und DSGVO."),
        canonical=f"{BASE_URL}/",
        body="\n".join(p),
        depth=0,
    )


def render_404():
    body = (
        '<p class="section-eyebrow">404</p>'
        "<h1>Diese BAM-ID gibt es nicht.</h1>"
        '<p class="page-subtitle">Vergebene Bezeichner bleiben dauerhaft erreichbar.</p>'
        '<p class="section-body">Ersetzte oder zur&uuml;ckgezogene Objekte werden nicht '
        "gel&ouml;scht, sondern verweisen auf ihren Nachfolger. Wenn Sie hier landen, wurde "
        "diese ID nie vergeben oder der Verweis enth&auml;lt einen Tippfehler.</p>"
        f'<div class="btn-row"><a class="btn btn-primary" href="{BASE_URL}/">'
        "Zum vollst&auml;ndigen Verzeichnis</a></div>"
    )
    return page(f"Unbekannte BAM-ID &middot; {SERVICE}", "Unbekannter Bezeichner.",
                f"{BASE_URL}/404.html", body, depth=0).replace(
        '<meta name="robots" content="index, follow">',
        '<meta name="robots" content="noindex">')


HTACCESS = """Options -Indexes
DirectoryIndex index.html

# MCP-Server: Claude und andere Clients entfernen den Schraegstrich am
# Ende der Adresse. /mcp muss deshalb ohne Umleitung antworten.
<IfModule mod_rewrite.c>
  RewriteEngine On
  RewriteRule ^mcp$ mcp/index.php [L]
</IfModule>

AddDefaultCharset UTF-8
AddType application/json .json

<IfModule mod_headers.c>
  <FilesMatch "\\.json$">
    Header set Access-Control-Allow-Origin "*"
    Header set Cache-Control "public, max-age=3600"
  </FilesMatch>
</IfModule>

ErrorDocument 404 /404.html
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default="bam_database.json")
    ap.add_argument("--out", default="public")
    ap.add_argument("--css", default="trace_base.css",
                    help="Basis-Stylesheet der Website (RAMS BASE v2)")
    ap.add_argument("--schema", default="schema/bam-database.schema.json",
                    help="Wird unter /data/ mit ausgeliefert, falls vorhanden")
    args = ap.parse_args()

    if not os.path.exists(args.db):
        sys.exit(f"Datenbank nicht gefunden: {args.db}")
    if not os.path.exists(args.css):
        sys.exit(f"Stylesheet nicht gefunden: {args.css}")

    with open(args.db, encoding="utf-8") as fh:
        db = json.load(fh)
    base_css = open(args.css, encoding="utf-8").read()

    schema = None
    if os.path.exists(args.schema):
        with open(args.schema, encoding="utf-8") as fh:
            schema = json.load(fh)

    objects = db.get("objects", [])
    dl_block = db.get("deadlines") or {}
    deadlines = dl_block.get("items") or []
    model_version = str(db.get("version") or db.get("schema_version") or "2.0")
    released = str(db.get("released") or date.today().isoformat())

    # Objekte und Fristen teilen sich einen Namensraum unter /id/.
    # Eine Kollision wuerde eine Seite still ueberschreiben.
    seen = set()
    for o in objects:
        bid = o.get("bam_id")
        if not bid:
            sys.exit("Objekt ohne bam_id gefunden.")
        if bid in seen:
            sys.exit(f"Doppelte bam_id: {bid}")
        seen.add(bid)
    for d in deadlines:
        did = d.get("deadline_id")
        if not did:
            sys.exit("Frist ohne deadline_id gefunden.")
        if did in seen:
            sys.exit(f"Bezeichner doppelt vergeben: {did}")
        seen.add(did)

    out = args.out
    if os.path.isdir(out):
        shutil.rmtree(out)
    os.makedirs(os.path.join(out, "id"), exist_ok=True)
    os.makedirs(os.path.join(out, "assets"), exist_ok=True)

    with open(os.path.join(out, "assets", "trace.css"), "w", encoding="utf-8") as fh:
        fh.write(base_css + EXTRA_CSS)

    # Anforderung -> Fristen, einmal berechnet
    fristen_je_objekt = {}
    for d in deadlines:
        for bid in d.get("applies_to") or []:
            fristen_je_objekt.setdefault(bid, []).append(d)

    for o in objects:
        d = os.path.join(out, "id", o["bam_id"])
        os.makedirs(d, exist_ok=True)
        meine = fristen_je_objekt.get(o["bam_id"], [])
        with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as fh:
            fh.write(render_object(o, model_version, released, meine))
        payload = dict(o)
        payload["_deadlines"] = [x["deadline_id"] for x in meine]
        payload["_bam_uri"] = f"{BASE_URL}/id/{o['bam_id']}"
        payload["_model_version"] = model_version
        payload["_service"] = SERVICE
        payload["_license"] = db.get("_license")
        payload["_attribution"] = db.get("_attribution")
        with open(os.path.join(d, "index.json"), "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=2)

    for d in deadlines:
        dd = os.path.join(out, "id", d["deadline_id"])
        os.makedirs(dd, exist_ok=True)
        with open(os.path.join(dd, "index.html"), "w", encoding="utf-8") as fh:
            fh.write(render_deadline(d, dl_block, model_version, released))
        payload = dict(d)
        payload["_bam_uri"] = f"{BASE_URL}/id/{d['deadline_id']}"
        payload["_model_version"] = model_version
        payload["_service"] = SERVICE
        payload["_license"] = db.get("_license")
        payload["_attribution"] = db.get("_attribution")
        # Das Ereignis mitliefern: wer die Frist maschinell liest, soll
        # den Startpunkt nicht erst im Gesamtmodell nachschlagen muessen.
        ev = (d.get("trigger") or {}).get("event")
        if ev:
            payload["_event"] = (dl_block.get("events") or {}).get(ev)
        with open(os.path.join(dd, "index.json"), "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=2)

    with open(os.path.join(out, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(render_index(objects, model_version, released))
    with open(os.path.join(out, "404.html"), "w", encoding="utf-8") as fh:
        fh.write(render_404())

    with open(os.path.join(out, "id", "index.json"), "w", encoding="utf-8") as fh:
        json.dump({
            "service": SERVICE,
            "model": "Brain-Media Audit Model (BAM)",
            "version": model_version,
            "released": released,
            "count": len(objects),
            "deadline_count": len(deadlines),
            "license": db.get("_license"),
            "ids": [{"bam_id": o["bam_id"],
                     "regulation": o.get("regulation"),
                     "article": o.get("article"),
                     "uri": f"{BASE_URL}/id/{o['bam_id']}"} for o in objects],
            "deadlines": [{"deadline_id": d["deadline_id"],
                           "regulation": d.get("regulation"),
                           "type": d.get("type"),
                           "title": d.get("title"),
                           "uri": f"{BASE_URL}/id/{d['deadline_id']}"}
                          for d in deadlines],
        }, fh, ensure_ascii=False, indent=2)

    # ------------------------------------------------------------------
    # Versionierte Daten-URLs (ab 2.0.5)
    #
    # Das vollstaendige Modell unter einer festen Adresse je Modellversion,
    # dazu /data/latest/ als Verweis auf den aktuellen Stand. Damit kann ein
    # fremdes System BAM beziehen, ohne das Repository anzufassen, und sich
    # auf eine Version festlegen.
    # ------------------------------------------------------------------
    data_root = os.path.join(out, "data")

    def schreibe_version(folder, daten, schema_daten):
        d = os.path.join(data_root, folder)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "bam_database.json"), "w", encoding="utf-8") as fh:
            json.dump(daten, fh, ensure_ascii=False, indent=2)
        if schema_daten:
            with open(os.path.join(d, "bam-database.schema.json"), "w",
                      encoding="utf-8") as fh:
                json.dump(schema_daten, fh, ensure_ascii=False, indent=2)

    eintraege = []

    # Fruehere Modellversionen aus archive/. Eine veroeffentlichte Zitation
    # wie BAM:NIS2-023-MELDUNG@2.0 muss aufloesbar bleiben, siehe
    # docs/IDENTIFIERS.md. Bis 3.0 schrieb dieser Bau nur die aktuelle
    # Version, sodass ein Ersetzen des Verzeichnisses auf dem Server die
    # aelteren Staende mitnahm. Jetzt entstehen sie bei jedem Lauf.
    archiv = os.path.join(os.path.dirname(os.path.abspath(__file__)), "archive")
    if os.path.isdir(archiv):
        for name in sorted(os.listdir(archiv)):
            if not (name.startswith("bam_database-") and name.endswith(".json")):
                continue
            alt_version = name[len("bam_database-"):-len(".json")]
            if alt_version == model_version:
                continue
            with open(os.path.join(archiv, name), encoding="utf-8") as fh:
                alt = json.load(fh)
            alt_schema = None
            sp = os.path.join(archiv, f"bam-database-{alt_version}.schema.json")
            if os.path.isfile(sp):
                with open(sp, encoding="utf-8") as fh:
                    alt_schema = json.load(fh)
            schreibe_version(alt_version, alt, alt_schema)
            eintrag = {
                "version": alt_version,
                "released": alt.get("released"),
                "objects": len(alt.get("objects") or []),
                "database": f"{BASE_URL}/data/{alt_version}/bam_database.json",
            }
            if alt_schema:
                eintrag["schema"] = (f"{BASE_URL}/data/{alt_version}/"
                                     "bam-database.schema.json")
            eintraege.append(eintrag)

    schreibe_version(model_version, db, schema)
    schreibe_version("latest", db, schema)
    eintraege.append({
        "version": model_version,
        "released": released,
        "objects": len(objects),
        "database": f"{BASE_URL}/data/{model_version}/bam_database.json",
        "schema": f"{BASE_URL}/data/{model_version}/bam-database.schema.json",
    })
    eintraege.sort(key=lambda x: [int(t) for t in str(x["version"]).split(".")
                                  if t.isdigit()])

    with open(os.path.join(data_root, "index.json"), "w", encoding="utf-8") as fh:
        json.dump({
            "service": SERVICE,
            "model": "Brain-Media Audit Model (BAM)",
            "current": model_version,
            "released": released,
            "license": db.get("_license"),
            "attribution": db.get("_attribution"),
            "note": ("Eine Modellversion bezeichnet den Stand des Datenmodells. "
                     "Release-Nummern des Repositorys sind davon unabhaengig; "
                     "den genauen Stand bestimmen version und released zusammen."),
            "versions": eintraege,
            "latest": {
                "database": f"{BASE_URL}/data/latest/bam_database.json",
                "schema": f"{BASE_URL}/data/latest/bam-database.schema.json",
            },
        }, fh, ensure_ascii=False, indent=2)

    with open(os.path.join(out, ".htaccess"), "w", encoding="utf-8") as fh:
        fh.write(HTACCESS)

    urls = ([f"{BASE_URL}/"]
            + [f"{BASE_URL}/id/{o['bam_id']}" for o in objects]
            + [f"{BASE_URL}/id/{d['deadline_id']}" for d in deadlines])
    today = date.today().isoformat()
    sm = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u in urls:
        sm.append(f"<url><loc>{u}</loc><lastmod>{today}</lastmod></url>")
    sm.append("</urlset>")
    with open(os.path.join(out, "sitemap.xml"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(sm))
    with open(os.path.join(out, "robots.txt"), "w", encoding="utf-8") as fh:
        fh.write(f"User-agent: *\nAllow: /\nSitemap: {BASE_URL}/sitemap.xml\n")

    print(f"{SERVICE}: {len(objects)} Objekte und {len(deadlines)} Fristen "
          f"erzeugt in {out}/")


if __name__ == "__main__":
    main()
