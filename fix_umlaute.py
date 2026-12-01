#!/usr/bin/env python3
"""
Brain-Media Audit Model (BAM) Core - fix_umlaute.py

Copyright (c) 2026 Dr. Holger Reibold / Brain-Media.de
Lizenz: GNU Affero General Public License v3.0 (AGPLv3)

Ersetzt in den Textfeldern von bam_database.json die ASCII-Umschrift
von Umlauten durch die Umlaute selbst: "Verarbeitungstaetigkeiten"
wird "Verarbeitungstaetigkeiten" -> "Verarbeitungstätigkeiten",
"regelmaessig" wird "regelmäßig".

Warum ein eigenes Skript und kein Suchen und Ersetzen: Die Folgen ae,
oe, ue und ss stehen im Deutschen sehr oft voellig zu Recht dort.
"Prozess", "Asset", "neue", "Steuerung", "aktuell", "dass", "Klasse"
und "Voraussetzung" duerfen nicht angefasst werden. Ein blindes
Ersetzen erzeugt "Prozeß", "Aßet" und "neü".

Das Skript arbeitet deshalb so:

  1. SCHUTZ enthaelt Wortbestandteile, die niemals veraendert werden.
     Sie werden vor dem Ersetzen maskiert und danach zurueckgeholt.
  2. SZ enthaelt die wenigen Stellen, an denen ss fuer ss steht.
     Alles andere bleibt ss.
  3. Erst danach werden ae, oe und ue ersetzt.
  4. Jede Aenderung wird aufgelistet, damit sie pruefbar ist.

Aufruf:
    python3 fix_umlaute.py --db bam_database.json [--out DATEI]
    python3 fix_umlaute.py --db bam_database.json --pruefen

Ohne --out wird die Datei an Ort und Stelle geschrieben. --pruefen
zeigt nur, was sich aendern wuerde.
"""

import argparse
import json
import re
import sys
from pathlib import Path

# ── 1. Wortbestandteile, in denen ae/oe/ue/ss korrekt sind ───────────
# Wird vor dem Ersetzen maskiert. Reihenfolge egal, laengere Treffer
# gewinnen (siehe _schuetzen).
SCHUTZ = [
    # ss ist hier richtig
    "Prozess", "prozess", "Abschluss", "abschluss", "Beschluss",
    "Assessment", "assessment", "Asset", "asset", "Access", "across",
    "Business", "progress", "Nessus", "dass", "muss", "müssen",
    "Klasse", "klasse", "Klassifizier", "klassifizier", "Interesse",
    "Ressource", "Ergebnis", "ergebnis", "Erfass", "erfass", "erfasst",
    "Quelle", "quelle", "Voraussetzung", "voraussetzung", "Aussage",
    "Anpassung", "anpassung", "angepasst", "anpassen", "umfasst",
    "Massenverarbeitung", "Missbrauch", "missbrauch", "Passwort",
    "lassen", "messen", "messbar", "fokussiert", "geschlossen",
    "Szenarien", "szenarien", "Sicherheitssystem",
    "sicherheit", "Sicherheit", "Betriebssystem", "Informationssystem",
    "Beweissicherung", "Zugangssperrung", "Jahresschulung",
    "Konsequenz", "konsequenz", "Verkabelung",
    # ue ist hier richtig
    "neue", "Neue", "neuen", "Neues", "neues", "aktuell", "Aktuell",
    "steuer", "Steuer", "manuell", "Manuell", "punktuell",
    "ausbauen", "bauen", "Ereignis", "ereignis", "eventuell",
    "dauer", "Dauer", "Quell", "quell", "Erneuerung", "erneuer",
    "Vertrauen", "vertrauen", "Zeitdauer", "genue",
    # ae ist hier richtig
    "Awareness", "awareness", "angemessen", "Angemessen",
    # oe an Fugen zusammengesetzter Woerter: das o gehoert zum ersten
    # Teil, das e zum zweiten. "Risiko" + "einschaetzung".
    "Risiko", "risiko", "Audio", "Makro", "Krypto", "Video",
    "Koeffizient",
]

# ── Tippfehler in den Quelldaten, unabhaengig von der Umschrift ──────
TYPOS = {
    "gepruefr": "geprueft",
}

# ── 2. Die wenigen Stellen, an denen ss fuer ss steht ────────────────
SZ = {
    "Bussgeld": "Bußgeld", "bussgeld": "bußgeld",
    "bebussten": "bebußten",
    "Massnahme": "Maßnahme", "massnahme": "maßnahme",
    "Massstab": "Maßstab", "massstab": "maßstab",
    "ausmass": "ausmaß", "Ausmass": "Ausmaß",
    "Verstoss": "Verstoß", "verstoss": "verstoß",
    "Verstoesse": "Verstöße", "verstoesse": "verstöße",
    "abschliessen": "abschließen", "schliessen": "schließen",
    "ausserhalb": "außerhalb", "Ausserhalb": "Außerhalb",
    "groesse": "größe", "Groesse": "Größe",
    "gross": "groß", "Gross": "Groß",
    "maessig": "mäßig", "Maessig": "Mäßig",
    "gemaess": "gemäß", "Gemaess": "Gemäß",
}

_MASKE = "\x00{}\x00"


