#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build_deadlines.py — erzeugt den Block `deadlines` für BAM Core (ab 2.1)
und schreibt ihn in bam_database.json.

Jede Frist in diesem Modul ist gegen den Rechtstext oder eine
amtliche Fundstelle geprüft. Das Feld `source` nennt die Fundstelle,
`verified` das Datum der Prüfung. Nicht geprüftes gehört nicht in
den Kanon.

Aufruf:  python3 build_deadlines.py [--dry-run]
"""

import json
import sys
from pathlib import Path

DB = Path(__file__).with_name("bam_database.json")
VERIFIED = "2026-11-02"
STAND = "2026-12-23"

# Fristen, die fuer Modellversion 3.0.1 erneut geprueft wurden.
GEPRUEFT_301 = "2026-12-23"

AUSNAHME_FINANZ_MELDUNG = (
    "Gilt nicht für Finanzunternehmen nach Art. 2 Abs. 2 DORA und "
    "gleichgestellte Unternehmen (§ 28 Abs. 6 Nr. 1 BSIG); für "
    "Finanzunternehmen gilt KETTE-DORA-019. Nach § 28 Abs. 7 BSIG gilt "
    "§ 32 BSIG auch nicht für Betreiber kritischer Anlagen, soweit sie eine "
    "Anlage für solche Unternehmen betreiben."
)

# ---------------------------------------------------------------------------
# Ereigniskatalog
#
# Der Kern von 2.1: eine ereignisgesteuerte Frist hat keinen Termin,
# sondern einen Startpunkt. Dieser Katalog benennt die Startpunkte
# einmal, damit sie nicht in 31 Fristen unterschiedlich heißen.
# ---------------------------------------------------------------------------

EVENTS = {
    # NIS-2 / BSIG
    "kenntnis_sicherheitsvorfall": {
        "label": "Kenntnis von einem erheblichen Sicherheitsvorfall",
        "note": "Kenntnis, nicht Bestätigung. Die Uhr läuft ab dem "
                "Zeitpunkt, zu dem die Einrichtung den Vorfall als "
                "erheblich erkennen konnte.",
    },
    "ersuchen_behoerde": {
        "label": "Ersuchen der zuständigen Behörde",
        "note": "Kein eigener Zeitpunkt im Rechtsakt. Die Frist entsteht "
                "erst mit der Anforderung.",
    },
    "abgabe_meldung_nis2": {
        "label": "Abgabe der Meldung nach § 32 Abs. 1 Nr. 2 BSIG (72-Stunden-Meldung)",
        "note": "Anker der Abschlussmeldung. Nicht die Kenntnis, sondern "
                "die eigene Meldung startet die Monatsfrist.",
    },
    "vorfall_dauert_an": {
        "label": "Fortdauer des Vorfalls zum Zeitpunkt der Abschlussmeldung",
        "note": "Zustand, nicht Zeitpunkt. Er tauscht die Abschlussmeldung "
                "gegen eine Fortschrittsmeldung.",
    },
    "erstmalige_betroffenheit": {
        "label": "Eintritt der Betroffenheit als Einrichtung, erstmals oder erneut",
        "note": "Betroffenheit entsteht durch Schwellenwerte, nicht durch "
                "einen Bescheid. Der Betroffenheits-Check liefert den "
                "Anhaltspunkt, nicht das Datum.",
    },
    "aenderung_registrierungsangaben": {
        "label": "Kenntnis einer Änderung der Registrierungsangaben",
        "note": None,
    },
    # DORA
    "einstufung_schwerwiegend": {
        "label": "Einstufung des IKT-Vorfalls als schwerwiegend",
        "note": "Eigener Akt des Finanzunternehmens. Er startet die "
                "4-Stunden-Frist und ist damit selbst fristrelevant: "
                "späte Einstufung heilt die Frist nicht, weil die "
                "24-Stunden-Obergrenze ab Kenntnis daneben läuft.",
    },
    "kenntnis_ikt_vorfall": {
        "label": "Kenntnis von einem IKT-bezogenen Vorfall",
        "note": "Anker der Obergrenze, nicht der Regelfrist.",
    },
    "abgabe_erstmeldung_dora": {
        "label": "Abgabe der DORA-Erstmeldung",
        "note": None,
    },
    "abgabe_zwischenmeldung_dora": {
        "label": "Abgabe der DORA-Zwischenmeldung oder ihrer letzten Aktualisierung",
        "note": "Jede Aktualisierung setzt den Anker neu. Der "
                "Abschlussbericht läuft ab der letzten, nicht ab der "
                "ersten Zwischenmeldung.",
    },
    # CRA
    "kenntnis_ausgenutzte_schwachstelle": {
        "label": "Kenntnis einer aktiv ausgenutzten Schwachstelle im Produkt",
        "note": "Aktiv ausgenutzt, nicht nur bekannt. Eine gemeldete, "
                "aber nicht ausgenutzte Schwachstelle löst diese Kette "
                "nicht aus.",
    },
    "verfuegbarkeit_korrekturmassnahme": {
        "label": "Verfügbarkeit einer Korrektur- oder Risikominderungsmaßnahme",
        "note": "Besonderheit des CRA: Solange keine Maßnahme existiert, "
                "läuft die Frist für den Abschlussbericht nicht an.",
    },
    "kenntnis_schwerer_vorfall_cra": {
        "label": "Kenntnis eines schwerwiegenden Sicherheitsvorfalls mit "
                 "Auswirkung auf die Produktsicherheit",
        "note": None,
    },
    "abgabe_meldung_cra": {
        "label": "Abgabe der CRA-Meldung nach 72 Stunden",
        "note": None,
    },
    "inverkehrbringen": {
        "label": "Inverkehrbringen des Produkts",
        "note": None,
    },
    # EU AI Act
    "kenntnis_schwerer_ki_vorfall": {
        "label": "Kenntnis von einem schwerwiegenden Vorfall",
        "note": None,
    },
    "feststellung_kausalzusammenhang": {
        "label": "Feststellung oder naheliegende Vermutung eines "
                 "Kausalzusammenhangs zwischen KI-System und Vorfall",
        "note": "Art. 73 nennt zwei Anker gleichzeitig: die Feststellung "
                "des Zusammenhangs und die Kenntnis des Vorfalls. Die "
                "äußere Grenze bemisst sich nach der Kenntnis.",
    },
    # DSGVO
    "bekanntwerden_datenschutzverletzung": {
        "label": "Bekanntwerden einer Verletzung des Schutzes "
                 "personenbezogener Daten",
        "note": None,
    },
    "feststellung_hohes_risiko": {
        "label": "Feststellung eines voraussichtlich hohen Risikos für "
                 "die Rechte und Freiheiten natürlicher Personen",
        "note": None,
    },
    "eingang_betroffenenantrag": {
        "label": "Eingang eines Antrags einer betroffenen Person",
        "note": None,
    },
    # Anker wiederkehrender Pflichten
    "letzter_nachweis": {
        "label": "Vorlage des letzten Nachweises",
        "note": None,
    },
    "letzter_test": {
        "label": "Abschluss des letzten Tests",
        "note": None,
    },
}

# ---------------------------------------------------------------------------
# Meldeketten
#
# Eine Kette ist die maßgebliche Reihenfolge. Die einzelne Frist nennt
# nur ihre `chain_id` und `position`, damit Reihenfolge und Frist nicht
# an zwei Stellen stehen und sich widersprechen können.
# ---------------------------------------------------------------------------

CHAINS = [
    {
        "chain_id": "KETTE-NIS2-023",
        "title": "Meldekette erheblicher Sicherheitsvorfall (NIS-2 / BSIG)",
        "regulation": "NIS-2",
        "steps": [
            "FRIST-NIS2-023a-FRUEHWARNUNG",
            "FRIST-NIS2-023b-MELDUNG",
            "FRIST-NIS2-023c-ZWISCHENMELDUNG",
            "FRIST-NIS2-023d-ABSCHLUSSMELDUNG",
        ],
        "note": "Die Zwischenmeldung hat keine eigene Frist; sie entsteht "
                "nur auf Ersuchen. Dauert der Vorfall noch an, tritt die "
                "Fortschrittsmeldung an die Stelle der Abschlussmeldung.",
    },
    {
        "chain_id": "KETTE-DORA-019",
        "title": "Meldekette schwerwiegender IKT-bezogener Vorfall (DORA)",
        "regulation": "DORA",
        "steps": [
            "FRIST-DORA-019a-ERSTMELDUNG",
            "FRIST-DORA-019b-ZWISCHENMELDUNG",
            "FRIST-DORA-019c-ABSCHLUSSBERICHT",
        ],
        "note": "Die einzige Kette mit zwei gleichzeitigen Ankern in der "
                "ersten Stufe: 4 Stunden ab Einstufung, gedeckelt auf 24 "
                "Stunden ab Kenntnis. Die folgenden Stufen hängen an der "
                "eigenen vorherigen Meldung, nicht am Vorfall.",
    },
    {
        "chain_id": "KETTE-CRA-014-SCHWACHSTELLE",
        "title": "Meldekette aktiv ausgenutzte Schwachstelle (CRA)",
        "regulation": "CRA",
        "steps": [
            "FRIST-CRA-014a-FRUEHWARNUNG-SCHWACHSTELLE",
            "FRIST-CRA-014b-MELDUNG-SCHWACHSTELLE",
            "FRIST-CRA-014c-ABSCHLUSS-SCHWACHSTELLE",
        ],
        "note": "Die Abschlussstufe hängt nicht an einer Meldung, sondern "
                "an der Verfügbarkeit einer Korrekturmaßnahme. Ohne "
                "Maßnahme läuft keine Frist.",
    },
    {
        "chain_id": "KETTE-CRA-014-VORFALL",
        "title": "Meldekette schwerwiegender Sicherheitsvorfall (CRA)",
        "regulation": "CRA",
        "steps": [
            "FRIST-CRA-014d-FRUEHWARNUNG-VORFALL",
            "FRIST-CRA-014e-MELDUNG-VORFALL",
            "FRIST-CRA-014f-ABSCHLUSS-VORFALL",
        ],
        "note": "Fristen und Empfänger decken sich mit der "
                "Schwachstellenkette, Inhalt und Abschlussanker nicht. "
                "Deshalb zwei Ketten und nicht eine.",
    },
    {
        "chain_id": "KETTE-AIACT-073",
        "title": "Meldung schwerwiegender Vorfälle (EU AI Act)",
        "regulation": "EU AI Act",
        "steps": [
            "FRIST-AIACT-073a-MELDUNG",
            "FRIST-AIACT-073b-MELDUNG-VERSTOSS",
            "FRIST-AIACT-073c-MELDUNG-TODESFALL",
        ],
        "note": "Keine Kette im Sinne einer Reihenfolge, sondern drei "
                "Alternativen. Welche gilt, entscheidet die Art des "
                "Vorfalls; die kürzeste geht vor.",
        "kind": "alternatives",
    },
    {
        "chain_id": "KETTE-DSGVO-033",
        "title": "Meldekette Datenschutzverletzung (DSGVO)",
        "regulation": "DSGVO",
        "steps": [
            "FRIST-DSGVO-033-AUFSICHTSBEHOERDE",
            "FRIST-DSGVO-034-BENACHRICHTIGUNG",
        ],
        "note": "Zwei Adressaten, nicht zwei Stufen. Die Benachrichtigung "
                "der Betroffenen hängt am Risiko, nicht an der Meldung "
                "an die Aufsichtsbehörde.",
        "kind": "parallel",
    },
]


def f(**kw):
    """Fristobjekt mit stabiler Feldreihenfolge und Standardwerten."""
    o = {
        "deadline_id": None,
        "type": None,
        "produces_event": None,
        "regulation": None,
        "article": None,
        "national_basis": None,
        "title": None,
        "description": None,
        "applies_to": [],
        "recipient": None,
        "obligation": None,
        "chain_id": None,
        "position": None,
        "lifecycle": "active",
        "valid_from": None,
        "source": None,
        "verified": VERIFIED,
    }
    o.update(kw)
    return o


# ---------------------------------------------------------------------------
# Die Fristen
# ---------------------------------------------------------------------------

ITEMS = []

# --- NIS-2 ------------------------------------------------------------------

ITEMS += [
    f(
        deadline_id="FRIST-NIS2-023a-FRUEHWARNUNG",
        type="event_triggered",
        regulation="NIS-2",
        article="Art. 23 Abs. 4 Buchst. a",
        national_basis="§ 32 Abs. 1 Nr. 1 BSIG",
        title="Frühe Erstmeldung binnen 24 Stunden",
        description="Erste Meldung an die gemeinsame Meldestelle von BSI "
                    "und BBK. Sie verlangt noch keine Bewertung, sondern "
                    "die Angabe, ob ein Verdacht auf rechtswidrige oder "
                    "böswillige Handlungen besteht oder eine "
                    "grenzüberschreitende Wirkung möglich ist.",
        applies_to=["NIS2-023-MELDUNG", "CROSS-INCIDENT-001"],
        recipient="Gemeinsame Meldestelle des BSI und des BBK",
        obligation="Erstmeldung mit Verdachtsangabe",
        trigger={
            "event": "kenntnis_sicherheitsvorfall",
            "offset": {"value": 24, "unit": "hours"},
            "qualifier": "unverzüglich",
            "clock": "calendar",
        },
        chain_id="KETTE-NIS2-023",
        position=1,
        exemption=AUSNAHME_FINANZ_MELDUNG,
        verified=GEPRUEFT_301,
        valid_from="2025-12-06",
        source="NIS-2 Art. 23 Abs. 4 Buchst. a; § 32 Abs. 1 Nr. 1 BSIG "
               "(gesetze-im-internet.de)",
    ),
    f(
        deadline_id="FRIST-NIS2-023b-MELDUNG",
        produces_event="abgabe_meldung_nis2",
        type="event_triggered",
        regulation="NIS-2",
        article="Art. 23 Abs. 4 Buchst. b",
        national_basis="§ 32 Abs. 1 Nr. 2 BSIG",
        title="Meldung des Sicherheitsvorfalls binnen 72 Stunden",
        description="Bestätigung oder Aktualisierung der Erstmeldung, "
                    "erste Bewertung einschließlich Schweregrad und "
                    "Auswirkungen, gegebenenfalls "
                    "Kompromittierungsindikatoren. Die Frist läuft ab "
                    "Kenntnis, nicht ab der Erstmeldung.",
        applies_to=["NIS2-023-MELDUNG", "CROSS-INCIDENT-001"],
        recipient="Gemeinsame Meldestelle des BSI und des BBK",
        obligation="Meldung mit Erstbewertung und Indikatoren",
        trigger={
            "event": "kenntnis_sicherheitsvorfall",
            "offset": {"value": 72, "unit": "hours"},
            "qualifier": "unverzüglich",
            "clock": "calendar",
        },
        chain_id="KETTE-NIS2-023",
        position=2,
        exemption=AUSNAHME_FINANZ_MELDUNG,
        verified=GEPRUEFT_301,
        valid_from="2025-12-06",
        source="NIS-2 Art. 23 Abs. 4 Buchst. b; § 32 Abs. 1 Nr. 2 BSIG",
    ),
    f(
        deadline_id="FRIST-NIS2-023c-ZWISCHENMELDUNG",
        type="event_triggered",
        regulation="NIS-2",
        article="Art. 23 Abs. 4 Buchst. c",
        national_basis="§ 32 Abs. 1 Nr. 3 BSIG",
        title="Zwischenmeldung auf Ersuchen",
        description="Relevante Statusaktualisierungen. Es gibt keine "
                    "gesetzliche Frist; die Pflicht entsteht erst mit dem "
                    "Ersuchen der Behörde. Sie steht hier, weil eine "
                    "Kette ohne diese Stufe eine Lücke hat.",
        applies_to=["NIS2-023-MELDUNG", "CROSS-INCIDENT-001"],
        recipient="Bundesamt für Sicherheit in der Informationstechnik",
        obligation="Statusaktualisierung",
        trigger={
            "event": "ersuchen_behoerde",
            "offset": None,
            "qualifier": "unverzüglich",
            "clock": "calendar",
            "on_request": True,
        },
        chain_id="KETTE-NIS2-023",
        position=3,
        exemption=AUSNAHME_FINANZ_MELDUNG,
        verified=GEPRUEFT_301,
        valid_from="2025-12-06",
        source="NIS-2 Art. 23 Abs. 4 Buchst. c; § 32 Abs. 1 Nr. 3 BSIG",
    ),
    f(
        deadline_id="FRIST-NIS2-023d-ABSCHLUSSMELDUNG",
        type="event_triggered",
        regulation="NIS-2",
        article="Art. 23 Abs. 4 Buchst. d",
        national_basis="§ 32 Abs. 1 Nr. 4 BSIG",
        title="Abschlussmeldung binnen eines Monats",
        description="Ausführliche Beschreibung des Vorfalls mit "
                    "Schweregrad und Auswirkungen, Art der Bedrohung oder "
                    "wahrscheinliche Ursache, getroffene und laufende "
                    "Abhilfemaßnahmen sowie gegebenenfalls "
                    "grenzüberschreitende Auswirkungen. Anker ist die "
                    "eigene 72-Stunden-Meldung.",
        applies_to=["NIS2-023-MELDUNG", "NIS2-021b-IR", "CROSS-INCIDENT-001"],
        recipient="Gemeinsame Meldestelle des BSI und des BBK",
        obligation="Abschlussbericht",
        trigger={
            "event": "abgabe_meldung_nis2",
            "offset": {"value": 1, "unit": "months"},
            "qualifier": None,
            "clock": "calendar",
        },
        chain_id="KETTE-NIS2-023",
        position=4,
        exemption=AUSNAHME_FINANZ_MELDUNG,
        verified=GEPRUEFT_301,
        valid_from="2025-12-06",
        source="NIS-2 Art. 23 Abs. 4 Buchst. d; § 32 Abs. 1 Nr. 4 BSIG",
    ),
    f(
        deadline_id="FRIST-NIS2-023e-FORTSCHRITTSMELDUNG",
        type="event_triggered",
        regulation="NIS-2",
        article="Art. 23 Abs. 4",
        national_basis="§ 32 Abs. 2 BSIG",
        title="Fortschrittsmeldung statt Abschlussmeldung",
        description="Dauert der Vorfall zum Zeitpunkt der Abschlussmeldung "
                    "noch an, tritt eine Fortschrittsmeldung an deren "
                    "Stelle. Die Abschlussmeldung folgt nach "
                    "abschließender Bearbeitung. Die Monatsfrist ist "
                    "damit keine Abschlussfrist, sondern eine "
                    "Berichtsfrist.",
        applies_to=["NIS2-023-MELDUNG", "CROSS-INCIDENT-001"],
        recipient="Gemeinsame Meldestelle des BSI und des BBK",
        obligation="Fortschrittsmeldung",
        trigger={
            "event": "vorfall_dauert_an",
            "offset": {"value": 1, "unit": "months"},
            "qualifier": None,
            "clock": "calendar",
            "anchor_of": "abgabe_meldung_nis2",
        },
        chain_id="KETTE-NIS2-023",
        position=4,
        alternative_to="FRIST-NIS2-023d-ABSCHLUSSMELDUNG",
        exemption=AUSNAHME_FINANZ_MELDUNG,
        verified=GEPRUEFT_301,
        valid_from="2025-12-06",
        source="§ 32 Abs. 2 BSIG",
    ),
    f(
        deadline_id="FRIST-NIS2-900-REGISTRIERUNG",
        type="event_triggered",
        regulation="NIS-2",
        article=None,
        national_basis="§ 33 Abs. 1 BSIG",
        title="Registrierung binnen drei Monaten",
        description="Besonders wichtige Einrichtungen, wichtige "
                    "Einrichtungen und Anbieter von "
                    "Domain-Name-Registry-Diensten übermitteln ihre "
                    "Angaben binnen drei Monaten, nachdem sie erstmals "
                    "oder erneut als solche gelten. Die Frist läuft ohne "
                    "Bescheid und ohne Aufforderung.",
        applies_to=["NIS2-900-UMSETZUNGSPLAN", "NIS2-020-GOVERNANCE"],
        recipient="Bundesamt für Sicherheit in der Informationstechnik",
        obligation="Registrierungsangaben",
        trigger={
            "event": "erstmalige_betroffenheit",
            "offset": {"value": 3, "unit": "months"},
            "qualifier": None,
            "clock": "calendar",
        },
        valid_from="2025-12-06",
        source="§ 33 Abs. 1 BSIG (gesetze-im-internet.de)",
    ),
    f(
        deadline_id="FRIST-NIS2-901-REGISTRIERUNG-AENDERUNG",
        type="event_triggered",
        regulation="NIS-2",
        article=None,
        national_basis="§ 33 Abs. 5 BSIG",
        title="Änderung der Registrierungsangaben binnen zwei Wochen",
        description="Änderungen der übermittelten Angaben sind "
                    "unverzüglich, spätestens binnen zwei Wochen ab "
                    "Kenntnis zu melden. Die kürzeste Dauerpflicht im "
                    "BSIG und die am häufigsten übersehene.",
        applies_to=["NIS2-900-UMSETZUNGSPLAN"],
        recipient="Bundesamt für Sicherheit in der Informationstechnik",
        obligation="Änderungsmeldung",
        trigger={
            "event": "aenderung_registrierungsangaben",
            "offset": {"value": 2, "unit": "weeks"},
            "qualifier": "unverzüglich",
            "clock": "calendar",
        },
        valid_from="2025-12-06",
        source="§ 33 Abs. 5 BSIG",
    ),
    f(
        deadline_id="FRIST-NIS2-902-KRITIS-NACHWEIS",
        type="recurring",
        regulation="NIS-2",
        article=None,
        national_basis="§ 39 Abs. 1 BSIG",
        title="Nachweis angemessener Maßnahmen alle drei Jahre",
        description="Betreiber kritischer Anlagen weisen die Umsetzung der "
                    "Maßnahmen durch Sicherheitsaudits, Prüfungen oder "
                    "Zertifizierungen nach, danach alle drei Jahre. Den "
                    "Termin des ersten Nachweises setzt das BSI im "
                    "Einvernehmen mit dem BBK; er liegt nicht vor Ablauf "
                    "von drei Jahren nach Eintritt der "
                    "Betreiberstellung.",
        applies_to=["NIS2-021-DOKU", "NIS2-021a-RISIKOANALYSE",
                    "NIS2-900-UMSETZUNGSPLAN"],
        recipient="Bundesamt für Sicherheit in der Informationstechnik",
        obligation="Auditergebnisse einschließlich festgestellter Mängel",
        interval={"every": 3, "unit": "years", "anchor": "letzter_nachweis"},
        first_due={
            "determined_by": "BSI im Einvernehmen mit dem BBK",
            "not_before": {"value": 3, "unit": "years",
                           "anchor": "erstmalige_betroffenheit"},
            "note": "Kein im Gesetz genanntes Datum. Wer hier ein Datum "
                    "einsetzt, erfindet es.",
        },
        scope="Betreiber kritischer Anlagen",
        exemption="Nicht für nach § 5 Abs. 7 KRITIS-Dachgesetz benannte "
                  "Betreiber (§ 39 Abs. 4 BSIG) und nicht für "
                  "Finanzunternehmen nach Art. 2 Abs. 2 DORA und "
                  "gleichgestellte Unternehmen (§ 28 Abs. 6 Nr. 1 BSIG).",
        verified=GEPRUEFT_301,
        valid_from="2025-12-06",
        source="§ 39 Abs. 1 und 4 BSIG",
    ),
]

# --- DORA -------------------------------------------------------------------

ITEMS += [
    f(
        deadline_id="FRIST-DORA-019a-ERSTMELDUNG",
        produces_event="abgabe_erstmeldung_dora",
        type="event_triggered",
        regulation="DORA",
        article="Art. 19 Abs. 4 Buchst. a",
        national_basis="Delegierte VO (EU) 2025/301",
        title="Erstmeldung binnen 4 Stunden, höchstens 24 Stunden ab Kenntnis",
        description="Die Erstmeldung ist so früh wie möglich, "
                    "spätestens 4 Stunden nach der Einstufung des "
                    "Vorfalls als schwerwiegend zu übermitteln. Daneben "
                    "gilt eine Obergrenze von 24 Stunden ab Kenntnis des "
                    "Vorfalls. Zwei Uhren laufen gleichzeitig; die "
                    "früher ablaufende gilt.",
        applies_to=["DORA-018-MELDUNG", "DORA-017-KLASSIFIZIERUNG",
                    "CROSS-INCIDENT-001"],
        recipient="Zuständige Aufsichtsbehörde",
        obligation="Erstmeldung",
        trigger={
            "event": "einstufung_schwerwiegend",
            "offset": {"value": 4, "unit": "hours"},
            "qualifier": "so früh wie möglich",
            "clock": "calendar_with_exception",
            "clock_note": "Die RTS enthalten Sonderregeln für Wochenenden "
                          "und Feiertage. Eine generelle Aussetzung der "
                          "Fristen ist nicht vorgesehen.",
            "cap": {
                "event": "kenntnis_ikt_vorfall",
                "offset": {"value": 24, "unit": "hours"},
            },
        },
        chain_id="KETTE-DORA-019",
        position=1,
        valid_from="2025-01-17",
        source="DORA Art. 19; Delegierte VO (EU) 2025/301 "
               "(regulation-dora.eu)",
    ),
    f(
        deadline_id="FRIST-DORA-019b-ZWISCHENMELDUNG",
        produces_event="abgabe_zwischenmeldung_dora",
        type="event_triggered",
        regulation="DORA",
        article="Art. 19 Abs. 4 Buchst. b",
        national_basis="Delegierte VO (EU) 2025/301",
        title="Zwischenmeldung binnen 72 Stunden nach der Erstmeldung",
        description="Anker ist die eigene Erstmeldung, nicht der Vorfall. "
                    "Nach der Zwischenmeldung ist bei jeder wesentlichen "
                    "Statusänderung zu aktualisieren; jede "
                    "Aktualisierung verschiebt den Anker des "
                    "Abschlussberichts.",
        applies_to=["DORA-018-MELDUNG", "CROSS-INCIDENT-001"],
        recipient="Zuständige Aufsichtsbehörde",
        obligation="Zwischenmeldung, danach Aktualisierung bei wesentlicher "
                   "Statusänderung",
        trigger={
            "event": "abgabe_erstmeldung_dora",
            "offset": {"value": 72, "unit": "hours"},
            "qualifier": None,
            "clock": "calendar_with_exception",
        },
        chain_id="KETTE-DORA-019",
        position=2,
        valid_from="2025-01-17",
        source="DORA Art. 19; Delegierte VO (EU) 2025/301",
    ),
    f(
        deadline_id="FRIST-DORA-019c-ABSCHLUSSBERICHT",
        type="event_triggered",
        regulation="DORA",
        article="Art. 19 Abs. 4 Buchst. c",
        national_basis="Delegierte VO (EU) 2025/301",
        title="Abschlussbericht binnen eines Monats nach der Zwischenmeldung",
        description="Spätestens einen Monat nach der Zwischenmeldung oder "
                    "deren letzter Aktualisierung. Wer lange "
                    "aktualisiert, verlängert damit auch die Frist für "
                    "den Abschluss; das ist kein Spielraum, sondern eine "
                    "Folge des Ankers.",
        applies_to=["DORA-018-MELDUNG", "DORA-011-BCM", "CROSS-INCIDENT-001"],
        recipient="Zuständige Aufsichtsbehörde",
        obligation="Abschlussbericht",
        trigger={
            "event": "abgabe_zwischenmeldung_dora",
            "offset": {"value": 1, "unit": "months"},
            "qualifier": None,
            "clock": "calendar",
        },
        chain_id="KETTE-DORA-019",
        position=3,
        valid_from="2025-01-17",
        source="DORA Art. 19; Delegierte VO (EU) 2025/301",
    ),
    f(
        deadline_id="FRIST-DORA-024-JAHRESTESTS",
        type="recurring",
        regulation="DORA",
        article="Art. 24 Abs. 6",
        national_basis=None,
        title="Angemessene Tests mindestens einmal jährlich",
        description="Finanzunternehmen, die keine Kleinstunternehmen sind, "
                    "stellen sicher, dass bei allen IKT-Systemen und "
                    "-Anwendungen, die kritische oder wichtige Funktionen "
                    "unterstützen, mindestens einmal jährlich "
                    "angemessene Tests durchgeführt werden. Die "
                    "Auswahl der Testart bleibt risikobasiert; die "
                    "Frequenz nicht.",
        applies_to=["DORA-024-TESTS", "DORA-011-BCM"],
        recipient=None,
        obligation="Testnachweis je kritischem System",
        interval={"every": 1, "unit": "years", "anchor": "letzter_test"},
        scope="Finanzunternehmen außer Kleinstunternehmen",
        valid_from="2025-01-17",
        source="DORA Art. 24 Abs. 6",
    ),
    f(
        deadline_id="FRIST-DORA-026-TLPT",
        type="recurring",
        regulation="DORA",
        article="Art. 26 Abs. 1",
        national_basis=None,
        title="Bedrohungsorientierter Penetrationstest mindestens alle drei Jahre",
        description="Threat-Led Penetration Testing für Unternehmen, die "
                    "nach den Kriterien der Aufsicht dazu verpflichtet "
                    "sind. Der Dreijahreszyklus ist eine Untergrenze; die "
                    "Aufsicht kann die Frequenz erhöhen.",
        applies_to=["DORA-024-TESTS"],
        recipient="Zuständige Aufsichtsbehörde (Bestätigung des Tests)",
        obligation="Testbericht und Bestätigung",
        interval={"every": 3, "unit": "years", "anchor": "letzter_test"},
        scope="Nach Aufsichtskriterien bestimmte Finanzunternehmen",
        valid_from="2025-01-17",
        source="DORA Art. 26 Abs. 1",
    ),
    f(
        deadline_id="FRIST-DORA-900-ANWENDBARKEIT",
        type="statutory",
        regulation="DORA",
        article="Art. 64",
        national_basis=None,
        title="DORA anwendbar seit 17.01.2025",
        description="Stichtag ohne Übergangsfrist für die Hauptpflichten. "
                    "Er steht hier, weil eine Fristenübersicht ohne den "
                    "Beginn der Anwendbarkeit unvollständig ist.",
        applies_to=["DORA-005-IKTRAHMEN"],
        date="2025-01-17",
        status_at_release="abgelaufen",
        valid_from="2022-12-27",
        source="VO (EU) 2022/2554 Art. 64",
    ),
]

# --- CRA --------------------------------------------------------------------

ITEMS += [
    f(
        deadline_id="FRIST-CRA-014a-FRUEHWARNUNG-SCHWACHSTELLE",
        type="event_triggered",
        regulation="CRA",
        article="Art. 14",
        national_basis=None,
        title="Frühwarnung zur ausgenutzten Schwachstelle binnen 24 Stunden",
        description="Meldung an das zuständige CSIRT und die ENISA "
                    "gleichzeitig über die Single Reporting Platform. "
                    "Inhalt der ersten Stufe sind die Mitgliedstaaten, in "
                    "denen das Produkt nach Kenntnis des Herstellers "
                    "bereitgestellt wurde.",
        applies_to=["CRA-002a-CVE", "CRA-002c-CVD", "CROSS-INCIDENT-001"],
        recipient="Zuständiges CSIRT und ENISA über die Single Reporting "
                  "Platform",
        obligation="Frühwarnung",
        trigger={
            "event": "kenntnis_ausgenutzte_schwachstelle",
            "offset": {"value": 24, "unit": "hours"},
            "qualifier": None,
            "clock": "calendar",
        },
        chain_id="KETTE-CRA-014-SCHWACHSTELLE",
        position=1,
        valid_from="2026-09-11",
        source="CRA Art. 14 und Art. 16 (cyber-regulierung.de)",
    ),
    f(
        deadline_id="FRIST-CRA-014b-MELDUNG-SCHWACHSTELLE",
        type="event_triggered",
        regulation="CRA",
        article="Art. 14",
        national_basis=None,
        title="Schwachstellenmeldung binnen 72 Stunden",
        description="Allgemeine Produktinformationen, Art der Ausnutzung "
                    "und der Schwachstelle, ergriffene Korrektur- oder "
                    "Risikominderungsmaßnahmen sowie Maßnahmen für "
                    "Nutzer, soweit verfügbar.",
        applies_to=["CRA-002a-CVE", "CRA-005-UPDATES", "CROSS-INCIDENT-001"],
        recipient="Zuständiges CSIRT und ENISA über die Single Reporting "
                  "Platform",
        obligation="Detaillierte Schwachstellenmeldung",
        trigger={
            "event": "kenntnis_ausgenutzte_schwachstelle",
            "offset": {"value": 72, "unit": "hours"},
            "qualifier": None,
            "clock": "calendar",
        },
        chain_id="KETTE-CRA-014-SCHWACHSTELLE",
        position=2,
        valid_from="2026-09-11",
        source="CRA Art. 14",
    ),
    f(
        deadline_id="FRIST-CRA-014c-ABSCHLUSS-SCHWACHSTELLE",
        type="event_triggered",
        regulation="CRA",
        article="Art. 14",
        national_basis=None,
        title="Abschlussbericht 14 Tage nach Verfügbarkeit einer Maßnahme",
        description="Beschreibung mit Schweregrad und Auswirkungen, "
                    "verfügbare Informationen zu böswilligen Akteuren "
                    "sowie Details zu Sicherheitsupdates oder "
                    "Korrekturmaßnahmen. Die Frist knüpft nicht an die "
                    "Kenntnis und nicht an eine eigene Meldung, sondern "
                    "an die Verfügbarkeit der Abhilfe.",
        applies_to=["CRA-002a-CVE", "CRA-005-UPDATES", "CROSS-INCIDENT-001"],
        recipient="ENISA und zuständiges CSIRT über die Single Reporting "
                  "Platform",
        obligation="Abschlussbericht",
        trigger={
            "event": "verfuegbarkeit_korrekturmassnahme",
            "offset": {"value": 14, "unit": "days"},
            "qualifier": None,
            "clock": "calendar",
        },
        chain_id="KETTE-CRA-014-SCHWACHSTELLE",
        position=3,
        valid_from="2026-09-11",
        source="CRA Art. 14",
    ),
    f(
        deadline_id="FRIST-CRA-014d-FRUEHWARNUNG-VORFALL",
        type="event_triggered",
        regulation="CRA",
        article="Art. 14",
        national_basis=None,
        title="Frühwarnung zum Sicherheitsvorfall binnen 24 Stunden",
        description="Inhalt der ersten Stufe ist die Angabe, ob der "
                    "Verdacht auf rechtswidrige oder böswillige "
                    "Handlungen besteht, gegebenenfalls zusätzlich die "
                    "betroffenen Mitgliedstaaten.",
        applies_to=["CRA-002a-CVE", "CROSS-INCIDENT-001"],
        recipient="Zuständiges CSIRT und ENISA über die Single Reporting "
                  "Platform",
        obligation="Frühwarnung",
        trigger={
            "event": "kenntnis_schwerer_vorfall_cra",
            "offset": {"value": 24, "unit": "hours"},
            "qualifier": None,
            "clock": "calendar",
        },
        chain_id="KETTE-CRA-014-VORFALL",
        position=1,
        valid_from="2026-09-11",
        source="CRA Art. 14",
    ),
    f(
        deadline_id="FRIST-CRA-014e-MELDUNG-VORFALL",
        produces_event="abgabe_meldung_cra",
        type="event_triggered",
        regulation="CRA",
        article="Art. 14",
        national_basis=None,
        title="Vorfallmeldung binnen 72 Stunden",
        description="Allgemeine Art des Vorfalls, eine erste Bewertung, "
                    "ergriffene Korrektur- oder "
                    "Risikominderungsmaßnahmen und Maßnahmen für "
                    "Nutzer.",
        applies_to=["CRA-002a-CVE", "CROSS-INCIDENT-001"],
        recipient="Zuständiges CSIRT und ENISA über die Single Reporting "
                  "Platform",
        obligation="Detaillierte Vorfallmeldung",
        trigger={
            "event": "kenntnis_schwerer_vorfall_cra",
            "offset": {"value": 72, "unit": "hours"},
            "qualifier": None,
            "clock": "calendar",
        },
        chain_id="KETTE-CRA-014-VORFALL",
        position=2,
        valid_from="2026-09-11",
        source="CRA Art. 14",
    ),
    f(
        deadline_id="FRIST-CRA-014f-ABSCHLUSS-VORFALL",
        type="event_triggered",
        regulation="CRA",
        article="Art. 14",
        national_basis=None,
        title="Abschlussbericht binnen eines Monats nach der 72-Stunden-Meldung",
        description="Schweregrad und Angaben zu böswilligen Akteuren. "
                    "Anders als bei der Schwachstellenkette ist der Anker "
                    "die eigene Meldung und nicht die Verfügbarkeit "
                    "einer Maßnahme.",
        applies_to=["CRA-002a-CVE", "CROSS-INCIDENT-001"],
        recipient="ENISA und zuständiges CSIRT über die Single Reporting "
                  "Platform",
        obligation="Abschlussbericht",
        trigger={
            "event": "abgabe_meldung_cra",
            "offset": {"value": 1, "unit": "months"},
            "qualifier": None,
            "clock": "calendar",
        },
        chain_id="KETTE-CRA-014-VORFALL",
        position=3,
        valid_from="2026-09-11",
        source="CRA Art. 14",
    ),
    f(
        deadline_id="FRIST-CRA-013-UNTERSTUETZUNGSZEITRAUM",
        type="event_triggered",
        regulation="CRA",
        article="Art. 13 Abs. 8",
        national_basis=None,
        title="Unterstützungszeitraum mindestens fünf Jahre",
        description="Der Hersteller legt den Unterstützungszeitraum "
                    "anhand der erwarteten Nutzung fest; er beträgt "
                    "mindestens fünf Jahre. Wird eine kürzere Nutzung "
                    "erwartet, entspricht der Zeitraum der "
                    "voraussichtlichen Nutzungsdauer. Die einzige Frist "
                    "im Modell, die nicht abläuft, sondern eine Pflicht "
                    "offen hält.",
        applies_to=["CRA-005-UPDATES", "CRA-004-TECHNISCHE-DOKU"],
        recipient=None,
        obligation="Sicherheitsupdates über den gesamten Zeitraum",
        trigger={
            "event": "inverkehrbringen",
            "offset": {"value": 5, "unit": "years"},
            "offset_kind": "minimum",
            "qualifier": None,
            "clock": "calendar",
        },
        exemption="Bei voraussichtlich kürzerer Nutzungsdauer entspricht "
                  "der Zeitraum dieser Dauer (Art. 13 Abs. 8).",
        verified=GEPRUEFT_301,
        valid_from="2027-12-11",
        source="CRA Art. 13 Abs. 8 (gesetze.legal)",
    ),
    f(
        deadline_id="FRIST-CRA-900-MELDEPFLICHTEN",
        type="statutory",
        regulation="CRA",
        article="Art. 71",
        national_basis=None,
        title="Meldepflichten des CRA anwendbar seit 11.09.2026",
        description="Seit diesem Tag laufen die Ketten aus Art. 14 und die "
                    "Meldung erfolgt über die Single Reporting Platform "
                    "der ENISA. Der zweite der drei CRA-Stichtage und "
                    "der erste, der Fristen in Stunden auslöst. Vorher, "
                    "seit dem 11.06.2026, gilt nur Kapitel IV (Art. 35 "
                    "bis 51) zu den Konformitätsbewertungsstellen.",
        verified=GEPRUEFT_301,
        applies_to=["CRA-002a-CVE", "CRA-002c-CVD"],
        date="2026-09-11",
        status_at_release="abgelaufen",
        valid_from="2024-11-20",
        source="VO (EU) 2024/2847 Art. 71 (cyber-regulierung.de)",
    ),
    f(
        deadline_id="FRIST-CRA-901-HAUPTPFLICHTEN",
        type="statutory",
        regulation="CRA",
        article="Art. 71",
        national_basis=None,
        title="Hauptpflichten des CRA anwendbar ab 11.12.2027",
        description="Ab diesem Tag greifen die Produktanforderungen aus "
                    "Anhang I vollständig, einschließlich "
                    "Konformitätsbewertung und technischer "
                    "Dokumentation.",
        applies_to=["CRA-001a-SECURITY-BY-DESIGN",
                    "CRA-001b-SECURITY-BY-DEFAULT",
                    "CRA-003-KLASSIFIZIERUNG",
                    "CRA-004-TECHNISCHE-DOKU"],
        date="2027-12-11",
        status_at_release="offen",
        valid_from="2024-11-20",
        source="VO (EU) 2024/2847 Art. 71",
    ),
]

# --- EU AI Act --------------------------------------------------------------

ITEMS += [
    f(
        deadline_id="FRIST-AIACT-073a-MELDUNG",
        type="event_triggered",
        regulation="EU AI Act",
        article="Art. 73 Abs. 2",
        national_basis=None,
        title="Meldung schwerwiegender Vorfälle binnen 15 Tagen",
        description="Die Meldung erfolgt unverzüglich, nachdem der "
                    "Anbieter den Kausalzusammenhang zwischen "
                    "KI-System und Vorfall festgestellt oder dessen "
                    "naheliegende Wahrscheinlichkeit erkannt hat, "
                    "spätestens 15 Tage nach Kenntnis des Vorfalls. "
                    "Die Schwere des Vorfalls ist bei der Bestimmung "
                    "des Meldezeitraums zu berücksichtigen.",
        applies_to=["AIACT-062-MELDUNG", "AIACT-026-BETREIBER",
                    "CROSS-INCIDENT-001"],
        recipient="Marktüberwachungsbehörden des Mitgliedstaats, in dem "
                  "der Vorfall stattgefunden hat",
        obligation="Vorfallmeldung",
        trigger={
            "event": "feststellung_kausalzusammenhang",
            "offset": {"value": 15, "unit": "days"},
            "qualifier": "unverzüglich",
            "clock": "calendar",
            "cap": {
                "event": "kenntnis_schwerer_ki_vorfall",
                "offset": {"value": 15, "unit": "days"},
            },
        },
        chain_id="KETTE-AIACT-073",
        position=1,
        exemption="Für Hochrisiko-KI-Systeme, die Sicherheitsbauteile von "
                  "Medizinprodukten sind oder selbst solche Produkte "
                  "darstellen, gilt nach Art. 73 Abs. 10 ein abweichender "
                  "Adressat.",
        valid_from="2026-08-02",
        source="VO (EU) 2024/1689 Art. 73 Abs. 2 (activemind.legal)",
    ),
    f(
        deadline_id="FRIST-AIACT-073b-MELDUNG-VERSTOSS",
        type="event_triggered",
        regulation="EU AI Act",
        article="Art. 73 Abs. 3",
        national_basis=None,
        title="Meldung binnen zwei Tagen bei weitverbreitetem Verstoß",
        description="Bei einem weitverbreiteten Verstoß oder einem "
                    "schwerwiegenden Vorfall nach Art. 3 Nr. 49 Buchst. b "
                    "ist unverzüglich, spätestens zwei Tage nach "
                    "Kenntnis zu melden. Die 15-Tage-Frist gilt hier "
                    "nicht. Die kürzeste Frist des AI Act.",
        applies_to=["AIACT-062-MELDUNG", "CROSS-INCIDENT-001"],
        recipient="Marktüberwachungsbehörden des Mitgliedstaats, in dem "
                  "der Vorfall stattgefunden hat",
        obligation="Vorfallmeldung",
        trigger={
            "event": "kenntnis_schwerer_ki_vorfall",
            "offset": {"value": 2, "unit": "days"},
            "qualifier": "unverzüglich",
            "clock": "calendar",
        },
        chain_id="KETTE-AIACT-073",
        position=2,
        alternative_to="FRIST-AIACT-073a-MELDUNG",
        valid_from="2026-08-02",
        source="VO (EU) 2024/1689 Art. 73 Abs. 3",
    ),
    f(
        deadline_id="FRIST-AIACT-073c-MELDUNG-TODESFALL",
        type="event_triggered",
        regulation="EU AI Act",
        article="Art. 73 Abs. 4",
        national_basis=None,
        title="Meldung binnen zehn Tagen beim Tod einer Person",
        description="Beim Tod einer Person ist unverzüglich nach "
                    "Feststellung oder begründeter Vermutung eines "
                    "Kausalzusammenhangs mit dem Hochrisiko-KI-System zu "
                    "melden, spätestens zehn Tage nach Kenntnis des "
                    "Vorfalls.",
        applies_to=["AIACT-062-MELDUNG", "AIACT-014-OVERSIGHT",
                    "CROSS-INCIDENT-001"],
        recipient="Marktüberwachungsbehörden des Mitgliedstaats, in dem "
                  "der Vorfall stattgefunden hat",
        obligation="Vorfallmeldung",
        trigger={
            "event": "kenntnis_schwerer_ki_vorfall",
            "offset": {"value": 10, "unit": "days"},
            "qualifier": "unverzüglich",
            "clock": "calendar",
        },
        chain_id="KETTE-AIACT-073",
        position=3,
        alternative_to="FRIST-AIACT-073a-MELDUNG",
        valid_from="2026-08-02",
        source="VO (EU) 2024/1689 Art. 73 Abs. 4",
    ),
    f(
        deadline_id="FRIST-AIACT-900-HOCHRISIKO-ANHANG3",
        type="statutory",
        regulation="EU AI Act",
        article="Art. 113 (geändert durch VO (EU) 2026/1744)",
        national_basis=None,
        title="Hochrisiko-Pflichten Anhang III ab 02.12.2027",
        description="Stichtag für Hochrisiko-Systeme nach Anhang III in "
                    "der Staffelung der AI-Omnibus-Verordnung. Das "
                    "Beispiel für die Kopplung an das Regulatory Change "
                    "Management: Der Change-Eintrag verschiebt diese "
                    "Frist, statt ihr zu widersprechen.",
        applies_to=["AIACT-002-KLASSIFIZIERUNG", "AIACT-026-BETREIBER",
                    "AIACT-900-OMNIBUS-FRIST"],
        date="2027-12-02",
        previous_date="2026-08-02",
        change_ref="REG-CHANGE-2026-001",
        status_at_release="offen",
        valid_from="2026-07-27",
        source="VO (EU) 2026/1744; Kanonstand siehe "
               "regulatory_change_management REG-CHANGE-2026-001",
    ),
    f(
        deadline_id="FRIST-AIACT-901-HOCHRISIKO-ANHANG1",
        type="statutory",
        regulation="EU AI Act",
        article="Art. 113 (geändert durch VO (EU) 2026/1744)",
        national_basis=None,
        title="Hochrisiko-Pflichten Anhang I ab 02.08.2028",
        description="Stichtag für Hochrisiko-Systeme nach Anhang I, also "
                    "Sicherheitsbauteile in Produkten, die bereits einer "
                    "Konformitätsbewertung unterliegen.",
        applies_to=["AIACT-002-KLASSIFIZIERUNG",
                    "AIACT-900-OMNIBUS-FRIST"],
        date="2028-08-02",
        previous_date="2027-08-02",
        change_ref="REG-CHANGE-2026-001",
        status_at_release="offen",
        valid_from="2026-07-27",
        source="VO (EU) 2026/1744; Kanonstand siehe "
               "regulatory_change_management REG-CHANGE-2026-001",
    ),
]

# --- DSGVO ------------------------------------------------------------------

ITEMS += [
    f(
        deadline_id="FRIST-DSGVO-033-AUFSICHTSBEHOERDE",
        type="event_triggered",
        regulation="DSGVO",
        article="Art. 33 Abs. 1",
        national_basis="§ 65 BDSG (Behörden)",
        title="Meldung an die Aufsichtsbehörde binnen 72 Stunden",
        description="Unverzüglich und möglichst binnen 72 Stunden nach "
                    "Bekanntwerden. Erfolgt die Meldung später, ist die "
                    "Verzögerung zu begründen. Die älteste der hier "
                    "geführten Meldefristen und das Muster, dem NIS-2, "
                    "DORA und CRA folgen.",
        applies_to=["DSGVO-033-MELDEPFLICHT", "DSGVO-032-SICHERHEIT"],
        recipient="Zuständige Datenschutzaufsichtsbehörde",
        obligation="Meldung nach Art. 33 Abs. 3",
        trigger={
            "event": "bekanntwerden_datenschutzverletzung",
            "offset": {"value": 72, "unit": "hours"},
            "qualifier": "unverzüglich",
            "clock": "calendar",
        },
        chain_id="KETTE-DSGVO-033",
        position=1,
        exemption="Keine Meldung, wenn die Verletzung voraussichtlich nicht "
                  "zu einem Risiko für die Rechte und Freiheiten "
                  "natürlicher Personen führt (Art. 33 Abs. 1 S. 1).",
        valid_from="2018-05-25",
        source="VO (EU) 2016/679 Art. 33 Abs. 1",
    ),
    f(
        deadline_id="FRIST-DSGVO-034-BENACHRICHTIGUNG",
        type="event_triggered",
        regulation="DSGVO",
        article="Art. 34 Abs. 1",
        national_basis=None,
        title="Benachrichtigung der betroffenen Personen unverzüglich",
        description="Bei voraussichtlich hohem Risiko für die Rechte und "
                    "Freiheiten natürlicher Personen. Die Vorschrift "
                    "nennt keine Stundenzahl. Eine Frist ohne Zahl ist "
                    "keine weiche Frist: Sie läuft ab der Feststellung "
                    "des hohen Risikos und ist im Streitfall schwerer zu "
                    "verteidigen als eine gezählte.",
        applies_to=["DSGVO-033-MELDEPFLICHT", "DSGVO-013-INFORMATIONSPFLICHT"],
        recipient="Betroffene Personen",
        obligation="Benachrichtigung nach Art. 34 Abs. 2",
        trigger={
            "event": "feststellung_hohes_risiko",
            "offset": None,
            "qualifier": "unverzüglich",
            "clock": "calendar",
        },
        chain_id="KETTE-DSGVO-033",
        position=2,
        exemption="Entfällt unter den Voraussetzungen des Art. 34 Abs. 3, "
                  "etwa bei wirksamer Verschlüsselung der betroffenen "
                  "Daten.",
        valid_from="2018-05-25",
        source="VO (EU) 2016/679 Art. 34 Abs. 1 und 3",
    ),
    f(
        deadline_id="FRIST-DSGVO-012-BETROFFENENANTRAG",
        type="event_triggered",
        regulation="DSGVO",
        article="Art. 12 Abs. 3",
        national_basis=None,
        title="Antwort auf Betroffenenantrag binnen eines Monats",
        description="Unverzüglich, in jedem Fall binnen eines Monats nach "
                    "Eingang des Antrags. Die Frist ist um weitere zwei "
                    "Monate verlängerbar, wenn dies unter "
                    "Berücksichtigung der Komplexität und der Anzahl "
                    "der Anträge erforderlich ist; die Verlängerung ist "
                    "dem Antragsteller binnen eines Monats mitzuteilen. "
                    "Die einzige Frist im Modell, die keinen Vorfall "
                    "voraussetzt.",
        applies_to=["DSGVO-015-BETROFFENENRECHTE",
                    "DSGVO-013-INFORMATIONSPFLICHT"],
        recipient="Betroffene Person",
        obligation="Auskunft oder begründete Ablehnung",
        trigger={
            "event": "eingang_betroffenenantrag",
            "offset": {"value": 1, "unit": "months"},
            "qualifier": "unverzüglich",
            "clock": "calendar",
            "extension": {
                "offset": {"value": 2, "unit": "months"},
                "condition": "Komplexität oder Anzahl der Anträge",
                "notice_within": {"value": 1, "unit": "months"},
            },
        },
        valid_from="2018-05-25",
        source="VO (EU) 2016/679 Art. 12 Abs. 3",
    ),
]


# ---------------------------------------------------------------------------
# Block zusammensetzen
# ---------------------------------------------------------------------------

NOTE = (
    "Fristen sind in BAM Core eigenständige Objekte, nicht Felder an "
    "Anforderungen. Der Grund ist der Typ `event_triggered`: Eine "
    "Meldefrist hat kein Datum, sondern einen Startpunkt und eine Dauer. "
    "Sie lässt sich daher nicht als Termin an einer Anforderung "
    "hinterlegen, sondern nur als Ablauf abbilden. Der Ereigniskatalog "
    "unter `events` benennt die Startpunkte, `chains` die Reihenfolge, "
    "`items` die einzelnen Fristen."
)

TYPE_NOTE = {
    "statutory": "Fester Stichtag aus dem Rechtsakt. Feld `date`.",
    "recurring": "Wiederkehrende Pflicht. Feld `interval` mit Anker; "
                 "`first_due`, wo der erste Termin nicht im Rechtsakt "
                 "steht.",
    "event_triggered": "Startet mit einem Ereignis, nicht mit einem Datum. "
                       "Feld `trigger` mit `event`, `offset` und "
                       "optionaler `cap` für eine zweite, gleichzeitig "
                       "laufende Obergrenze.",
    "derived": "Selbst gesetztes Zieldatum. Im Kanon bewusst leer: Ein "
               "Zieldatum ist Zustand einer Organisation, nicht Inhalt "
               "des Modells. Es gehört in das Zustandsformat (2.2). Der "
               "Typ ist hier dokumentiert, damit das Zustandsformat "
               "darauf verweisen kann.",
}

KANON_NOTE = (
    "Was hier nicht steht: Restlaufzeiten, Zieldaten, Verantwortliche und "
    "Erledigungsstatus. Diese Angaben beschreiben eine Organisation, "
    "nicht den Rechtsakt, und gehören in das Zustandsformat. Der Kanon "
    "nennt die Frist, nicht ihren Stand."
)

CROSS_NOTE = (
    "Ein Vorfall kann mehrere Ketten gleichzeitig starten. Jede läuft mit "
    "eigenem Adressaten und eigener Frist; die kürzeste bestimmt, womit zu "
    "beginnen ist. Beispiel Hersteller: Ist eine wichtige Einrichtung "
    "zugleich Hersteller eines Produkts mit digitalen Elementen und sind "
    "personenbezogene Daten betroffen, können KETTE-NIS2-023 (24 Stunden), "
    "KETTE-CRA-014-VORFALL (24 Stunden) und KETTE-DSGVO-033 (72 Stunden) "
    "nebeneinander laufen. Beispiel Finanzunternehmen: Hier laufen "
    "KETTE-DORA-019 (4 Stunden ab Einstufung, höchstens 24 Stunden ab "
    "Kenntnis) und bei betroffenen personenbezogenen Daten KETTE-DSGVO-033 "
    "(72 Stunden). KETTE-NIS2-023 läuft nicht, weil § 28 Abs. 6 Nr. 1 BSIG "
    "Finanzunternehmen von § 32 BSIG ausnimmt. CROSS-INCIDENT-001 bündelt "
    "die Ketten aus NIS-2, DORA, CRA und EU AI Act; die Meldung nach DSGVO "
    "führt DSGVO-033-MELDEPFLICHT."
)


def build_block():
    return {
        "_note": NOTE,
        "_type_note": TYPE_NOTE,
        "_kanon_note": KANON_NOTE,
        "_cross_note": CROSS_NOTE,
        "schema_version": "1.0",
        "last_update": STAND,
        "events": EVENTS,
        "chains": CHAINS,
        "items": ITEMS,
    }


# ---------------------------------------------------------------------------
# Selbstprüfung
# ---------------------------------------------------------------------------

def check(db, block):
    errs = []
    bam_ids = {o["bam_id"] for o in db["objects"]}
    regs = set(db["regulations"])
    ids = [d["deadline_id"] for d in block["items"]]

    # eindeutige IDs
    for i in set(ids):
        if ids.count(i) != 1:
            errs.append(f"deadline_id doppelt: {i}")

    # ID-Muster
    for d in block["items"]:
        if not d["deadline_id"].startswith("FRIST-"):
            errs.append(f"ID ohne Präfix FRIST-: {d['deadline_id']}")
        parts = d["deadline_id"].split("-")
        if len(parts) < 4:
            errs.append(f"ID zu kurz: {d['deadline_id']}")

    valid_types = set(TYPE_NOTE)
    chain_ids = {c["chain_id"] for c in block["chains"]}

    for d in block["items"]:
        did = d["deadline_id"]
        if d["type"] not in valid_types:
            errs.append(f"{did}: unbekannter Typ {d['type']}")
        if d["regulation"] not in regs:
            errs.append(f"{did}: unbekannte Regulierung {d['regulation']}")
        if not d["applies_to"]:
            errs.append(f"{did}: applies_to leer")
        for b in d["applies_to"]:
            if b not in bam_ids:
                errs.append(f"{did}: applies_to verweist auf unbekannte "
                            f"bam_id {b}")
        if not d.get("source"):
            errs.append(f"{did}: keine Fundstelle")
        if not d.get("article") and not d.get("national_basis"):
            errs.append(f"{did}: weder article noch national_basis")

        # typabhängige Pflichtfelder
        if d["type"] == "statutory" and not d.get("date"):
            errs.append(f"{did}: statutory ohne date")
        if d["type"] == "recurring" and not d.get("interval"):
            errs.append(f"{did}: recurring ohne interval")
        if d["type"] == "event_triggered":
            t = d.get("trigger")
            if not t:
                errs.append(f"{did}: event_triggered ohne trigger")
            else:
                if t["event"] not in block["events"]:
                    errs.append(f"{did}: Ereignis {t['event']} nicht im "
                                f"Katalog")
                if t.get("offset") is None and not (
                        t.get("on_request") or t.get("qualifier")):
                    errs.append(f"{did}: kein offset und keine Begründung")
                for sub in ("cap", "extension"):
                    s = t.get(sub)
                    if s and "offset" not in s:
                        errs.append(f"{did}: {sub} ohne offset")
                cap = t.get("cap")
                if cap and cap["event"] not in block["events"]:
                    errs.append(f"{did}: cap-Ereignis {cap['event']} nicht "
                                f"im Katalog")
        # Fremdfelder bei falschem Typ
        if d["type"] != "statutory" and d.get("date"):
            errs.append(f"{did}: date bei Typ {d['type']}")
        if d["type"] != "recurring" and d.get("interval"):
            errs.append(f"{did}: interval bei Typ {d['type']}")
        if d["type"] != "event_triggered" and d.get("trigger"):
            errs.append(f"{did}: trigger bei Typ {d['type']}")

        # Ketten
        if d.get("chain_id"):
            if d["chain_id"] not in chain_ids:
                errs.append(f"{did}: unbekannte chain_id {d['chain_id']}")
            if d.get("position") is None:
                errs.append(f"{did}: chain_id ohne position")
        if d.get("position") is not None and not d.get("chain_id"):
            errs.append(f"{did}: position ohne chain_id")
        if d.get("alternative_to") and d["alternative_to"] not in ids:
            errs.append(f"{did}: alternative_to verweist ins Leere")

        # Einheiten
        for off in (d.get("trigger") or {}).get("offset"), \
                   (d.get("interval") or {}):
            if isinstance(off, dict) and off:
                u = off.get("unit")
                if u and u not in ("hours", "days", "weeks", "months", "years"):
                    errs.append(f"{did}: unbekannte Einheit {u}")

        # Kein Umlaut-Transliterat übersehen: pures ASCII erwartet
        # (der Kanon führt Umlaute, dieses Modul bewusst nicht;
        #  die Angleichung macht fix_umlaute.py)

    # Ketten vollständig und konsistent
    for c in block["chains"]:
        for n, sid in enumerate(c["steps"], 1):
            if sid not in ids:
                errs.append(f"{c['chain_id']}: Schritt {sid} existiert nicht")
                continue
            d = next(x for x in block["items"] if x["deadline_id"] == sid)
            if d.get("chain_id") != c["chain_id"]:
                errs.append(f"{sid}: chain_id widerspricht {c['chain_id']}")
            if d.get("position") != n:
                errs.append(f"{sid}: position {d.get('position')}, in der "
                            f"Kette an Stelle {n}")
        # jede Frist mit dieser chain_id muss in steps oder Alternative sein
        for d in block["items"]:
            if d.get("chain_id") == c["chain_id"] \
                    and d["deadline_id"] not in c["steps"] \
                    and not d.get("alternative_to"):
                errs.append(f"{d['deadline_id']}: chain_id gesetzt, aber "
                            f"nicht in steps und keine Alternative")

    # Anker, die von einer Frist erzeugt werden, muessen eindeutig sein
    erzeugt = {}
    for d in block["items"]:
        pe = d.get("produces_event")
        if pe:
            if pe not in block["events"]:
                errs.append(f"{d['deadline_id']}: produces_event {pe} nicht "
                            f"im Katalog")
            if pe in erzeugt:
                errs.append(f"Ereignis {pe} wird von {erzeugt[pe]} und "
                            f"{d['deadline_id']} erzeugt")
            erzeugt[pe] = d["deadline_id"]
    for d in block["items"]:
        t = d.get("trigger") or {}
        ev = t.get("event")
        if ev and ev.startswith("abgabe_") and ev not in erzeugt:
            errs.append(f"{d['deadline_id']}: Anker {ev} wird von keiner "
                        f"Frist erzeugt, die Kette ist nicht berechenbar")

    # Ereignisse ohne Verwendung
    used = set()
    for d in block["items"]:
        t = d.get("trigger") or {}
        if t.get("event"):
            used.add(t["event"])
        if t.get("cap"):
            used.add(t["cap"]["event"])
        if t.get("anchor_of"):
            used.add(t["anchor_of"])
        if d.get("produces_event"):
            used.add(d["produces_event"])
        iv = d.get("interval") or {}
        if iv.get("anchor"):
            used.add(iv["anchor"])
        fd = d.get("first_due") or {}
        nb = fd.get("not_before") or {}
        if nb.get("anchor"):
            used.add(nb["anchor"])
    for e in block["events"]:
        if e not in used:
            errs.append(f"Ereignis {e} im Katalog, aber ungenutzt")

    # change_ref muss im RCM existieren
    changes = {c["change_id"]
               for c in db["regulatory_change_management"]["tracked_initiatives"]}
    for d in block["items"]:
        if d.get("change_ref") and d["change_ref"] not in changes:
            errs.append(f"{d['deadline_id']}: change_ref "
                        f"{d['change_ref']} nicht im Change Management")

    # Jede Meldepflicht-Anforderung braucht mindestens eine Frist
    meldung = [o["bam_id"] for o in db["objects"]
               if "MELDUNG" in o["bam_id"] or "MELDEPFLICHT" in o["bam_id"]]
    covered = {b for d in block["items"] for b in d["applies_to"]}
    for m in meldung:
        if m not in covered:
            errs.append(f"Meldeobjekt {m} ohne Frist")

    return errs


def main():
    dry = "--dry-run" in sys.argv
    db = json.loads(DB.read_text(encoding="utf-8"))
    block = build_block()

    errs = check(db, block)
    if errs:
        print(f"FEHLER: {len(errs)} Befunde, es wird nicht geschrieben.\n")
        for e in errs:
            print("  -", e)
        sys.exit(1)

    types = {}
    for d in block["items"]:
        types[d["type"]] = types.get(d["type"], 0) + 1
    print(f"{len(block['items'])} Fristen, {len(block['chains'])} Ketten, "
          f"{len(block['events'])} Ereignisse")
    for t in ("statutory", "recurring", "event_triggered", "derived"):
        print(f"  {t:18s} {types.get(t, 0)}")

    if dry:
        print("\nDry-Run, nichts geschrieben.")
        return

    # Einbau: deadlines hinter regulatory_change_management.
    # Ein vorhandener Block wird ersetzt, nicht ergaenzt. Die
    # Auslassung ist wichtig: ohne sie setzt der zweite Lauf den alten
    # Block wieder ein, weil 'deadlines' in der Schluesselreihenfolge
    # nach 'regulatory_change_management' kommt.
    neu = {}
    for k, v in db.items():
        if k == "deadlines":
            continue
        neu[k] = v
        if k == "regulatory_change_management":
            neu["deadlines"] = block
    if "deadlines" not in neu:
        neu["deadlines"] = block

    # Modellversion, Schemaversion und Stand setzt dieses Skript nicht.
    # Bis 3.0 schrieb es hier 2.1 und haette einen neueren Kanon beim
    # naechsten Lauf zurueckgestuft.

    # Kopplung an das Change Management: Delta zeigt auf die Frist
    kopplung = {
        "AIACT-002-KLASSIFIZIERUNG": "FRIST-AIACT-900-HOCHRISIKO-ANHANG3",
        "AIACT-026-BETREIBER": "FRIST-AIACT-900-HOCHRISIKO-ANHANG3",
        "AIACT-900-OMNIBUS-FRIST": "FRIST-AIACT-901-HOCHRISIKO-ANHANG1",
    }
    n = 0
    for init in neu["regulatory_change_management"]["tracked_initiatives"]:
        for delta in init.get("deltas", []):
            if delta.get("change_type") == "deadline" \
                    and delta.get("bam_id") in kopplung:
                delta["deadline_ref"] = kopplung[delta["bam_id"]]
                n += 1
    neu["regulatory_change_management"]["schema_version"] = "1.1"
    print(f"\n{n} Delta-Einträge auf Fristen verwiesen")

    DB.write_text(
        json.dumps(neu, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    print(f"geschrieben: {DB}  (Modell {neu.get('version')}, "
          f"Schema {neu.get('schema_version')})")


if __name__ == "__main__":
    main()
