# Brain-Media Audit Model (BAM) Core

**Offenes Datenmodell und Referenzimplementierung fuer
Multi-Framework-Compliance (NIS-2, DORA, CRA, EU AI Act, ISO 27001).**

Entwickelt von [Dr. Holger Reibold](https://brain-media.de) /
[Brain-Media.de](https://brain-media.de) auf Basis von 23 Jahren
Praxiserfahrung in IT-Sicherheits- und Compliance-Audits.

---

## Was ist BAM?

Regulatorische Anforderungen (NIS-2, DORA, CRA, EU AI Act, ISO 27001
u. a.) sind kein Wissensproblem, sondern ein Umsetzungsproblem. Das
**Brain-Media Audit Model (BAM)** bricht jede Anforderung in sechs
operative Ebenen herunter:

```
Requirement -> Gap-Check -> Remediation -> Risk -> Control -> Evidence
```

Eine einzelne Massnahme kann so gleichzeitig mehrere Frameworks
erfuellen ("Collect Once. Comply Many."). BAM ist kein Framework,
sondern ein maschinenlesbares Datenmodell - nutzbar in eigenen
GRC-Tools, Skripten, RAG-Pipelines und KI-Agenten.

Mehr Hintergrund: [Whitepaper "Executable Compliance"](Executable_Compliance_White_Paper.pdf)
und das SSRN-Paper (#5278869).

---

## Was ist in diesem Repository enthalten?

| Datei | Inhalt |
|---|---|
| `bam_database.json` | **Der Kanon.** 59 BAM-Objekte (Requirement -> Evidence) fuer NIS-2, DORA, CRA, EU AI Act, DSGVO sowie Cross-Framework-Verknuepfungen, plus ISO 27001:2022 Control-Mapping (93 Controls) und 31 Fristen in 6 Meldeketten. Beschreibt den Rechtsakt, nicht den Stand einer Organisation |
| `bam_dashboard.html` | Single-User-Cockpit zur Anzeige und Bearbeitung der BAM-Objekte |
| `bam_api_local.py` | Minimale lokale REST-API (Flask) fuer das Dashboard |
| `bam_export.py` | Export der Gap-Analyse als CSV, XLSX und JSON |
| `build_single.py` | Erzeugt `bam-core.html`, die autarke Einzeldatei ohne Server |
| `fonts/` | DM Sans und DM Mono (SIL OFL 1.1), eingebettet in die Einzeldatei |
| `build_ids.py` | Erzeugt Compliance Trace, die aufloesbaren Seiten je BAM-ID |
| `build_deadlines.py` | Erzeugt den Fristenblock `deadlines` aus geprueften Fundstellen |
| `build_iso_index.py` | Erzeugt die ISO-Katalogverweise aus den Objekten |
| `validate_db.py` | Prueft den Kanon gegen Schema und ID-Zusagen |
| `validate_state.py` | Prueft eine Zustandsdatei gegen Schema und Kanon (ab 3.0) |
| `build_canon_30.py` | Fuehrt den Kanon von 2.1 auf 3.0 und prueft ihn auf Zustandsfelder |
| `schema/bam-database.schema.json` | JSON Schema des Kanons |
| `schema/bam-state.schema.json` | JSON Schema der Zustandsdatei (ab 3.0) |
| `examples/bam-state-beispiel.json` | Vollstaendiges, fiktives Beispiel einer Zustandsdatei |
| `compose.yml` | Container starten, ohne zu klonen und ohne zu bauen |
| `compose.dev.yml` | Container aus dem Quelltext bauen (Weiterentwicklung) |
| `bam_rag.py` | RAG-Anbindung an ein lokales LLM (LM Studio) - "Fragen Sie BAM", mit Fristen im Kontext |
| `requirements.txt` | Python-Abhaengigkeiten |
| `deploy/setup_wsl.sh` | Ein-Befehl-Setup fuer WSL / Linux / macOS (lokal) |
| `deploy/setup_debian13.sh` | Ein-Befehl-Setup fuer Debian 13 Server (systemd) |
| `deploy/bam-core.service` | systemd-Unit fuer produktiven Betrieb |
| `deploy/nginx-bam-core.conf` | Nginx-Reverse-Proxy-Vorlage (inkl. TLS) |
| `docs/DEPLOYMENT.md` | Vollstaendiger Deployment Guide (lokal, Debian 13, Docker) |
| `docs/CONTRIBUTING.md` | Hinweise fuer Beitraege (fehlende Frameworks etc.) |
| `docs/IDENTIFIERS.md` | Zusagen zur Stabilitaet der Bezeichner |
| `docs/ENTSCHEIDUNGEN.md` | Welche Festlegungen gelten, warum, und was sie kosten |
| `LICENSE` | AGPLv3 (Code) |
| `LICENSE-DATA` | CC BY-SA 4.0 (Datenmodell `bam_database.json`) |

---

## Mit einem ISMS einsteigen

Wer nach ISO 27001 zertifiziert ist oder ein ISMS aufbaut, faengt die
Gap-Analyse nicht bei null an. Im Reiter **ISO 27001** stehen alle 93
Controls des Annex A 2022 mit Titel, Abdeckungsgrad und der Zahl der
zugeordneten BAM-Objekte. Ankreuzen, was bereits umgesetzt ist, dann
belegt BAM die daran haengenden Prueffragen vor.

Die Vorbelegung setzt **immer auf „teilweise erfuellt" und nie auf
„erfuellt"**. Ein ISO-Control ist ein starkes Indiz, deckt eine
regulatorische Anforderung aber selten vollstaendig ab; die Bewertung
bleibt beim Anwender. Bereits beantwortete Prueffragen bleiben
unberuehrt.

Das ist der praktische Teil von **Collect Once. Comply Many.**: ein
einmal umgesetztes Control zahlt auf mehrere Regulierungen gleichzeitig
ein.

---

## Framework-Abdeckung (Stand dieser Version)

| Framework | BAM-Objekte | Status |
|---|---|---|
| NIS-2 | 15 | Art. 20, 21 (alle Absaetze), 23 |
| DORA | 9 | Art. 5-30 (Kernanforderungen) |
| CRA | 7 | Anhang I, Art. 6-8, 23-28 |
| EU AI Act | 8 | Art. 3-14, 26, 62, 74, plus AI-Omnibus-Fristobjekt |
| DSGVO | 13 | Art. 5, 6, 13-14, 15-22, 24, 25, 28, 30, 32-39, 44-49 |
| Cross-Framework | 7 | Mehrfachverknuepfungen (inkl. gemeinsames VVT/Asset/KI-Inventar) |
| ISO 27001:2022 | 93 Controls | 74 % Coverage (69 vollstaendig, 24 teilweise), alle 93 mit mindestens einem Verweis |
| Fristen | 31 | 6 Meldeketten, 22 Ereignisse, alle Fundstellen geprueft |

**Nicht (oder noch nicht) in BAM Core enthalten:** ISO 42001, Cyber
Solidarity Act (CSA), vollstaendige ISO-27001-Abdeckung (100 %).

Contributions zur Erweiterung der Framework-Abdeckung sind
willkommen - siehe [CONTRIBUTING.md](docs/CONTRIBUTING.md).

---

## Kanon und Zustand (ab 3.0)

BAM Core fuehrt zwei Dateien, und die Trennung ist die wichtigste
Festlegung des Modells.

| | Kanon | Zustand |
|---|---|---|
| Datei | `bam_database.json` | eine je Organisation |
| Inhalt | der Rechtsakt | der Stand einer Organisation |
| Lizenz | CC BY-SA 4.0 | gehoert dem Betreiber |
| Versioniert | ja, mit DOI | nein |
| Bei einem Update | wird ersetzt | bleibt unberuehrt |

Bis 2.1 trug jedes Objekt ein Feld `status`. **Alle 59 standen auf
`ausstehend`.** Der Wert trug keine Information und war trotzdem ein
Versprechen: Hier kannst du deinen Stand hinterlegen. Wer das tat,
verlor ihn beim naechsten Modell-Update. Ab 3.0 gibt es das Feld nicht
mehr.

Die Zustandsdatei haelt fuenf Dinge: die Bewertung je `bam_id`, die
Nachweisinstanzen, den Fristenzustand, die laufenden Vorfaelle und
eine append-only Historie. Sie enthaelt keinen Text aus dem Kanon,
sondern nur Bezeichner und die Kanonversion, gegen die bewertet wurde.
Deshalb laesst sich nach einem Modell-Update sagen, welche Bewertungen
betroffen sind, statt die Datei zu verwerfen.

```bash
python3 validate_state.py meine-organisation.json
```

Der Validator prueft die Form und nennt drei Dinge, die ein Schema
nicht sieht: Eine Bewertung "erfuellt" ohne Nachweisverweis ist eine
Selbstauskunft. Ein abgelaufener Nachweis ist eine Luecke, auch wenn
die Bewertung noch steht. Und eine Meldung nach Fristablauf ist ein
Befund; die Frist wird dafuer aus den Ereigniszeitpunkten des Vorfalls
nachgerechnet, inklusive der zweiten Uhr bei DORA.

**Nachweise werden referenziert, nicht gespeichert.** Ein
Nachweisobjekt traegt URI und Pruefsumme; die Datei bleibt beim
Betreiber. Die Anbindung ist generisch ueber WebDAV vorgesehen und
funktioniert damit mit Nextcloud, ownCloud, Seafile und SharePoint
gleichermassen. BAM wird ausdruecklich kein Dokumentenmanagement.

Ein Nachweis belegt mehrere Anforderungen. Damit gilt "Collect Once.
Comply Many." auch fuer den Nachweis: Ein Berechtigungsreview belegt
gleichzeitig Pflichten aus NIS-2, DORA und ISO 27001.

Warum der Zustand eine Datei ist und keine Datenbank, und was das
kostet, steht in [docs/ENTSCHEIDUNGEN.md](docs/ENTSCHEIDUNGEN.md).

**Betrieb:** Wer eine fertige Umgebung will, statt das selbst
einzurichten, bekommt sie mit **BAM Infrastructure**: BAM Core,
Zustandsspeicher und Nachweisablage in einer compose-Datei. Das
Repository erscheint in Kuerze.

---

## Der Zustand auf dem Server (ab 3.1)

Bis 3.0 entstand der Bewertungsstand im Browser und wurde von Hand
exportiert. Fuer die Einzeldatei ist das stimmig. Fuer eine
Betriebsumgebung war es der Punkt, an dem die Trennung aus 3.0 nichts
mehr trug: Zwei Browser fuehrten zwei Staende, eine Pruefung prueft
den zuletzt abgelegten statt den geltenden, und ein abgelaufener
Nachweis fiel niemandem auf.

Ab 3.1 nimmt die API den Zustand entgegen und legt ihn als Datei ab.

| Endpunkt | Zweck |
|---|---|
| `GET /api/v2/state` | Welche Zustaende liegen hier, und ist der Ordner beschreibbar |
| `POST /api/v2/state` | Neuen Zustand anlegen |
| `GET /api/v2/state/<id>` | Zustand lesen, mit `ETag` |
| `PUT /api/v2/state/<id>` | Vollstaendig ersetzen, etwa nach einem Import |
| `PUT /api/v2/state/<id>/assessments` | Alle Bewertungen auf einmal |
| `PUT /api/v2/state/<id>/assessments/<bam_id>` | Eine Bewertung setzen |
| `DELETE /api/v2/state/<id>/assessments/<bam_id>` | Bewertung zuruecknehmen |
| `PUT /api/v2/state/<id>/scope` | Anwendungsbereich setzen |
| `POST /api/v2/state/<id>/evidence` | Nachweis anlegen |
| `PUT /api/v2/state/<id>/evidence/<eid>` | Nachweis aendern |
| `POST /api/v2/state/<id>/evidence/<eid>/withdraw` | Nachweis zurueckziehen |
| `POST /api/v2/state/<id>/incidents` | Vorfall eroeffnen |
| `PUT /api/v2/state/<id>/incidents/<iid>` | Meldungen und Status nachtragen |
| `POST /api/v2/state/<id>/corrections` | Historieneintrag berichtigen |
| `GET /api/v2/state/<id>/findings` | Dieselbe Pruefung wie `validate_state.py`, ueber HTTP |

```bash
export BAM_STATE_DIR=/var/lib/bam/state
python3 bam_api_local.py

curl -X POST localhost:5000/api/v2/state \
  -H 'Content-Type: application/json' \
  -d '{"id":"stadtwerke","organisation":"Stadtwerke Musterstadt"}'

curl -X PUT localhost:5000/api/v2/state/stadtwerke/assessments/NIS2-023-MELDUNG \
  -H 'Content-Type: application/json' \
  -d '{"gap":"teil","rationale":"Prozess steht, Meldevorlagen fehlen.","owner":"ISB"}'
```

Vier Dinge sind dabei zugesagt:

- **Jeder Schreibzugriff wird gegen das Schema geprueft**, bevor er
  liegen bleibt. Eine abgelehnte Aenderung laesst die Datei
  unveraendert.
- **Ein Bezeichner muss im Kanon vorhanden sein.** Das Schema prueft
  nur die Form; `NIS2-999-ERFUNDEN` besteht sie und steht trotzdem in
  keinem Kanon.
- **Geschrieben wird unter einer exklusiven Dateisperre**, und die
  Datei wird atomar ausgetauscht. Ein abgebrochener Schreibvorgang
  hinterlaesst keinen halben Zustand.
- **Wer einen `ETag` mitschickt, bekommt seine Aenderung nur, wenn er
  noch auf denselben Stand trifft.** Zwei offene Browserfenster sind
  der Normalfall. Ohne `If-Match` gewinnt der letzte Schreibzugriff.

Ohne beschreibbares Zustandsverzeichnis antworten die schreibenden
Endpunkte mit `503`, und das Dashboard arbeitet wie vor 3.1 im
Browser weiter. Die Einzeldatei bleibt davon unberuehrt: Sie kennt
keinen Server und bekommt auch keinen.

Die Modellversion bleibt bei 3.0. Geaendert hat sich die
Implementierung, nicht der Kanon, deshalb gibt es dafuer keine neue
DOI und keine neue Zitation.

---

## Fristen

Eine Meldefrist hat kein Datum. Sie hat einen Startpunkt und eine
Dauer, und sie laeuft in Stunden. BAM Core bildet sie deshalb nicht als
Termin ab, sondern als Ablauf.

Vier Typen:

| Typ | Beispiel |
|---|---|
| `event_triggered` | 24 h / 72 h / 1 Monat nach NIS-2 Art. 23 |
| `statutory` | CRA-Meldepflichten seit 11.09.2026 |
| `recurring` | TLPT mindestens alle drei Jahre, DORA Art. 26 Abs. 1 |
| `derived` | Selbst gesetztes Zieldatum, im Kanon bewusst leer |

Der Ereigniskatalog unter `deadlines.events` benennt die Startpunkte
einmal zentral, `deadlines.chains` die Reihenfolge der Stufen. Eine
Stufe, die an der eigenen vorherigen Meldung haengt, nennt das ueber
`produces_event`; erst dadurch laesst sich eine Kette rechnen.

**Zwei Uhren gleichzeitig.** Die DORA-Erstmeldung ist spaetestens vier
Stunden nach der Einstufung als schwerwiegend faellig und zugleich
spaetestens 24 Stunden nach Kenntnis des Vorfalls. Das Feld
`trigger.cap` bildet die zweite Uhr ab; maßgeblich ist, welche zuerst
ablaeuft.

**Was hier nicht steht:** Restlaufzeiten, Zieldaten, Verantwortliche
und Erledigungsstatus. Das beschreibt eine Organisation, nicht den
Rechtsakt, und steht deshalb in der Zustandsdatei, siehe oben.

Im Dashboard steht unter **Fristen** die Meldeuhr: Zeitpunkt der
Ereignisse eintragen, Kette mit absoluten Zeitpunkten und Restlaufzeit
ablesen. Die Rechnung laeuft im Browser, in der Einzeldatei ohne jede
Netzanfrage.

| Endpunkt | Zweck |
|---|---|
| `GET /api/v2/deadlines` | Fristen, Ereignisse, Ketten, plus `by_bam_id` als Rueckrichtung |

---

## Regulatory Change Management (BAM Core 2.0)

BAM beantwortet damit nicht nur "Was gilt?" (Objekte) und "Sind wir
compliant?" (Gap-Check), sondern zusaetzlich "Was aendert sich?".
Laufende Gesetzesaenderungen werden im Bereich
`regulatory_change_management` getrackt, getrennt von den eigentlichen
BAM-Objekten - so bleiben die Requirement-Objekte faktenbasiert, auch
waehrend ein Gesetzgebungsverfahren noch offen ist.

**Lifecycle:** Jeder Eintrag durchlaeuft `proposal` -> `negotiation` ->
`adopted` -> `published` -> `effective` (oder `withdrawn` /
`repealed` / `superseded`). Nur im Status `effective` ist ein Eintrag
mit vollstaendigen BAM-Objekten verknuepft.

**Grundregel:** Fuer noch nicht entschiedene Verfahren (Status
`negotiation` o.ae.) werden KEINE spekulativen BAM-Objekte angelegt -
siehe `policy_rule` je Eintrag. Pro betroffenem Objekt haelt ein
`deltas`-Eintrag zusaetzlich die fachliche Einordnung fest:
`change_type`, sowie Impact getrennt nach `requirement_impact`,
`control_impact`, `evidence_impact`, plus ein `human_review_required`-
Flag. Diese Einordnung ist manuell fachlich kuratiert, keine
automatische Texterkennung.

**Vier API-Endpunkte dafuer:**

| Endpunkt | Zweck |
|---|---|
| `GET /api/v2/regulatory-changes` | Liste aller getrackten Aenderungsverfahren |
| `GET /api/v2/regulatory-changes/<id>/impact` | Direkt betroffene Objekte + indirekt betroffene Objekte (ueber `cross_refs` eine Ebene weiter), inkl. Deltas |
| `GET /api/v2/objects/<bam_id>/changes` | Alle Aenderungen, die ein bestimmtes BAM-Objekt betreffen |
| `GET /api/v2/objects/<bam_id>` | Einzelnes Objekt inkl. `active_regulatory_changes` (Basis fuer den Dashboard-Warnhinweis) |

Im Dashboard: eigener Tab "Regulatory Changes", zusaetzlich ein
Warnhinweis (⚠) bei Controls, die von einer laufenden Aenderung
betroffen sind.

**Aktueller Stand, drei getrackte Initiativen:**

- **AI-Omnibus** (VO (EU) 2026/1744, Status `effective`): hat die
  EU-AI-Act-Hochrisikofristen verschoben (Anhang III: 02.12.2027,
  Anhang I: 02.08.2028) - vollstaendiges BAM-Objekt
  (`AIACT-900-OMNIBUS-FRIST`) plus Deltas fuer alle drei betroffenen
  Objekte.
- **Digital Omnibus - DSGVO/Data Act** (Status `negotiation`): 2
  bestehende DSGVO-Objekte als beobachtet vermerkt, bewusst ohne neues
  BAM-Objekt, solange das Verfahren offen ist.
- **Digital Omnibus - ePrivacy/NIS-2/DORA/CER** (Status
  `negotiation`): noch kein bestaetigtes Trilog-Datum, rein zur
  Beobachtung vermerkt.

---

## Export der Gap-Analyse (ab 2.0.3)

Ergebnisse lassen sich als Arbeitspapier ausgeben, in einer Form, die
in Audit-Unterlagen weiterverwendbar ist: **CSV**, **XLSX** und
**JSON**.

Im Dashboard gibt es dafuer den Reiter **Export**, mit Feldern fuer
Organisation, bewertende Stelle und Anmerkung sowie der Option, nur
Feststellungen auszugeben.

| Endpunkt | Zweck |
|---|---|
| `POST /api/v2/export/gap` | Export mit uebergebenem Bewertungsstand |
| `GET /api/v2/export/gap?format=xlsx` | Leeres Arbeitspapier als Vorlage |
| `GET /api/v2/export/formats` | Welche Formate diese Installation ausliefern kann |

```bash
curl -X POST http://localhost:5000/api/v2/export/gap \
  -H "Content-Type: application/json" \
  -d '{"gaps":{"NIS2-020-GOVERNANCE":"ja","NIS2-023-MELDUNG":"teil"},
       "format":"xlsx","organisation":"Musterfirma GmbH",
       "assessor":"Interne Revision","only_gaps":false}' \
  -o gap-analyse.xlsx
```

Die Export-Endpunkte sind **zustandslos**: Der Bewertungsstand wird im
Request uebergeben und nicht gespeichert. Das bleibt auch neben der
schreibenden Zustands-API so, denn ein Arbeitspapier soll sich auch
aus einem Stand erzeugen lassen, der nirgends gespeichert ist. `POST`
bedeutet hier "Daten mitgeben", nicht "Daten anlegen".

Das Arbeitspapier umfasst 23 Spalten, darunter Anforderung mit
Fundstelle, Prueffrage, Bewertung, Feststellung, Massnahme mit
Aufwandsschaetzung, Control, Nachweisart und ISO-27001-Zuordnung. Jede
Zeile traegt ihre BAM-ID und deren dauerhafte Adresse, sodass eine
Position jederzeit nachschlagbar bleibt. Die XLSX-Mappe enthaelt
zusaetzlich ein Deckblatt und eine Zusammenfassung je Regulierung.

XLSX benoetigt `openpyxl`:

```bash
pip3 install openpyxl --break-system-packages
```

Fehlt das Paket, funktionieren CSV und JSON unveraendert weiter.

### Bericht als PDF (ab 2.0.4)

Der Export liefert ein Arbeitspapier zum Weiterverarbeiten. Fuer
Leitungsorgan, Ablage und Pruefer gibt es daneben eine Dokumentfassung:
**Bericht drucken (PDF)** im Reiter Export erzeugt Deckblatt,
Zusammenfassung je Regulierung und die Feststellungen als Fliesstext,
nach Risikoscore absteigend.

Das PDF entsteht ueber den Druckdialog des Browsers ("Als PDF
sichern"). Es wird keine zusaetzliche Software und keine
PDF-Bibliothek benoetigt.

---

## BAM Core benutzen

Es gibt drei Wege. Sie lesen dasselbe `bam_database.json` und erzeugen
dieselben 22 Exportspalten; der Bewertungsstand ist zwischen ihnen
austauschbar.

| Weg | Fuer wen | Aufwand |
|---|---|---|
| **Einzeldatei** `bam-core.html` | alle, auch ohne Installationsrechte | Doppelklick |
| **Container** | IT-Abteilungen, mehrere Nutzer an einem Server | ein Befehl |
| **API und Daten-URLs** | wer BAM einbaut | Entwicklerarbeit |

### Einzeldatei, ohne alles

`bam-core.html` vom
[aktuellen Release](https://github.com/BrainMediaDe/brain-media-audit-model/releases/latest)
herunterladen und doppelklicken. Fertig.

Kein Server, keine Installation, keine Administratorrechte, keine
Netzanfrage. Das Datenmodell, die Schriften und die gesamte Logik
stecken in der Datei, rund 430 kB. Sie funktioniert auf einem
verwalteten Firmenrechner, auf dem sich nichts installieren laesst,
und in einem Netz ohne Internetzugang.

- **Betroffenheits-Check.** Beim ersten Oeffnen acht Fragen, daraus ein
  Vorschlag fuer den Umfang. Wer nicht unter DORA faellt, sieht die
  neun DORA-Objekte nicht. Fragen und Bewertung stammen aus dem
  [Compliance-Stresstest](https://brain-media.de/compliance_stresstest.html),
  damit beide Werkzeuge dasselbe sagen. Ueberspringen geht auch.
- **Zustandsdatei.** Der Bewertungsstand laesst sich als `.bam.json`
  sichern und wieder laden. Damit ist er nicht an einen Browser
  gebunden, sondern eine Datei, die sich sichern, weitergeben und in
  die eigene Ablage legen laesst.
- **Export.** CSV und JSON entstehen im Browser, der PDF-Bericht ueber
  den Druckdialog. Nur die XLSX-Mappe entfaellt; dafuer wird die
  Server-Fassung gebraucht.

Selbst bauen:

```bash
python3 build_single.py --out bam-core.html
```

### Container (ab 2.0.4, ohne Klonen ab 3.0)

Eine einzelne
[`compose.yml`](https://github.com/BrainMediaDe/brain-media-audit-model/blob/main/compose.yml)
herunterladen, dann:

```bash
docker compose up
```

Oder ganz ohne Datei:

```bash
docker run -p 127.0.0.1:5000:5000 ghcr.io/brainmediade/bam-core:3.0
```

Danach ist das Dashboard unter `http://localhost:5000` erreichbar. Es
wird nichts geklont und nichts gebaut: Docker laedt das fertige Image.
Unter Docker Desktop auf Windows und macOS laeuft das unveraendert;
das Image gibt es fuer `linux/amd64` und `linux/arm64`, auf Apple
Silicon wird also nicht emuliert.

Im Container laeuft waitress statt des Flask-Entwicklungsservers, der
Prozess laeuft nicht als root, und ein Healthcheck prueft
`/api/v2/meta`. Ein eigener Modellstand laesst sich per Volume
einhaengen; die Zeilen stehen auskommentiert in `compose.yml`.

Aus dem Quelltext bauen, etwa zur Weiterentwicklung:

```bash
docker compose -f compose.dev.yml up --build
```

Der Port ist bewusst auf `127.0.0.1` gebunden. **BAM Core 2.0.x kennt
weder Authentifizierung noch Mandanten** und gehoert nicht ungeschuetzt
ins Netz. Fuer den Betrieb hinter Nginx mit TLS siehe den
**[Deployment Guide](docs/DEPLOYMENT.md)**.

---

## Das Modell beziehen

Das vollstaendige Datenmodell liegt unter einer festen Adresse je
Modellversion. Damit laesst sich BAM einbinden, ohne das Repository
anzufassen, und auf einen Stand festlegen.

| Adresse | Inhalt |
|---|---|
| [`/data/index.json`](https://bam.brain-media.de/data/index.json) | Verzeichnis der verfuegbaren Modellversionen |
| [`/data/2.0/bam_database.json`](https://bam.brain-media.de/data/2.0/bam_database.json) | Das Modell in genau diesem Stand |
| [`/data/2.0/bam-database.schema.json`](https://bam.brain-media.de/data/2.0/bam-database.schema.json) | Das zugehoerige JSON Schema |
| [`/data/latest/`](https://bam.brain-media.de/data/latest/bam_database.json) | Verweis auf den aktuellen Stand |

Die einzelnen Bezeichner sind unter
[`bam.brain-media.de/id/<BAM-ID>`](https://bam.brain-media.de/) aufloesbar,
menschenlesbar und als JSON. Die Zusagen dazu stehen in
[docs/IDENTIFIERS.md](docs/IDENTIFIERS.md).

### Fuer KI-Assistenten: der MCP-Server (ab 3.2)

Unter `https://bam.brain-media.de/mcp/` steht das Modell als
schreibgeschuetzter MCP-Server bereit, ohne Anmeldung. KI-Assistenten
wie Claude fragen damit Anforderungen, Fristen, Meldeketten,
ISO-27001-Zuordnungen und Aenderungsverfahren ab und erhalten jede
Antwort mit BAM-ID, Modellversion und aufloesbarer Adresse.

```bash
claude mcp add --transport http bam-core https://bam.brain-media.de/mcp/
```

In Claude im Browser oder in der App: Einstellungen, Konnektoren,
benutzerdefinierten Konnektor mit derselben Adresse hinzufuegen.
Werkzeuge, Betrieb und eigenes Hosting beschreibt
[mcp/README.md](mcp/README.md). Selbst betreiben:

```bash
python3 build_mcp.py      # Daten nach mcp/data/ legen
python3 test_mcp.py       # beide Protokollfassungen pruefen (braucht php)
```

Danach den Ordner `mcp/` auf einen Webserver mit PHP 8.1 legen.

---

## Pruefen

```bash
pip3 install jsonschema --break-system-packages
python3 validate_db.py                                  # Kanon
python3 validate_state.py meine-organisation.json       # Zustand
```

Der Kanon wird gegen `schema/bam-database.schema.json` geprueft und zusaetzlich gegen
die Regeln, die ein Schema nicht ausdrueckt: Eindeutigkeit der Bezeichner,
Zusammenhang von Praefix und Regulierung, `score` gleich `likelihood` plus
`impact`, Aufloesbarkeit aller Verweise aus ISO-Katalog und Regulatory Change
Management.

Zusaetzlich sucht `check_umlaute` nach ASCII-Umschriften wie
`Aenderung` statt `Änderung`, unabhaengig von der Schreibung. Diese
Texte gehen ins Dashboard, in den Export und auf Compliance Trace;
eine Umschrift faellt dort jedem Leser auf. Auf ß wird bewusst nicht
geprueft, weil "Prozess", "muss" und "dass" zu haeufig sind.

Der Zustand wird gegen `schema/bam-state.schema.json` und gegen den
Kanon geprueft: Jede `bam_id`, `deadline_id` und jedes Ereignis muss
dort existieren. Dazu kommen drei fachliche Befunde, die ein Schema
nicht liefert: Bewertung ohne Nachweis, abgelaufener Nachweis,
Meldung nach Fristablauf.

Dieselben Pruefungen laufen als GitHub Action bei jeder Aenderung an
Daten, Schema oder Pruefskript.

**Hinweis zur ISO-27001-Zuordnung:** Massgeblich ist das Feld
`iso27001_2022_controls` (Annex A der Fassung 2022, Themen 5 bis 8). Die
Rueckrichtung `iso27001_2022.controls[].bam_ids` wird daraus erzeugt
und nicht von Hand gepflegt:

```bash
python3 build_iso_index.py          # erzeugen
python3 build_iso_index.py --check  # nur pruefen, fuer die CI
```

`validate_db.py` meldet eine Abweichung als Fehler. Das Altfeld
`iso27001_mapping` ist im Schema als veraltet gekennzeichnet und
entfaellt mit 3.2; es liefert nur noch die Abdeckungsangabe.

**Fristen neu bauen:**

```bash
python3 build_deadlines.py --dry-run   # nur pruefen
python3 build_deadlines.py && python3 build_iso_index.py
```

Die Reihenfolge ist wichtig: `build_deadlines.py` schreibt die ganze
Datei, `build_iso_index.py` danach die Katalogverweise.

**Kanon auf 3.0 fuehren** (einmalig, aus einem Stand vor 3.0):

```bash
python3 build_canon_30.py --dry-run
python3 build_canon_30.py
```

Entfernt das Feld `status` und prueft danach, dass kein Zustandsfeld
mehr im Kanon steht. Die Pruefung laeuft gegen eine Liste von
Feldnamen, damit so etwas nicht beim naechsten Mal unbemerkt wieder
hineinwaechst.

---

## Aus dem Quelltext arbeiten

Zum Benutzen wird das nicht gebraucht; dafuer genuegen die Einzeldatei
oder der Container, siehe **[BAM Core benutzen](#bam-core-benutzen)**.
Dieser Weg ist fuer die Weiterentwicklung und fuer eigene Aenderungen
am Modell.

```bash
git clone https://github.com/BrainMediaDe/brain-media-audit-model.git
cd brain-media-audit-model
chmod +x deploy/setup_wsl.sh
./deploy/setup_wsl.sh
```

Danach ist das Dashboard unter `http://localhost:5000` erreichbar.

Fuer produktiven Betrieb auf einem eigenen Server (Debian 13,
systemd, Nginx, TLS, Docker) siehe den vollstaendigen
**[Deployment Guide](docs/DEPLOYMENT.md)**.

### BAM per RAG befragen (optional)

Voraussetzung: [LM Studio](https://lmstudio.ai/) laeuft lokal mit
einem geladenen Modell (z. B. Gemma) auf Port 1234.

```bash
pip3 install openai --break-system-packages
python3 bam_rag.py
```

---

## Lizenzierung

Dieses Repository nutzt **zwei Lizenzen**:

- **Code** (`bam_dashboard.html`, `bam_api_local.py`, `bam_rag.py`,
  Skripte): [GNU AGPLv3](LICENSE). Wird der Code (auch modifiziert)
  zum Betrieb eines Online-Dienstes genutzt, muss der vollstaendige
  Quellcode den Nutzern dieses Dienstes zur Verfuegung gestellt
  werden (§13 AGPLv3).

- **Datenmodell** (`bam_database.json`):
  [CC BY-SA 4.0](LICENSE-DATA). Nutzung, Veraenderung und
  kommerzielle Verwendung sind erlaubt, **Namensnennung ist
  Pflicht**:

  > "Brain-Media Audit Model (BAM), Dr. Holger Reibold,
  > brain-media.de"

  Abgeleitete Datenmodelle muessen unter derselben Lizenz
  weitergegeben werden.

Bitte entfernen Sie die Copyright- und Lizenzhinweise in den
Dateien nicht (siehe AGPLv3 §4/§5 und CC BY-SA 4.0 §3).

---

## Ueber Brain-Media.de

Brain-Media.de ist seit 2003 Herausgeber von IT-Sicherheits- und
Compliance-Fachliteratur (100+ Titel, u. a. CISM/CISA-Vorbereitung)
und Anbieter von Executable Compliance als integrierter
Infrastruktur. Das BAM-Modell entstand aus realen Audit-Projekten.

Kontakt: Dr. Holger Reibold, Hubert-Mueller-Str. 52c, 66113
Saarbruecken - info@brain-media.de
