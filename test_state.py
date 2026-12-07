#!/usr/bin/env python3
"""
Brain-Media Audit Model (BAM) Core - test_state.py

Copyright (c) 2026 Dr. Holger Reibold / Brain-Media.de
Lizenz: GNU Affero General Public License v3.0 (AGPLv3)

Pruefung der schreibenden Zustands-API (ab 3.1).

Ohne pytest, damit die Pruefung ueberall laeuft, wo BAM selbst
laeuft:

    python3 test_state.py

Geprueft wird nicht, ob die Endpunkte antworten, sondern ob sie die
Zusagen aus dem README halten: Schema-Pruefung vor dem Schreiben,
Bezeichner gegen den Kanon, keine verlorene Aenderung bei zwei
Schreibern, eine unveraenderte Datei nach einer Ablehnung, und ein
Rueckfall auf den Browser, wenn nicht geschrieben werden kann.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

BASE = Path(__file__).parent
fehler = []


def pruefe(bedingung, text):
    print(("  ok   " if bedingung else "  FEHL ") + text)
    if not bedingung:
        fehler.append(text)


def lade_app(state_dir):
    """Flask-App mit eigenem Zustandsverzeichnis, frisch importiert."""
    for modul in ("bam_api_local", "bam_state"):
        sys.modules.pop(modul, None)
    os.environ["BAM_STATE_DIR"] = str(state_dir)
    sys.path.insert(0, str(BASE))
    import bam_api_local
    return bam_api_local.app.test_client()


def etag(antwort):
    return (antwort.headers.get("ETag") or "").strip('"')


def main():
    tmp = Path(tempfile.mkdtemp())
    try:
        c = lade_app(tmp / "state")

        print("\nAnlegen und lesen")
        r = c.post("/api/v2/state", json={"id": "pruef",
                                          "organisation": "Pruefstelle"})
        pruefe(r.status_code == 201, "Zustand wird angelegt")
        e1 = etag(r)
        pruefe(bool(e1), "Antwort traegt einen ETag")
        pruefe((tmp / "state" / "pruef.json").is_file(),
               "Datei liegt im Zustandsverzeichnis")
        r = c.post("/api/v2/state", json={"id": "pruef",
                                          "organisation": "Noch einmal"})
        pruefe(r.status_code == 409, "Zweites Anlegen wird abgelehnt")

        print("\nBewertungen")
        r = c.put("/api/v2/state/pruef/assessments/NIS2-023-MELDUNG",
                  json={"gap": "teil", "rationale": "Vorlagen fehlen."},
                  headers={"If-Match": f'"{e1}"'})
        pruefe(r.status_code == 200, "Bewertung wird gesetzt")
        e2 = etag(r)
        pruefe(e2 != e1, "ETag aendert sich mit dem Inhalt")
        hist = r.get_json()["history"]
        pruefe(hist[-1]["action"] == "assessment_set"
               and hist[-1]["to"] == "teil",
               "Historieneintrag nennt Vorgang und neuen Wert")

        r = c.put("/api/v2/state/pruef/assessments/NIS2-023-MELDUNG",
                  json={"gap": "ja"}, headers={"If-Match": f'"{e1}"'})
        pruefe(r.status_code == 409, "Veralteter ETag wird abgewiesen")

        r = c.put("/api/v2/state/pruef/assessments/NIS2-999-ERFUNDEN",
                  json={"gap": "ja"})
        pruefe(r.status_code == 422, "Bezeichner ausserhalb des Kanons "
                                     "wird abgewiesen")

        r = c.put("/api/v2/state/pruef/assessments/NIS2-023-MELDUNG",
                  json={"gap": "vielleicht"})
        pruefe(r.status_code == 422, "Unzulaessiger Wert wird abgewiesen")

        daten = c.get("/api/v2/state/pruef").get_json()
        pruefe(daten["assessments"]["NIS2-023-MELDUNG"]["gap"] == "teil",
               "Datei ist nach einer Ablehnung unveraendert")

        print("\nNachweise")
        nachweis = {
            "evidence_id": "EV-1",
            "title": "Rezertifizierung der Berechtigungen",
            "covers": ["NIS2-023-MELDUNG"],
            "uri": "webdav://ablage/rezert.pdf",
            "checksum": {"algorithm": "sha256", "value": "a" * 64},
            "valid_until": "2099-01-01",
        }
        r = c.post("/api/v2/state/pruef/evidence", json=nachweis)
        pruefe(r.status_code == 201, "Nachweis wird angelegt")
        r = c.post("/api/v2/state/pruef/evidence",
                   json={**nachweis, "covers": ["NIS2-999-ERFUNDEN"]})
        pruefe(r.status_code == 422, "covers wird gegen den Kanon geprueft")

        c.put("/api/v2/state/pruef/assessments/NIS2-023-MELDUNG",
              json={"gap": "ja", "evidence_refs": ["EV-1"]})
        r = c.get("/api/v2/state/pruef/findings?heute=2026-12-07").get_json()
        pruefe(r["ok"], "Mit gueltigem Nachweis keine Befunde")

        r = c.post("/api/v2/state/pruef/evidence/EV-1/withdraw",
                   json={"note": "Lauf wiederholt"})
        pruefe(r.status_code == 200, "Nachweis wird zurueckgezogen")
        r = c.get("/api/v2/state/pruef/findings?heute=2026-12-07").get_json()
        pruefe(any("Selbstauskunft" in f for f in r["findings"]),
               "Nach dem Rueckzug ist die Bewertung eine Selbstauskunft")

        print("\nAlle Bewertungen auf einmal")
        r = c.put("/api/v2/state/pruef/assessments",
                  json={"assessments": {"NIS2-020-GOVERNANCE": {"gap": "ja"},
                                        "NIS2-021b-IR": {"gap": "nein"}}})
        pruefe(r.status_code == 200, "Sammelspeichern geht durch")
        d = r.get_json()
        neue = [h for h in d["history"][-3:] if h["action"] in
                ("assessment_set", "assessment_cleared")]
        pruefe(len(neue) == 3,
               "Je geaenderter Bewertung ein Eintrag, auch beim Entfernen")

        print("\nBerichtigung")
        r = c.post("/api/v2/state/pruef/corrections", json={"corrects": 1})
        pruefe(r.status_code == 400, "Berichtigung ohne Begruendung "
                                     "wird abgewiesen")
        r = c.post("/api/v2/state/pruef/corrections",
                   json={"corrects": 1, "note": "Falscher Lauf zugrunde "
                                                "gelegt."})
        pruefe(r.status_code == 201, "Berichtigung mit Begruendung geht durch")
        r = c.post("/api/v2/state/pruef/corrections",
                   json={"corrects": 9999, "note": "Gibt es nicht."})
        pruefe(r.status_code == 404, "Berichtigung ins Leere wird abgewiesen")

        print("\nBezeichner")
        for boese in ["../../etc/passwd", "a%2Fb", "GROSS"]:
            r = c.get(f"/api/v2/state/{boese}")
            pruefe(r.status_code in (400, 404),
                   f"Bezeichner {boese!r} wird nicht angenommen")

        print("\nZwei Schreiber, keine verlorene Aenderung")
        skript = BASE / "bam_state.py"
        code = (
            "import sys; sys.path.insert(0, %r)\n"
            "import bam_state as S\n"
            "st = S.Zustandsspeicher(%r)\n"
            "for i in range(40):\n"
            "    bid = 'NIS2-%%s-TEST' %% (sys.argv[1] + str(i).zfill(3))\n"
            "    st.aendere('p', (lambda b: (lambda z: "
            "(z.setdefault('assessments', {}).__setitem__(b, {'gap': 'offen'})"
            " or z, S.eintrag('assessment_set', b))))(bid))\n"
        ) % (str(BASE), str(tmp / "state"))
        (tmp / "schreiber.py").write_text(code, encoding="utf-8")
        sys.path.insert(0, str(BASE))
        import bam_state
        bam_state.Zustandsspeicher(tmp / "state").neu(
            "p", "Parallel", {"model_version": "3.0"})
        ps = [subprocess.Popen([sys.executable, "-I", str(tmp / "schreiber.py"), p])
              for p in ("a", "b", "c")]
        for p in ps:
            p.wait()
        d, _ = bam_state.Zustandsspeicher(tmp / "state").lies("p")
        pruefe(len(d["assessments"]) == 120,
               f"120 Schreibzugriffe aus drei Prozessen "
               f"(gezaehlt: {len(d['assessments'])})")
        pruefe(len(d["history"]) == 121, "Historie ist vollstaendig")

        print("\nOhne beschreibbares Verzeichnis")
        datei = tmp / "keinordner"
        datei.write_text("x", encoding="utf-8")
        c2 = lade_app(datei / "state")
        pruefe(c2.get("/api/v2/objects").status_code == 200,
               "Lesende Endpunkte antworten weiter")
        pruefe(c2.get("/api/v2/state").get_json()["writable"] is False,
               "Die API sagt, dass nicht geschrieben werden kann")
        r = c2.post("/api/v2/state", json={"id": "x", "organisation": "Y"})
        pruefe(r.status_code == 503, "Schreibversuch endet mit 503")
        pruefe(c2.get("/").status_code == 200, "Dashboard laedt trotzdem")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print()
    if fehler:
        print(f"FEHLGESCHLAGEN: {len(fehler)} von den Zusagen nicht gehalten")
        for f in fehler:
            print("  -", f)
        return 1
    print("Zustands-API: alle Zusagen gehalten")
    return 0


if __name__ == "__main__":
    sys.exit(main())