def _schuetzen(text):
    """Ersetzt geschuetzte Wortbestandteile durch Platzhalter."""
    ersetzt = []
    for i, wort in enumerate(sorted(SCHUTZ, key=len, reverse=True)):
        if wort in text:
            text = text.replace(wort, _MASKE.format(i))
            ersetzt.append((i, wort))
    return text, ersetzt


def _zuruecksetzen(text, ersetzt):
    for i, wort in ersetzt:
        text = text.replace(_MASKE.format(i), wort)
    return text


def korrigiere(text):
    for falsch, richtig in TYPOS.items():
        if falsch in text:
            text = text.replace(falsch, richtig)
    if not re.search(r"ae|oe|ue|ss", text):
        return text
    geschuetzt, marken = _schuetzen(text)
    # ss zuerst, solange die Umschrift noch vollstaendig ist
    for falsch, richtig in sorted(SZ.items(), key=lambda x: -len(x[0])):
        geschuetzt = geschuetzt.replace(falsch, richtig)
    geschuetzt = (geschuetzt
                  .replace("ae", "ä").replace("Ae", "Ä")
                  .replace("oe", "ö").replace("Oe", "Ö")
                  .replace("ue", "ü").replace("Ue", "Ü"))
    return _zuruecksetzen(geschuetzt, marken)


def begehe(obj, pfad, aenderungen):
    """Laeuft rekursiv durch die Struktur und korrigiert jeden String."""
    if isinstance(obj, dict):
        return {k: begehe(v, f"{pfad}/{k}", aenderungen) for k, v in obj.items()}
    if isinstance(obj, list):
        return [begehe(v, f"{pfad}[{i}]", aenderungen)
                for i, v in enumerate(obj)]
    if isinstance(obj, str):
        neu = korrigiere(obj)
        if neu != obj:
            aenderungen.append((pfad, obj, neu))
        return neu
    return obj


# Selbstpruefung des Ergebnisses. Gesucht sind genau die Formen, die
# beim falschen Ersetzen entstehen, nicht alle Vokalfolgen:
#
#   [aou]ü   "Speicherdauer" -> "Speicherdaür". Das ue gehoert zu
#            "Dauer". Nicht erfasst ist eü, denn "geuebt" -> "geübt"
#            ist richtig.
#   ö[aeiou] "Risikoeinschaetzung" -> "Risiköinschaetzung". Das o
#            gehoert zu "Risiko", das e zu "einschaetzung".
#   q ohne u "Quellcode" -> "Qüllcode".
#
# Richtige Formen wie "haeufig" -> "häufig", "versaeumt" -> "versäumt"
# oder "europaeisch" -> "europäisch" bleiben damit unbeanstandet; aeu
# und aei sind im Deutschen gaengig.
VERDACHT = re.compile(r"[aouAOU]ü|ö[aeiouAEIOU]|[qQ](?![uU])")


def pruefe_ergebnis(wort):
    return bool(VERDACHT.search(wort))


def zeige(alt, neu):
    """Nur die geaenderten Woerter, nicht der ganze Satz."""
    paare = []
    for a, b in zip(re.findall(r"[\wÄÖÜäöüß]+", alt),
                    re.findall(r"[\wÄÖÜäöüß]+", neu)):
        if a != b:
            paare.append(f"{a} -> {b}")
    return ", ".join(dict.fromkeys(paare))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default="bam_database.json")
    ap.add_argument("--out")
    ap.add_argument("--pruefen", action="store_true",
                    help="nur anzeigen, nichts schreiben")
    args = ap.parse_args()

    pfad = Path(args.db)
    if not pfad.exists():
        print(f"Nicht gefunden: {pfad}")
        return 1
    db = json.loads(pfad.read_text(encoding="utf-8"))

    aenderungen = []
    neu = begehe(db, "", aenderungen)

    woerter = {}
    for _, alt, nn in aenderungen:
        for paar in zeige(alt, nn).split(", "):
            if paar:
                woerter[paar] = woerter.get(paar, 0) + 1

    print(f"BAM Core, Umlaute in {pfad}")
    print(f"  {len(aenderungen)} Textstellen betroffen, "
          f"{len(woerter)} verschiedene Woerter")
    print()
    for paar, anzahl in sorted(woerter.items(), key=lambda x: (-x[1], x[0])):
        print(f"  {anzahl:3d}  {paar}")

    # Selbstpruefung: entstandene Woerter, die so nicht aussehen duerfen
    schlecht = sorted({paar for paar in woerter
                       if pruefe_ergebnis(paar.split(" -> ")[1])})
    if schlecht:
        print()
        print(f"  ABBRUCH: {len(schlecht)} Ersetzungen ergeben ein Wort, das "
              f"so nicht aussehen kann.")
        print("  Ergaenzen Sie die betroffenen Wortteile in SCHUTZ oder SZ.")
        for s in schlecht:
            print(f"    {s}")
        return 1

    if args.pruefen:
        print("\n  --pruefen: nichts geschrieben.")
        return 0

    ziel = Path(args.out) if args.out else pfad
    ziel.write_text(json.dumps(neu, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")
    print(f"\n  Geschrieben: {ziel}")
    print("  Danach validate_db.py laufen lassen.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
