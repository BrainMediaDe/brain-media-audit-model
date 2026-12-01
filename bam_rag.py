"""
Brain-Media Audit Model (BAM) Core - bam_rag.py

Copyright (c) 2026 Dr. Holger Reibold / Brain-Media.de
https://brain-media.de

Dieses Programm ist freie Software: Sie können es unter den
Bedingungen der GNU Affero General Public License, wie von der
Free Software Foundation veroeffentlicht, weitergeben und/oder
modifizieren, entweder gemaess Version 3 der Lizenz oder (nach
Ihrer Option) jeder spaeteren Version. Siehe LICENSE-Datei.

Teil von "Brain-Media Audit Model (BAM) Core"
https://github.com/BrainMediaDe/brain-media-audit-model
"""

import json
import sys
from openai import OpenAI

# ── Konfiguration ──────────────────────────────────────────────────
LM_STUDIO_URL = "http://localhost:1234/v1"
BAM_JSON_PATH = "bam_database.json"
MAX_OBJECTS   = 8   # wie viele BAM-Objekte als Kontext mitgegeben werden

# ── Verbindung zu LM Studio ────────────────────────────────────────
client = OpenAI(base_url=LM_STUDIO_URL, api_key="lm-studio")

# ── BAM-Datenbank laden ────────────────────────────────────────────
def load_bam(path=BAM_JSON_PATH):
    """Liefert die Objekte und, ab Modellversion 2.1, den Fristenblock.

    Die Fristen kommen getrennt zurueck, weil sie eigenstaendige
    Objekte sind und keine Felder der Anforderungen. Ohne sie wuerde
    das Modell auf die Frage "wann muss ich melden" aus dem Umfeld
    antworten statt aus dem Kanon, und das verstoesst gegen die Regel
    "Keine Erfindungen" im System-Prompt.
    """
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return data.get("objects", []), data.get("deadlines", {})

# ── Relevante BAM-Objekte suchen ───────────────────────────────────
def find_relevant(query: str, objects: list, max_n: int = MAX_OBJECTS) -> list:
    """
    Einfache Keyword-Suche – findet BAM-Objekte die zur Frage passen.
    Für produktiven Einsatz: durch Embeddings ersetzen.
    """
    query_lower = query.lower()
    keywords = [w for w in query_lower.split() if len(w) > 3]

    scored = []
    for obj in objects:
        score = 0
        searchable = json.dumps(obj, ensure_ascii=False).lower()
        for kw in keywords:
            if kw in searchable:
                score += 1
        # Boost für direkte Regulierungserwähnungen
        for reg in ["nis-2", "nis2", "dora", "cra", "eu ai act", "iso 27001"]:
            if reg in query_lower and reg.replace("-","") in searchable:
                score += 3
        if score > 0:
            scored.append((score, obj))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [obj for _, obj in scored[:max_n]]

# ── Fristen suchen ────────────────────────────────────────────────
MAX_DEADLINES = 10

ZEITWORTE = ("frist", "wann", "melde", "stunde", "tag", "zeitpunkt",
             "stichtag", "wie oft", "turnus", "zyklus", "spaetestens",
             "spätestens", "binnen", "lange")

# Woerter, die laenger als drei Zeichen sind und trotzdem nichts
# unterscheiden. Ohne diese Liste traegt "eine" in "Was ist eine DSFA"
# mehr zum Ergebnis bei als "DSFA".
STOPWORTE = {
    "aber", "auch", "beim", "dabei", "damit", "dann", "dass", "dein",
    "deine", "dem", "den", "denn", "der", "des", "die", "dies", "diese",
    "durch", "eine", "einem", "einen", "einer", "eines", "etwa", "fuer",
    "für", "habe", "haben", "hier", "ich", "ihre", "ist", "jede", "jeden",
    "kann", "koennen", "können", "mehr", "mich", "muss", "muessen",
    "müssen", "nach", "nicht", "noch", "oder", "sein", "sich", "sind",
    "soll", "sollen", "über", "und", "unser", "viel", "vom", "von",
    "warum", "was", "welche", "welchem", "welchen", "welcher", "wenn",
    "werden", "wird", "wie", "wir", "wurde",
}


def _stichworte(frage: str) -> list:
    """Stichworte der Frage, auf einen groben Stamm gekuerzt.

    Gekuerzt wird, weil die Suche auf Teilzeichenketten arbeitet und
    deutsche Flexion sonst daneben greift: "registrieren" steckt nicht
    in "Registrierung", "regist" in beidem. Das ist kein Stemmer,
    sondern die billigste Naeherung, die den Fehler behebt.
    """
    roh = [w.strip(".,;:!?()\"'") for w in frage.lower().split()]
    out = []
    for w in roh:
        if len(w) <= 3 or w in STOPWORTE:
            continue
        out.append(w[:6] if len(w) > 6 else w)
    return out


def _punkte(d: dict, stichworte: list, zeitfrage: bool) -> int:
    text = json.dumps(d, ensure_ascii=False).lower()
    p = sum(1 for kw in stichworte if kw in text)
    # Der Zeitbonus gilt nur fuer Fristen, die ohnehin zur Frage
    # passen. Pauschal vergeben wuerde er alle gleich anheben und
    # damit gar nichts unterscheiden.
    if p and zeitfrage:
        p += 2
    return p


def find_deadlines(question: str, objects: list, block: dict,
                   max_n: int = MAX_DEADLINES) -> list:
    """Fristen zur Frage und zu den gefundenen Anforderungen.

    Zwei Wege, weil beide allein zu wenig finden. Ueber `applies_to`
    kommen die Fristen zu den Objekten, die die Stichwortsuche
    gefunden hat. Direkt durchsucht werden die Fristen zusaetzlich,
    weil eine Frage nach einer Frist oft gar kein Objekt trifft: Auf
    "wann muss ich melden" passt der Text der Frist, nicht der Text
    der Anforderung.

    Ausgewaehlt wird nicht nach einzelnen Fristen, sondern nach
    Einheiten: eine Meldekette ganz oder gar nicht, eine freistehende
    Frist fuer sich. Eine halbe Kette im Kontext ist schlimmer als
    keine, weil das Modell dann die Frist nennt, die es sieht, und die
    kuerzere verschweigt.
    """
    items = (block or {}).get("items") or []
    if not items:
        return []

    frage = question.lower()
    stichworte = _stichworte(frage)
    zeitfrage = any(w in frage for w in ZEITWORTE)
    ids = {o.get("bam_id") for o in objects}

    # Bei einer Zeitfrage sind Fristen das Gesuchte, sonst nur
    # Beiwerk. Deshalb zwei Schwellen. Ohne die zweite kaeme bei
    # "wie verschluessele ich Daten" die halbe Fristentabelle mit,
    # weil fast jedes Objekt ueber CROSS-INCIDENT-001 an einer
    # Meldekette haengt.
    schwelle = 1 if zeitfrage else 2
    if not zeitfrage:
        max_n = min(max_n, 5)

    punkte = {}
    for d in items:
        p = _punkte(d, stichworte, zeitfrage)
        if ids & set(d.get("applies_to") or []):
            p += 2 if zeitfrage else 1
        if p >= schwelle:
            punkte[d["deadline_id"]] = p
    if not punkte:
        return []

    nach_id = {d["deadline_id"]: d for d in items}
    in_kette = set()
    einheiten = []   # (punkte, [deadline_ids in Reihenfolge])

    for c in (block.get("chains") or []):
        schritte = list(c.get("steps") or [])
        # Alternativen gehoeren an die Stelle, die sie ersetzen
        for d in items:
            ziel = d.get("alternative_to")
            if ziel in schritte and d["deadline_id"] not in schritte:
                schritte.insert(schritte.index(ziel) + 1, d["deadline_id"])
        in_kette.update(schritte)
        wert = max((punkte.get(s, 0) for s in schritte), default=0)
        if wert:
            einheiten.append((wert, [s for s in schritte if s in nach_id]))

    for did, wert in punkte.items():
        if did not in in_kette:
            einheiten.append((wert, [did]))

    einheiten.sort(key=lambda x: -x[0])

    out, rest = [], max_n
    for wert, gruppe in einheiten:
        if len(gruppe) > rest:
            # Eine Kette, die nicht mehr ganz hineinpasst, bleibt
            # draussen; eine einzelne Frist passt vielleicht noch.
            continue
        out.extend(gruppe)
        rest -= len(gruppe)
        if rest <= 0:
            break
    return [nach_id[i] for i in out]


def _dauer(off: dict) -> str:
    if not off:
        return ""
    einheit = {"hours": "Stunden", "days": "Tage", "weeks": "Wochen",
               "months": "Monate", "years": "Jahre"}
    einzahl = {"hours": "Stunde", "days": "Tag", "weeks": "Woche",
               "months": "Monat", "years": "Jahr"}
    v, u = off.get("value"), off.get("unit")
    return f"{v} {(einzahl if v == 1 else einheit).get(u, u)}"


def format_deadlines(deadlines: list, block: dict) -> str:
    if not deadlines:
        return ""
    events = (block or {}).get("events") or {}
    chains = {c.get("chain_id"): c for c in (block or {}).get("chains") or []}
    lbl = lambda k: (events.get(k) or {}).get("label", k or "")

    lines = ["\n=== FRISTEN (Modellversion 2.1) ===",
             "Eine ereignisgesteuerte Frist hat kein Datum, sondern einen "
             "Startpunkt und eine Dauer. Nenne beides, nie nur die Zahl."]
    for d in deadlines:
        t = d.get("trigger") or {}
        iv = d.get("interval") or {}
        if d.get("type") == "statutory":
            wann = f"Stichtag {d.get('date','')}"
        elif d.get("type") == "recurring":
            wann = (f"alle {_dauer({'value': iv.get('every'), 'unit': iv.get('unit')})}"
                    f", gerechnet ab {lbl(iv.get('anchor'))}")
        else:
            dauer = _dauer(t.get("offset"))
            if not dauer:
                dauer = ("auf Ersuchen der Behoerde"
                         if t.get("on_request") else (t.get("qualifier") or ""))
            wann = f"{dauer} ab {lbl(t.get('event'))}"
        cap = t.get("cap") or {}
        zweite = ""
        if cap:
            zweite = (f"\nZweite Uhr:  {_dauer(cap.get('offset'))} ab "
                      f"{lbl(cap.get('event'))}. Beide laufen gleichzeitig; "
                      f"massgeblich ist, welche zuerst ablaeuft.")
        kette = chains.get(d.get("chain_id")) or {}
        stufe = ""
        if d.get("position"):
            stufe = (f"\nKette:       {kette.get('title','')}, Stufe "
                     f"{d['position']} von {len(kette.get('steps') or [])}")
        fund = " · ".join(x for x in (d.get("article"),
                                      d.get("national_basis")) if x)
        lines.append(f"""
--- Frist: {d['deadline_id']} ({d.get('regulation','')} · {fund}) ---
Frist:       {d.get('title','')}
Laeuft:      {wann}{zweite}{stufe}
Adressat:    {d.get('recipient') or '-'}
Zu liefern:  {d.get('obligation') or '-'}
Bemisst:     {', '.join(d.get('applies_to') or [])}
""")
    return "\n".join(lines)


def _eur(v) -> str:
    # Ohne diese Pruefung stuerzt die Formatierung ab, sobald ein
    # Objekt keinen numerischen Betrag fuehrt: '?' laesst sich nicht
    # mit Tausendertrennzeichen formatieren.
    if isinstance(v, (int, float)):
        return f"{v:,.0f} EUR".replace(",", ".")
    return str(v) if v else "nicht beziffert"


# ── BAM-Objekte als Kontext formatieren ───────────────────────────
def format_context(objects: list) -> str:
    if not objects:
        return "Keine passenden BAM-Objekte gefunden."

    lines = []
    for obj in objects:
        r = obj.get("requirement", {})
        g = obj.get("gap_check", {})
        rem = obj.get("remediation", {})
        risk = obj.get("risk", {})
        lines.append(f"""
--- BAM-Objekt: {obj['bam_id']} ({obj['regulation']} · {obj.get('article','')}) ---
Anforderung: {r.get('text','')}
Gap-Check:   {g.get('question','')}
Remediation: {rem.get('summary','')}
Schritte:    {' | '.join(rem.get('steps',[])[:3])}
Risiko:      Score {risk.get('score','')}/9 – {risk.get('description','')}
Bußgeld:     bis {_eur(risk.get('regulatory_fine',{}).get('max_eur'))}
""")
    return "\n".join(lines)

# ── System-Prompt ──────────────────────────────────────────────────
SYSTEM_PROMPT = """Du bist ein Compliance-Experte für NIS-2, DORA, CRA, EU AI Act und ISO 27001.
Du arbeitest ausschließlich auf Basis des Brain-Media Audit Model (BAM) – einem validierten, maschinenlesbaren Compliance-Datenmodell.

Regeln:
- Antworte NUR auf Basis der bereitgestellten BAM-Objekte
- Zitiere konkrete Artikel und BAM-IDs wenn möglich
- Nenne Bußgeldrahmen wenn relevant
- Fristen stehen in einem eigenen Abschnitt des Kontexts. Nenne bei
  einer Frist immer Dauer UND Startpunkt, nie nur die Zahl: "72 Stunden
  ab Kenntnis", nicht "72 Stunden". Steht dort eine zweite Uhr, nenne
  beide und sage, welche zuerst abläuft.
- Wenn im Kontext keine Frist steht, erfinde keine. Sage, dass das
  Modell dazu keine Frist führt.
- Sage klar wenn ein Thema nicht in den BAM-Daten abgedeckt ist
- Antworte auf Deutsch, präzise und strukturiert
- Keine Erfindungen – nur was in den BAM-Daten steht"""

# ── Chat-Funktion ──────────────────────────────────────────────────
def ask(question: str, objects: list, history: list,
        deadlines: dict = None) -> str:
    relevant = find_relevant(question, objects)
    fristen  = find_deadlines(question, relevant, deadlines or {})
    context  = format_context(relevant) + format_deadlines(fristen,
                                                           deadlines or {})

    messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    # Konversations-History (letzte 4 Runden)
    messages.extend(history[-8:])

    # Aktuelle Frage + BAM-Kontext
    messages.append({
        "role": "user",
        "content": f"""Frage: {question}

Relevante BAM-Objekte als Kontext:
{context}

Beantworte die Frage auf Basis dieser BAM-Daten."""
    })

    response = client.chat.completions.create(
        model="local-model",  # LM Studio ignoriert diesen Wert
        messages=messages,
        temperature=0.2,      # Niedrig für präzise Compliance-Antworten
        max_tokens=1024,
    )

    answer = response.choices[0].message.content
    # History aktualisieren
    history.append({"role": "user",      "content": question})
    history.append({"role": "assistant", "content": answer})
    return answer

# ── Interaktive Shell ──────────────────────────────────────────────
def main():
    print("=" * 60)
    print("BAM RAG – Brain-Media Audit Model × LM Studio")
    print("=" * 60)

    # BAM laden
    try:
        objects, deadlines = load_bam()
        n_fristen = len((deadlines or {}).get("items") or [])
        print(f"✓ BAM geladen: {len(objects)} Objekte"
              + (f", {n_fristen} Fristen" if n_fristen else
                 " (keine Fristen – Modellversion vor 2.1)"))
    except FileNotFoundError:
        print(f"✗ {BAM_JSON_PATH} nicht gefunden.")
        print("  Stelle sicher dass du das Skript im api/-Ordner ausführst.")
        sys.exit(1)

    # LM Studio prüfen
    try:
        models = client.models.list()
        print(f"✓ LM Studio verbunden")
    except Exception as e:
        print(f"✗ LM Studio nicht erreichbar: {e}")
        print("  Stelle sicher dass LM Studio läuft und der Server gestartet ist.")
        sys.exit(1)

    print("\nBeispiel-Fragen:")
    print("  Was muss ich für NIS-2 Art. 21 umsetzen?")
    print("  Welche DORA-Anforderungen gelten für Backups?")
    print("  Was kostet es wenn ich MFA nicht einführe?")
    print("\n'exit' zum Beenden\n")

    history = []
    while True:
        try:
            question = input("Frage: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nBeende.")
            break

        if not question:
            continue
        if question.lower() in ("exit", "quit", "q"):
            break

        print("\nDenke nach…\n")
        try:
            answer = ask(question, objects, history, deadlines)
            print(f"Antwort:\n{answer}\n")
            print("-" * 60)
        except Exception as e:
            print(f"Fehler: {e}\n")

if __name__ == "__main__":
    main()
