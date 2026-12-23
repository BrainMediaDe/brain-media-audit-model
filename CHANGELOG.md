# Changelog

Alle nennenswerten Änderungen am Brain-Media Audit Model werden hier
dokumentiert.

Das Format folgt lose [Keep a Changelog](https://keepachangelog.com/de/1.1.0/).

**Zwei Versionsnummern, zwei Bedeutungen.** Die Modellversion
bezeichnet den Stand des Datenmodells und ist das, was zitiert und mit
einem DOI versehen wird. Die Release-Nummer bezeichnet den Stand des
Repositorys einschließlich der Referenzimplementierung. Ein Release wie
2.0.3 kann die Implementierung erweitern, ohne die Modellversion zu
berühren, und berührt damit auch keine Zitation.

Ab Modellversion 2.0 gelten die Zusagen aus
[`docs/IDENTIFIERS.md`](docs/IDENTIFIERS.md): BAM-IDs sind stabil,
werden nicht wiederverwendet und nicht gelöscht.

---

## [3.2.1] – 2026-12-23

**Modellversion 3.0.1. Reine Korrektur, keine neuen Objekte und keine
neuen Fristen.** 59 Objekte, 31 Fristen, Schema 2.0. Die Fehler fielen
bei der ersten Abfrage des MCP-Servers aus Claude auf. Modellversion 3.0
liegt unverändert in `archive/` und bleibt unter `/data/3.0/` und im
MCP-Server abrufbar.

### Behoben: MCP-Server unter `/mcp`

Claude entfernt beim Speichern den Schrägstrich am Ende der Adresse.
`/mcp` antwortete unter Apache mit 404, weil die Rewrite-Regel in
`mcp/.htaccess` für das Verzeichnis selbst nicht greift. Die Regel steht
jetzt in der `.htaccess` im Hauptverzeichnis, die `build_ids.py`
erzeugt. `test_mcp.py` prüft die Adresse ohne Schrägstrich mit.
MCP-Server 1.1.1.

### Behoben: Einzeldatei war nicht mehr autark

Seit 3.1.0 standen in `bam-core.html` zwei Serveraufrufe der
Zustands-API. Sie wurden nie ausgeführt, ließen aber die Autarkieprüfung
im Release-Ablauf scheitern, sodass die Einzeldatei nicht mehr ans
Release gehängt werden konnte. `build_single.py` leert die beiden
Funktionen jetzt und bricht selbst ab, wenn ein Netzaufruf übrig bleibt;
`validate.yml` baut die Datei bei jeder Änderung mit.

### Korrigiert: Finanzunternehmen und NIS-2

Die Erläuterung `_cross_note` ließ bei einem Finanzunternehmen die
Meldeketten aus DORA und NIS-2 nebeneinander laufen. Das war falsch:
§ 28 Abs. 6 Nr. 1 BSIG nimmt Finanzunternehmen unter anderem von § 32
und § 39 BSIG aus. Der Text ist neu gefasst, und die fünf Fristen
`FRIST-NIS2-023a` bis `023e` sowie `FRIST-NIS2-902-KRITIS-NACHWEIS`
nennen die Ausnahme jetzt im Feld `exemption`.

### Korrigiert: Zuordnungen und Fundstellen

| Stelle | vorher | jetzt |
|---|---|---|
| `FRIST-CRA-014c-ABSCHLUSS-SCHWACHSTELLE` | nicht mit `CROSS-INCIDENT-001` verknüpft | verknüpft |
| `FRIST-DSGVO-033-AUFSICHTSBEHOERDE` | mit `CROSS-INCIDENT-001` verknüpft | nur noch mit den DSGVO-Objekten |
| `CROSS-INCIDENT-001`, `cross_refs` | ohne DSGVO | Verweis auf `DSGVO-033-MELDEPFLICHT` |
| `CROSS-INCIDENT-001`, `compliance_coverage` | DORA Art. 17-18, EU AI Act Art. 62 | DORA Art. 19-20, EU AI Act Art. 73 |
| `CROSS-LIEFERKETTE-001`, `compliance_coverage` | DORA Art. 26-28 | DORA Art. 28-30 |
| `REG-CHANGE-2026-001` | Verweis auf `AIACT-090` | `AIACT-900-OMNIBUS-FRIST` |

`CROSS-INCIDENT-001` deckt vier Rechtsakte ab. Die DSGVO aufzunehmen
hätte den Umfang erweitert und jede bestehende Bewertung entwertet;
nach Abschnitt 5 von `docs/IDENTIFIERS.md` wäre das ein neues Objekt.

### Korrigiert: Geltungsdaten

| Stelle | vorher | jetzt | Grund |
|---|---|---|---|
| Acht NIS-2-Fristen, `valid_from` | 2025-01-01 | 2025-12-06 | Inkrafttreten des BSIG |
| `FRIST-CRA-013-UNTERSTUETZUNGSZEITRAUM`, `valid_from` | 2026-09-11 | 2027-12-11 | Vorgezogen sind nur Art. 14 und Kapitel IV (Art. 71 CRA) |
| `FRIST-CRA-900-MELDEPFLICHTEN` | „der früheste" CRA-Stichtag | der zweite | Kapitel IV gilt seit 11.06.2026 |

### Behoben: Buildskripte stuften den Kanon zurück

`build_deadlines.py` schrieb bei jedem Lauf Modellversion 2.1 und
Schema 1.2 in die Datenbank. `build_canon_30.py` hätte jede Version
außer 3.0 auf 3.0 gesetzt. Beide lassen eine neuere Version jetzt
unverändert.

### Geändert: Compose zieht das Abbild 3.2

`compose.yml` und die README nannten noch `bam-core:3.0` und zogen damit
das Abbild von Release 3.0.0, ohne schreibende Zustands-API und mit dem
unkorrigierten Kanon.

### Geändert: Modellversion darf dreistellig sein

Beide Schemas, `build_mcp.py` und der MCP-Server erlauben neben `3.0`
auch `3.0.1`. Die dritte Stelle bezeichnet eine fachliche Korrektur
ohne neue Objekte.

---

## [3.2.0] – 2026-12-23

**Modellversion bleibt 3.0. Neu ist ein MCP-Server.** Geändert hat sich
die Implementierung, nicht der Kanon. Es gibt keine neue Modellversion,
keine neue DOI und keine Zitation, die nachgezogen werden müsste.

KI-Assistenten beantworten Compliance-Fragen aus dem Trainingsstand,
ohne Fundstelle und oft mit einem älteren Rechtsstand. Der MCP-Server
gibt ihnen den Kanon als Werkzeug: Sie fragen Anforderungen, Fristen und
Zuordnungen ab und bekommen jede Antwort mit BAM-ID, Modellversion und
auflösbarer Adresse zurück.

### Neu

- **`mcp/`**, ein schreibgeschützter MCP-Server in einer PHP-Datei ohne
  Abhängigkeiten. Transport Streamable HTTP, zustandslos, Antworten als
  JSON. Er spricht die Protokollfassung 2026-07-28 (Version je Anfrage
  in `_meta`, `server/discover`, Kopfzeilen `Mcp-Method` und `Mcp-Name`)
  und die älteren Fassungen 2024-11-05 bis 2025-11-25 mit `initialize`.
  Öffentlicher Endpunkt: `https://bam.brain-media.de/mcp/`.
- **Sieben Werkzeuge:** `bam_info`, `bam_search`, `bam_get`, `bam_list`,
  `bam_crosswalk`, `bam_deadlines`, `bam_changes`. Alle mit
  `readOnlyHint`. `bam_get` liefert auf Wunsch frühere Modellversionen.
- **Eine Ressource** mit dem vollständigen Kanon als JSON.
- **`build_mcp.py`** legt `bam_database.json` und jede archivierte
  Modellversion als `mcp/data/bam-<Version>.json` ab. Die höchste
  Version gilt als aktuell. Die Dateien sind Bauergebnis und stehen
  nicht im Repository.
- **`test_mcp.py`** prüft beide Protokollfassungen und die Fehlerfälle,
  lokal mit dem eingebauten Webserver von PHP oder gegen einen
  laufenden Server.

### Geändert

- `schema/bam-database.schema.json`: `schema_version` hat eine
  Beschreibung. Das Feld bezeichnet die Version des Schemas, nicht die
  des Modells; die Modellversion steht in `version`. Schemaversion 2.0
  bei Modellversion 3.0 ist deshalb kein Widerspruch.

---

## [3.1.0] – 2026-12-07

**Modellversion bleibt 3.0. Der Zustand liegt jetzt auf dem Server.**
Geändert hat sich die Implementierung, nicht der Kanon. Es gibt dafür
keine neue Modellversion, keine neue DOI und keine Zitation, die
nachgezogen werden müsste.

3.0 hat Kanon und Zustand getrennt, aber geschrieben wurde der Zustand
weiter im Browser. Für die Einzeldatei ist das stimmig. Für eine
Betriebsumgebung war es der Punkt, an dem die Trennung nichts mehr
trug: Zwei Browser führten zwei Stände, eine Prüfung prüfte den
zuletzt abgelegten statt den geltenden, eine Sicherung sicherte
denselben alten Stand, und ein abgelaufener Nachweis fiel niemandem
auf, solange niemand exportierte.

### Neu

- **`bam_state.py`**, der Zustandsspeicher. Eine Datei je
  Organisation, gelesen und geschrieben unter einer exklusiven
  Dateisperre, atomar ausgetauscht, bei jedem Schreibzugriff gegen
  `schema/bam-state.schema.json` geprüft.
- **15 Endpunkte unter `/api/v2/state`** für Bewertungen,
  Anwendungsbereich, Nachweise, Vorfälle und Berichtigungen, dazu
  `GET /api/v2/state/<id>/findings`, das dieselbe fachliche Prüfung
  liefert wie `validate_state.py` auf der Kommandozeile. Die Liste
  steht im README.
- **Verlorene Änderungen werden verhindert.** Jede Antwort trägt einen
  `ETag`; wer ihn als `If-Match` mitschickt, bekommt seine Änderung
  nur, wenn sie noch auf denselben Stand trifft, sonst `409`.
- **Bezeichner werden gegen den Kanon geprüft.** Das Schema prüft nur
  die Form eines Bezeichners; `NIS2-999-ERFUNDEN` besteht sie und
  steht trotzdem in keinem Kanon. Geprüft wird nur, was der jeweilige
  Vorgang anfasst, damit ein Zustand nach einem Modell-Update
  bearbeitbar bleibt.
- **Jeder Vorgang schreibt seinen Historieneintrag**, nicht der
  Export. Beim Speichern mehrerer Bewertungen auf einmal entsteht ein
  Eintrag je tatsächlich geänderter Bewertung, nicht einer für den
  Schwung.
- **`withdrawn_at` bei Nachweisen.** Ein zurückgezogener Nachweis
  bleibt in der Datei stehen, denn er hat einmal eine Bewertung
  getragen. Er belegt ab diesem Zeitpunkt nichts mehr: Eine Bewertung
  "erfüllt", deren einziger Beleg zurückgezogen wurde, meldet
  `validate_state.py` wieder als Selbstauskunft.

### Geändert

- Das Dashboard erkennt selbst, welche Betriebsart gilt. Nimmt der
  Server den Zustand an, schreibt es dorthin; sonst arbeitet es wie
  vor 3.1 im Browser.
- Die Export-Endpunkte bleiben zustandslos. Ein Arbeitspapier soll
  sich auch aus einem Stand erzeugen lassen, der nirgends gespeichert
  ist.
- Das Abbild legt `/app/state` an und übereignet es dem Dienstkonto.
  Ein benanntes Volume übernimmt die Rechte aus dem Abbild; fehlte das
  Verzeichnis dort, gehörte das Volume root und der Dienst hätte nicht
  hineinschreiben können.

### Entfernt

- `BAM_EXPORT_DIR`. Die Variable stand seit 3.0 im Abbild und wurde
  von keinem Endpunkt benutzt. Exporte gehen an den Browser.
  `BAM_STATE_DIR` wird mit diesem Release eingelöst.

### Preis

Die API war bis hierher rein lesend, und das war eine Vereinfachung
mit Wert. Wer sie aufgibt, handelt sich Sperren und mehr
Angriffsfläche ein. Gleichzeitige Schreibzugriffe sind weiterhin nicht
möglich, sie werden serialisiert. Mandantenfähigkeit bleibt
offen und verschiebt sich auf Modellversion 3.2.

---

## [3.0] – 2026-11-29

**Modellversion 3.0, Schema 2.0. Die Zustandswende.** Der Kanon
beschreibt ab dieser Version nur noch den Rechtsakt. Der Stand einer
Organisation steht in einer eigenen Datei.

Dieses Release enthält außerdem die Modellversion 2.1 und die Releases
2.0.5 und 2.0.6, die gebaut, aber nie veröffentlicht wurden. Der
letzte ausgelieferte Stand war 2.0.4. Ihre Einträge stehen unverändert
weiter unten; die Fristen aus 2.1 bekommen damit keine eigene
Modellversion und keine eigene DOI.

### Der Bruch: `status` entfällt im Kanon

Bis 2.1 trug jedes der 59 Objekte ein Feld `status` mit den Werten
`ausstehend`, `in_umsetzung` oder `erfuellt`. **Alle 59 standen auf
`ausstehend`.** Der Wert trug also keine Information und war trotzdem
ein Versprechen: Hier kannst du deinen Stand hinterlegen. Wer das tat,
hatte seine Bewertung in einer Datei, die beim nächsten Modell-Update
überschrieben wird, und keinen Weg, beides zu verheiraten.

Dazu kommt die Lizenz. Der Kanon steht unter CC BY-SA 4.0 und wird
zitiert. Eine Bewertung ist nichts, was man weiterlizenziert.

Wer das Feld ausgelesen hat, muss seinen Code ändern. Deshalb eine
Hauptversion und kein Patch. `build_canon_30.py` führt die Umstellung
aus und prüft danach, dass kein Zustandsfeld mehr im Kanon steht; die
Prüfung läuft gegen eine Liste von Feldnamen, damit so etwas nicht beim
nächsten Mal unbemerkt wieder hineinwächst.

### Neu: das Zustandsformat

`schema/bam-state.schema.json` beschreibt eine Datei je Organisation
mit fünf Teilen:

| Teil | Inhalt |
|---|---|
| `assessments` | Bewertung je `bam_id`, mit Begründung, Verantwortlichem und Zieldatum |
| `evidence` | Nachweisinstanzen mit URI, Prüfsumme, Gültigkeitszeitraum, Freigabestatus |
| `deadline_state` | Zustand je Frist, einschließlich des selbst gesetzten Zieldatums |
| `incidents` | Vorfälle mit den Zeitpunkten ihrer Ereignisse und den tatsächlichen Abgaben |
| `history` | append-only Protokoll |

Drei Entscheidungen darin sind erklärungsbedürftig, und sie stehen mit
ihrem Preis in [docs/ENTSCHEIDUNGEN.md](docs/ENTSCHEIDUNGEN.md).

**`gap` kennt den Wert `offen`.** Er trennt „noch nicht bewertet" von
„bewertet und nicht erfüllt". Diese Unterscheidung fehlt in den meisten
Gap-Analysen, und sie ist der häufigste Grund, warum eine im Audit
nicht trägt.

**`nicht_anwendbar` verlangt eine Begründung.** Das Schema erzwingt
mindestens zehn Zeichen. Ein Ausschluss ohne Begründung trägt nicht.

**Die Historie ist append-only.** Einträge werden angefügt, nie
geändert und nie entfernt. Eine Berichtigung ist ein neuer Eintrag mit
`action: "correction"`, der auf den berichtigten zeigt; der alte bleibt
stehen. Eine Historie, aus der man löschen kann, beantwortet die Frage
eines Prüfers nicht, und zwar auch dann nicht, wenn niemand gelöscht
hat.

### Neu: der Evidence Layer

Ein Nachweis ist ein eigenes Objekt mit eigener Lebensdauer und kann
mehrere Anforderungen belegen. Damit gilt „Collect Once. Comply Many."
auch für den Nachweis und nicht nur für die Anforderung: Im
Beispiel belegt ein Protokoll der Meldeübung gleichzeitig
`NIS2-023-MELDUNG`, `NIS2-021b-IR` und `CROSS-INCIDENT-001`.

Der Nachweis wird referenziert, nicht gespeichert. Das Objekt trägt URI
und Prüfsumme; die Datei bleibt beim Betreiber. Die Prüfsumme ist der
Teil, der aus einem Verweis einen Nachweis macht: Sie belegt, dass die
Datei, die heute unter der URI liegt, dieselbe ist, die bewertet
wurde. Die Anbindung ist generisch über WebDAV vorgesehen und
funktioniert damit mit Nextcloud, ownCloud, Seafile und SharePoint
gleichermaßen.

### Verworfen: Prüfintervalle im Kanon

Ein erster Entwurf für 3.0 wollte je Nachweisart ein Intervall in den
Kanon schreiben, abgeleitet aus dem Text der Nachweisvorlage. Das lief
und hätte 44 Intervalle gesetzt. Es wurde verworfen, bevor es
geschrieben wurde: **Für einen Berechtigungsreview nennt kein
Rechtsakt ein Intervall.** Drei Monate sind verbreitete Praxis, aber
eine Praxis ist keine Fundstelle, und 44 geschätzte Zahlen in einer
zitierten Datei wären Erfindung gewesen.

Wo ein Rechtsakt eine Frequenz nennt, führt sie das Fristenmodell
bereits als `recurring`: DORA Art. 24 Abs. 6, DORA Art. 26 Abs. 1,
§ 39 Abs. 1 BSIG. Ein Nachweisobjekt mit `interval_basis:
"rechtsakt"` muss auf eine solche Frist verweisen, und der Validator
verlangt das. Wer selbst entschieden hat, schreibt
`eigene_festlegung` und sagt es damit.

### Neu: `validate_state.py`

Prüft eine Zustandsdatei gegen Schema und Kanon. Drei Befunde kann ein
Schema nicht liefern:

- **Eine Bewertung „ja" ohne Nachweisverweis ist eine Selbstauskunft**
  und kein prüffähiges Ergebnis.
- **Ein abgelaufener Nachweis ist eine Lücke**, auch wenn die
  Bewertung noch steht.
- **Eine Meldung nach Fristablauf ist ein Befund.** Der Validator
  rechnet die Frist aus den Ereigniszeitpunkten des Vorfalls und der
  Fristdefinition des Kanons nach, inklusive der zweiten Uhr bei DORA.

Dazu kommen Formprüfungen, die das Format erst verlässlich machen:
jede `bam_id`, `deadline_id` und jedes Ereignis muss im Kanon
existieren, Nachweisverweise müssen auflösen, und die Historie muss
zeitlich aufsteigen, sonst ist sie nicht append-only.

Monats- und Jahresfristen werden bei der Prüfung auf Verspätung
als Untergrenze gerechnet (28 Tage je Monat, 365 je Jahr). Gemeldet
wird nur, was auch danach zu spät ist. Lieber ein Befund zu wenig als
ein falscher.

### Neu: `examples/bam-state-beispiel.json`

Ein vollständiges, fiktives Beispiel. Es zeigt unter anderem den Fall,
um den es in 3.0 geht: Ein Vorfall startet zwei Meldeketten mit zwei
Adressaten, und die Uhren laufen versetzt, weil die Kenntnis des
Sicherheitsvorfalls und das Bekanntwerden der Datenschutzverletzung
zweieinhalb Stunden auseinanderliegen.

### Neu: `docs/ENTSCHEIDUNGEN.md`

Sieben Festlegungen, jede mit Grund und Preis. Eine Entscheidung ohne
Preis ist keine Entscheidung, sondern ein Wunsch. Die Einträge werden
nicht überschrieben; ändert sich eine Festlegung, bekommt sie einen
neuen Eintrag.

Die wichtigste: **Der Zustand ist eine Datei, keine Datenbank.**
Sichern heißt kopieren. Das trägt das Leitziel „für jedermann
betreibbar" und kostet gleichzeitige Schreibzugriffe. SQLite war der
erwogene Mittelweg und wurde verworfen, weil es nicht lesbar, nicht
diff-bar und nicht von Hand zu reparieren ist.

### Geändert: Mandantenfähigkeit wird 3.1

Die Roadmap führte Mandantenfähigkeit als 3.0 und den Instanz-Layer
als 2.2, setzte aber selbst fest: ohne getrennten Zustand kein
Mehrbenutzerbetrieb. Die Reihenfolge stand also fest, nur die Nummern
nicht.

Dazu kommt, dass Mandantenfähigkeit gleichzeitige Schreibzugriffe
heißt und damit einen anderen Speicher braucht. Beides in eine Version
zu packen hieße, zwei Brüche in einem Schritt zu machen und keinen
davon einzeln bewerten zu können.

Die Reihenfolge ist jetzt: 3.1 Mandantenfähigkeit, 3.2 Reporting,
3.3 Nationale Umsetzungsebene.

### Geändert: Container liest den Kanon aus der Umgebung

`bam_api_local.py` nahm den Kanon bisher immer aus dem eigenen
Verzeichnis. Das Abbild bringt ein Exemplar mit, also hätte eine
Installation, die den Kanon von außen einbindet, weiter das
eingebackene gelesen, und ein Modell-Update wäre wirkungslos
geblieben. Die Variable `BAM_DB` setzt den Pfad; fehlt die Datei
dort, bricht der Start mit einer Meldung ab, die sagt warum, statt
stillschweigend das falsche Exemplar zu nehmen.

Dazu `BAM_STATE_DIR` und `BAM_EXPORT_DIR`. Beide werden noch nicht
beschrieben, weil die schreibende API aussteht; sie stehen schon da,
damit eine Installation sie einmal setzt und nicht zweimal.

Das Abbild enthält ab 3.0 außerdem `validate_state.py` und
`schema/`, und `jsonschema` steht in `requirements.txt`. Eine
Zustandsdatei, die niemand prüfen kann, ist eine Behauptung.

### Behoben

- **Der Umlautlauf aus 2.0.6 suchte unterscheidend nach Groß- und
  Kleinschreibung**, deshalb fand er `aenderung`, nicht aber
  `Aenderung`. Übrig geblieben waren vier Stellen in
  `regulatory_change_management` und zwei Nachweisvorlagen
  (`TOM-Uebersicht nach Art. 32`, `Omnibus-Fristen-Uebersicht`). Alle
  sechs sind korrigiert, und `validate_db.py` prüft das ab jetzt mit.
  Die Prüfung hat sich sofort bewährt: Sie fand `begruendet` in einem
  Text, den dieses Release selbst geschrieben hat.

---

## [2.1] – 2026-11-02 (nie ausgeliefert, enthalten in 3.0)

**Modellversion 2.1, Schema 1.2.** Fristen werden eigenständige
Objekte. Dieses Release fasst außerdem 2.0.5 und 2.0.6 ein, die gebaut,
aber nie veröffentlicht wurden; der letzte ausgelieferte Stand war
2.0.4. Ihre Einträge stehen unverändert weiter unten.

### Neu: Fristenmanagement

Der Block `deadlines` führt 31 geprüfte Fristen, 6 Meldeketten und
einen Katalog von 22 Ereignissen. Jede Frist nennt ihre Fundstelle im
Feld `source` und das Datum ihrer Prüfung in `verified`.

Vier Typen:

| Typ | Anzahl | Bedeutung |
|---|---|---|
| `event_triggered` | 23 | Startet mit einem Ereignis, nicht mit einem Datum |
| `statutory` | 5 | Fester Stichtag aus dem Rechtsakt |
| `recurring` | 3 | Wiederkehrende Pflicht mit Intervall und Anker |
| `derived` | 0 | Selbst gesetztes Zieldatum |

**`derived` bleibt im Kanon leer, und das ist eine Festlegung.** Ein
Zieldatum beschreibt eine Organisation, nicht einen Rechtsakt. Es
gehört in das Zustandsformat aus 2.2. Der Typ ist dokumentiert, damit
das Zustandsformat darauf verweisen kann.

### Warum Fristen eigene Objekte sind

Eine Meldefrist lässt sich nicht als Datum an einer Anforderung
hinterlegen, weil sie keines hat. Sie hat einen Startpunkt und eine
Dauer. `NIS2-023-MELDUNG` könnte im Feld `deadline` nicht „24 Stunden"
stehen haben, ohne die Frage offenzulassen: ab wann.

Deshalb benennt der Ereigniskatalog die Startpunkte einmal zentral.
`kenntnis_sicherheitsvorfall` heißt in allen vier NIS-2-Stufen gleich,
und `abgabe_meldung_nis2` ist der Anker, den die 72-Stunden-Meldung
erzeugt und an dem die Abschlussmeldung hängt. Damit wird aus der Kette
ein Ablauf, der sich rechnen lässt, statt einer Liste von Zahlen.

### Zwei Uhren gleichzeitig

Der schwierigste Fall im Modell ist DORA. Die Erstmeldung ist spätestens
4 Stunden nach der **Einstufung** als schwerwiegend fällig, zugleich
spätestens 24 Stunden nach **Kenntnis** des Vorfalls. Das sind zwei
Fristen mit zwei verschiedenen Startpunkten, und maßgeblich ist, welche
zuerst abläuft.

Das Feld `trigger.cap` bildet diese zweite Uhr ab. Wer die Einstufung
hinauszögert, gewinnt dadurch keine Zeit: Ab einer Einstufung mehr als
20 Stunden nach Kenntnis bindet die Obergrenze.

### Kopplung an das Regulatory Change Management

Die beiden Hochrisiko-Stichtage des EU AI Act tragen `previous_date`
und `change_ref`. Der Omnibus-Eintrag `REG-CHANGE-2026-001` verschiebt
die Frist damit, statt ihr zu widersprechen; umgekehrt verweisen die
Deltas mit `change_type: "deadline"` über das neue Feld `deadline_ref`
auf die verschobene Frist.

### Neu im Dashboard: die Meldeuhr

Der Reiter **Fristen** zeigt nicht zuerst eine Liste, sondern eine Uhr.
Man trägt ein, wann die Ereignisse eingetreten sind, und bekommt die
Kette mit absoluten Zeitpunkten und Restlaufzeit. Für jedes Ereignis,
das eine Kette startet, gibt es ein eigenes Feld; bei DORA sind das
zwei.

Stufen, die an einer eigenen Meldung hängen, werden auf die
spätestmögliche Abgabe der vorherigen Stufe gerechnet. Diese Annahme
steht unter der Berechnung, statt sie zu verschweigen.

Die Rechnung läuft im Browser. In der Einzeldatei ebenso, dort ohne
jede Netzanfrage.

### Neu im Export

- Spalte **Fristen** je Anforderung, mit den Frist-IDs, die sie bemessen
  (23 statt 22 Spalten)
- Eigenes Arbeitsblatt **Fristen** in der XLSX mit 15 Spalten
- Eigener Block `fristen` im JSON
- Einzeldatei: zweite CSV `bam-fristen-<datum>.csv`

Die Fristen eines Exports sind auf den Umfang begrenzt, und zwar
zweifach: Eine Frist kommt nur mit, wenn sie eine der exportierten
Anforderungen bemisst **und** ihre eigene Regulierung im Export
vorkommt. Ohne die zweite Bedingung brächte `CROSS-INCIDENT-001` die
DORA-Fristen in ein Arbeitspapier über NIS-2 und DSGVO, und das
behauptete eine Betroffenheit, die nicht im Umfang steht.

### Neu: Fristen in der RAG-Anbindung

`bam_rag.py` lud bisher nur `objects`. Der System-Prompt verlangte
„Nenne Bußgeldrahmen und Fristen wenn relevant" — die Fristen standen
aber gar nicht im Kontext. Auf „wann muss ich melden" hätte das Modell
aus dem Umfeld geantwortet, und das ist genau das, was die Regel
„Keine Erfindungen" verhindern soll.

Fristen werden jetzt mitgeladen und in einem eigenen Kontextabschnitt
übergeben. Ausgewählt wird nach Einheiten: eine Meldekette ganz oder
gar nicht. Eine halbe Kette ist schlimmer als keine, weil das Modell
dann die Frist nennt, die es sieht, und die kürzere verschweigt.

Zwei Wege führen zur Auswahl, weil beide allein zu wenig finden: über
`applies_to` von den gefundenen Anforderungen her, und direkt im Text
der Frist. Auf „wann muss ich melden" passt der Text der Frist, nicht
der Text der Anforderung.

Dabei fiel die Stichwortsuche selbst auf. Sie arbeitet auf
Teilzeichenketten, und deutsche Flexion greift daneben:
„registrieren" steckt nicht in „Registrierung". Stichworte werden
jetzt auf sechs Zeichen gekürzt, und eine Stoppwortliste hält Wörter
wie „eine" draußen, die länger als drei Zeichen sind und trotzdem
nichts unterscheiden. Für den produktiven Einsatz bleibt die Empfehlung
im Modul bestehen: durch Embeddings ersetzen.

Behoben nebenbei: Die Bußgeldzeile stürzte ab, sobald ein Objekt
keinen numerischen Betrag führte. `'?'` lässt sich nicht mit
Tausendertrennzeichen formatieren. Heute führen alle 59 Objekte einen
Betrag, deshalb war der Fehler nie sichtbar.

### Neu: `/api/v2/deadlines`

Liefert den Fristenblock und zusätzlich `by_bam_id`, die Rückrichtung
Anforderung → Fristen. Diese Zuordnung steht bewusst nicht in der
Datenbank, sondern wird berechnet. Zwei gepflegte Richtungen laufen
auseinander, und genau das ist beim ISO-Katalog passiert.

### Entschieden: die ISO-Felder

Die Roadmap hatte diesen Punkt für eine Modellversion vorgemerkt, weil
das Datenmodell drei Felder für dieselbe Sache führte.

**`iso27001_2022.controls[].bam_ids` wird ab 2.1 erzeugt, nicht
gepflegt.** `build_iso_index.py` baut die Verweise aus den Objekten;
`validate_db.py` meldet eine Abweichung ab sofort als Fehler und nicht
mehr als Hinweis. Die 13 Controls, bei denen Katalog und Objekte
auseinanderliefen, sind damit erledigt, und zwar dauerhaft. Alle 93
Controls tragen jetzt mindestens einen Verweis.

**`iso27001_mapping` bleibt und ist als veraltet gekennzeichnet.** Das
Schema führt es mit `deprecated: true`. Entfernt wird es mit 2.2. Ein
Feld zu entfernen trifft Außenstehende; die Ankündigung gehört eine
Version vor die Entfernung.

### Geändert: Bezeichner

Die sechs Umbenennungen aus dem ID-Freeze sind angewandt:

| vorher | jetzt |
|---|---|
| `CRA-001-SECURITY-BY-DESIGN` | `CRA-001a-SECURITY-BY-DESIGN` |
| `CRA-002-CVD` | `CRA-002c-CVD` |
| `NIS2-021-NETZSEGMENTIERUNG` | `NIS2-901-NETZSEGMENTIERUNG` |
| `NIS2-090-UMSETZUNGSPLAN` | `NIS2-900-UMSETZUNGSPLAN` |
| `AIACT-090-OMNIBUS-FRIST` | `AIACT-900-OMNIBUS-FRIST` |
| `CROSS-INVENTAR` | `CROSS-INVENTAR-001` |

Fristen-IDs folgen demselben Muster und denselben Zusagen:
`FRIST-<REGULIERUNG>-<NUMMER><BUCHSTABE>-<SLUG>`, opak, nicht
wiederverwendet. Die Nummer folgt der Fundstelle; ab 900 bezeichnet sie
eine Frist ohne eigene Artikelnummer, etwa aus dem BSIG.

### Geprüfte Fundstellen

Jede Frist ist gegen den Rechtstext oder eine amtliche Fundstelle
geprüft, nicht aus dem Gedächtnis geschrieben. Dabei fiel unter
anderem auf, dass DORA Art. 25 entgegen verbreiteter Darstellung
**kein** Testintervall nennt; die Jahresfrequenz steht in Art. 24
Abs. 6 und gilt nur für Finanzunternehmen, die keine Kleinstunternehmen
sind.

| Quelle | Geprüft |
|---|---|
| § 32, § 33, § 39 BSIG | gesetze-im-internet.de, buzer.de |
| DORA Art. 19, 24, 25, 26 + Del. VO (EU) 2025/301 | springlex.eu, regulation-dora.eu |
| CRA Art. 13 Abs. 8, Art. 14, Art. 16 | gesetze.legal, cyber-regulierung.de |
| EU AI Act Art. 73 Abs. 2–4 und 10 | activemind.legal |
| DSGVO Art. 12 Abs. 3, Art. 33, Art. 34 | Verordnungstext |

### Behoben

- **`build_deadlines.py` war beim zweiten Lauf nicht wiederholbar.**
  Der neue Block wurde hinter `regulatory_change_management`
  eingesetzt, danach überschrieb der vorhandene `deadlines`-Schlüssel
  ihn wieder, weil er in der Schlüsselreihenfolge dahinter steht. Der
  Builder überspringt den alten Schlüssel jetzt.
- **Eine CSV mit zwei Tabellen ist keine CSV.** Ein erster Entwurf
  hängte die Fristen an dieselbe Datei an. Jeder Parser liest den
  zweiten Kopf als Datenzeile der ersten Tabelle. Die Fristen kommen
  jetzt als eigene Datei.
- **Der Umlautlauf aus 2.0.6 suchte unterscheidend nach Groß- und
  Kleinschreibung.** Deshalb fand er `aenderung`, nicht aber
  `Aenderung`. Übrig geblieben waren vier Stellen in
  `regulatory_change_management` und zwei Nachweisvorlagen
  (`TOM-Uebersicht nach Art. 32`, `Omnibus-Fristen-Uebersicht`). Alle
  sechs sind korrigiert.
- **`validate_db.py` prüft das ab 2.1 mit.** `check_umlaute` meldet
  mögliche ASCII-Umschriften als Fehler, unabhängig von der
  Schreibung. Wörter, in denen ae, oe oder ue zu Recht stehen
  („aufbauen", „Quellcode", „Steuerung"), stehen in einer Liste;
  Wörter, die bereits einen Umlaut tragen, werden übersprungen, weil
  eine Umschrift nie einen trägt. Auf ß wird bewusst nicht geprüft:
  „Prozess", „Asset", „muss" und „dass" sind zu häufig, als dass die
  Prüfung noch etwas aussagen würde.

### Mitzuentscheiden bleibt

`CROSS-BCM-001` führt im Feld `article` weiterhin „ISO 27001 A.17", eine
Nummer aus der Zählung von 2013. Nach `docs/IDENTIFIERS.md` Abschnitt 8
wäre das eine fachliche Korrektur am Feld, nicht an der ID.

---

## [2.0.6] – 2026-10-16 (nie ausgeliefert, enthalten in 3.0)

Modellversion unverändert 2.0. Das Datenmodell wurde nicht angefasst.
Dieses Release betrifft die Frage, wie BAM Core zum Anwender kommt,
und behebt zwei Fehler in der Referenzimplementierung.

### Behoben: ISO-Ansicht zeigte die Zählung von 2013

Mit 2.0.5 wurden Export und Compliance Trace auf
`iso27001_2022_controls` umgestellt, weil das Altfeld
`iso27001_mapping.controls` nur halb auf die Fassung 2022 migriert ist.
**Die ISO-Ansicht im Dashboard wurde dabei übersehen.** Sie las das
Altfeld weiter.

Die Folge war deutlicher als beim Export: Unter der Überschrift
„ISO 27001:2022 Annex A" standen **73 Nummern, die sämtlich aus der
Zählung von 2013 stammten** (A.12.4.1 statt 8.15). Keine davon existiert
im Annex A der Fassung 2022. Die Kachel meldete eine Abdeckung von
73 von 93 Controls; tatsächlich sind alle 93 zugeordnet.

Die Ansicht liest jetzt `iso27001_2022_controls` der Objekte. Aus dem
Katalog `iso27001_2022` kommen Titel und Abdeckungsgrad, was dort auch
gepflegt ist.

### Behoben: Dashboard war an Port 5000 gebunden

`API_BASE` zeigte bei jedem Aufruf über `localhost` fest auf
`http://localhost:5000`. Wer den Container auf einem anderen Port
betrieb, bekam ein leeres Dashboard ohne verwertbare Fehlermeldung. Die
Adresse ist jetzt relativ, sobald die Seite von einem Server kommt. Nur
beim Öffnen per `file://` bleibt der Rückfall auf Port 5000, und für
diesen Fall gibt es ab sofort die Einzeldatei.

### Neu: ISO-Controls als Einstieg

In der ISO-Ansicht lässt sich ankreuzen, welche Annex-A-Controls das
eigene ISMS bereits umsetzt. Daraus belegt BAM die daran hängenden
Prüffragen vor.

Das ist der praktische Teil von „Collect Once. Comply Many.": Wer nach
ISO 27001 zertifiziert ist, fängt die Gap-Analyse nicht bei null an.

- Die Vorbelegung setzt **immer auf „teilweise erfüllt" und nie auf
  „erfüllt"**. Ein ISO-Control ist ein starkes Indiz, aber selten
  deckungsgleich mit der regulatorischen Anforderung. Die Bewertung
  bleibt beim Anwender.
- Bereits beantwortete Prüffragen werden nicht überschrieben.
- Die Auswahl überdauert im Browser und steht in der Zustandsdatei.

### Behoben: Umlaute als ae, oe und ue in den Anforderungstexten

197 Textstellen in 15 der 59 Objekte trugen die ASCII-Umschrift statt
der Umlaute: „Verarbeitungstaetigkeiten", „regelmaessig (jaehrlich)",
„Pruefprozess fuer", „Bussgeldrahmen". Sichtbar war das überall, wo die
Texte hingehen: im Dashboard, im Export und auf Compliance Trace.

`fix_umlaute.py` setzt das um und ist absichtlich kein Suchen und
Ersetzen. Die Folgen ae, oe, ue und ss stehen im Deutschen sehr oft zu
Recht dort; „Prozess", „Asset", „neue", „Steuerung", „aktuell",
„Klasse" und „Voraussetzung" dürfen nicht angefasst werden. Das Skript
maskiert deshalb zuerst eine Liste geschützter Wortbestandteile,
behandelt die wenigen ß-Fälle einzeln und ersetzt erst danach.

Anschließend prüft es sein eigenes Ergebnis: Ein Umlaut neben bestimmten
Vokalen oder ein q ohne folgendes u weist auf eine falsche Ersetzung hin,
und das Skript bricht dann ab, statt die Datei zu schreiben. Beim Bauen
der Liste hat genau das sechs Fehler gefunden, darunter
„Speicherdauer" → „Speicherdaür" und „Quellcode" → „Qüllcode".

Nebenbei fiel ein Tippfehler in den Quelldaten auf: `gepruefr` statt
`geprueft`. Ebenfalls korrigiert.

Die Bezeichner sind nicht betroffen, die Struktur ist unverändert, und
`validate_db.py` läuft ohne Beanstandung. Bestehende Zitate und
Bewertungen bleiben gültig.

### Neu: Hinweis auf eine Unstimmigkeit im Datenmodell

`validate_db.py` vergleicht jetzt beide Richtungen der ISO-Zuordnung.
Bei 13 von 93 Controls nennt der Katalog `iso27001_2022.controls`
weniger BAM-Objekte, als die Objekte selbst über
`iso27001_2022_controls` beanspruchen; betroffen sind überwiegend
DSGVO-Objekte. Der Katalog ist also unvollständig, nicht falsch.

Das ist bewusst ein Hinweis und kein Fehler, und die Daten wurden nicht
angefasst. Welche Richtung gepflegt wird, ist eine Entscheidung für 2.1,
zusammen mit der Frage, ob `iso27001_mapping` entfällt.

### Neu: Einzeldatei-Fassung

`bam-core.html` ist eine autarke HTML-Datei von rund 350 kB:
herunterladen, doppelklicken, arbeiten. Kein Server, keine
Installation, keine Administratorrechte, keine Netzanfrage. Das
Datenmodell, die Schriften und die gesamte Logik stecken in der Datei.

Der Hintergrund ist eine Beobachtung, keine technische: Ein
Informationssicherheitsbeauftragter in einem Stadtwerk oder einer
Klinik bekommt auf einem verwalteten Rechner weder Python noch Docker
installiert. Für ihn war BAM Core bisher nicht erreichbar.

- `build_single.py` erzeugt die Datei aus `bam_dashboard.html` und
  `bam_database.json`. Das Skript arbeitet mit verankerten
  Ersetzungen und bricht ab, wenn eine Verankerung nicht genau einmal
  passt; eine Änderung am Dashboard fällt damit beim Bauen auf und
  nicht beim Anwender.
- `fonts/` enthält DM Sans und DM Mono unter der SIL Open Font
  License 1.1. Sie werden eingebettet, damit die Datei auch in
  abgeschotteten Netzen richtig aussieht.
- Der Export entsteht im Browser und hat **dieselben 22 Spalten** wie
  der Export der Server-Fassung. Nur die XLSX-Mappe entfällt, weil sie
  openpyxl auf der Serverseite braucht; CSV öffnet in Excel, der
  PDF-Bericht entsteht wie bisher über den Druckdialog.

### Neu: Betroffenheits-Check beim ersten Öffnen

Statt 59 Objekte über fünf Regulierungen zu zeigen, fragt die
Einzeldatei zuerst, was überhaupt zutrifft. Ein Handwerksbetrieb sah
bisher neun DORA-Objekte, die ihn nichts angehen.

Acht Fragen, dann ein Vorschlag für den Umfang, den der Anwender
ändern kann. **Fragen und Bewertungslogik stammen aus dem
Compliance-Stresstest auf brain-media.de**, damit beide Werkzeuge
nicht auseinanderlaufen.

Angepasst wurde dreierlei:

- Die Fragen zum Cyber Solidarity Act und zu ISO 42001 entfallen, weil
  es dazu keine BAM-Objekte gibt. Eine Antwort ohne Folge kostet nur
  Zeit.
- Eine Frage zu personenbezogenen Daten kommt hinzu, denn die DSGVO
  fehlt im Stresstest.
- **„Unsicher" wird anders gewertet.** Der Stresstest behandelt es wie
  „Nein". Hier entscheidet die Antwort nur darüber, ob Objekte
  eingeblendet werden, und da ist Einblenden die sichere Richtung: eine
  unsichere Antwort hebt „gering" auf „prüfen empfohlen". Das Ergebnis
  sagt, wo das geschehen ist, und nur dann.

Wer den Check nicht braucht, überspringt ihn und wählt direkt aus. Über
„Umfang" in der Kopfzeile geht es später direkt zur Auswahl.

Übergreifende Objekte kommen hinzu, sobald zwei Regulierungen gewählt
sind, weil sie erst dann etwas beschreiben. Der Umfang wirkt überall
gleichzeitig, auch im Export und in der ISO-Ansicht. Ausgeblendete
Objekte sind nicht gelöscht, und ihre BAM-IDs bleiben unter
`bam.brain-media.de` auflösbar.

### Neu: Zustandsdatei

Der Bewertungsstand lässt sich als `.bam.json` sichern und wieder
laden. Das Format ist flach, lesbar und trägt die Modellversion, den
Umfang, die Bewertungen, die angekreuzten ISO-Controls und den
Score-Verlauf.

Damit ist der Stand nicht mehr an einen Browser gebunden: er lässt
sich sichern, versionieren, einem Prüfer geben und zwischen
Einzeldatei und Container austauschen. Auf die Frage, wo die Daten
liegen, gibt es eine Antwort, die jeder Datenschutzbeauftragte
akzeptiert, nämlich in einer Datei auf dem eigenen Rechner.

Beim Laden werden abweichende Modellversionen und unbekannte BAM-IDs
benannt statt stillschweigend übergangen. Der Score-Verlauf wird
zusätzlich gefiltert: Weil er nun aus einer fremden Datei stammen kann,
werden Einträge ohne auswertbaren Score übersprungen, statt das
Diagramm mit NaN-Koordinaten unbrauchbar zu machen.

Dieses Format ist der Entwurf dessen, was mit 2.2 das dokumentierte
Zustandsformat wird. Siehe dazu die geänderte Roadmap: Der Zustand
wird ein Dateiformat und kein Datenbankschema.

### Geändert: Docker ohne Klonen und ohne Bauen

`compose.yml` lädt jetzt das fertige Image aus der GitHub Container
Registry, statt es aus dem Quelltext zu bauen. Damit genügt eine
einzige Datei:

```
docker compose up
```

Oder ganz ohne Datei:

```
docker run -p 127.0.0.1:5000:5000 ghcr.io/brainmediade/bam-core:2.0.6
```

- Das Volume für `bam_database.json` ist nicht mehr voreingestellt,
  weil es eine Datei neben `compose.yml` voraussetzte. Es steht
  auskommentiert bereit.
- `compose.dev.yml` baut aus dem Quelltext, für die Weiterentwicklung.
- `.github/workflows/release.yml` veröffentlicht das Image beim Setzen
  eines Tags für `linux/amd64` **und** `linux/arm64`. Ohne arm64
  müsste Docker Desktop auf Apple Silicon emulieren.
- Derselbe Lauf baut die Einzeldatei, prüft vorher das Datenmodell und
  hängt `bam-core.html` an das Release. Eine fehlerhafte Datenbasis
  darf nicht als Einzeldatei ausgeliefert werden, denn dort fällt sie
  niemandem mehr auf.

Die Portbindung bleibt auf `127.0.0.1`. BAM Core 2.0.x kennt weder
Authentifizierung noch Mandanten und gehört nicht ungeschützt ins Netz.

### Drei Lieferformen, ein Modell

| Form | Für wen | Aufwand |
|---|---|---|
| `bam-core.html` | alle, auch ohne Installationsrechte | Doppelklick |
| Container | IT-Abteilungen, mehrere Nutzer an einem Server | ein Befehl |
| API und Daten-URLs | wer BAM einbaut | Entwicklerarbeit |

Alle drei lesen dasselbe `bam_database.json` und erzeugen dieselben 22
Spalten. Die Zustandsdatei ist zwischen ihnen austauschbar.

---

## [2.0.5] – 2026-10-15 (nie ausgeliefert, enthalten in 3.0)

Modellversion unverändert 2.0, der Modellstand rückt auf 2026-10-15. Die
Bezeichner sind nicht betroffen, bestehende Zitate bleiben gültig.

### Behoben: ISO-27001-Zuordnung zeigte teils die Zählung von 2013

Das Datenmodell führt zwei Felder nebeneinander. `iso27001_mapping.controls`
ist nur halb auf ISO/IEC 27001:2022 migriert: 35 Objekte tragen dort noch die
Annex-A-Nummern von 2013 (A.12.4.1, A.15.1.1), 30 die der Fassung 2022, bei
sechs steht beides im selben Objekt. Das Feld `iso27001_2022_controls` ist
dagegen bei allen 59 Objekten sauber in der Zählung 2022 gefüllt.

Export und Compliance Trace haben bis einschließlich 2.0.4 das Altfeld gelesen
und als „ISO 27001:2022" beschriftet. Beide greifen jetzt auf
`iso27001_2022_controls` zu; `iso27001_mapping` liefert nur noch die
Abdeckungsangabe.

- `bam_export.py` und `build_ids.py` auf das maßgebliche Feld umgestellt.
- Neue Spalte **ISO-Abdeckung** im Arbeitspapier, damit vollständige und
  teilweise Abdeckung unterscheidbar bleiben. Der Export hat damit 22 Spalten.
- `iso27001_mapping` bleibt vorerst erhalten und ist im Schema als Altfeld
  gekennzeichnet. Ob es entfällt, wird mit 2.1 entschieden; ein Feld zu
  entfernen trifft Außenstehende.

### Behoben: uneinheitliche Schreibweisen im Datenmodell

- `DSGVO-037-DSB` führte den Aufwand als `niedrig` statt `gering`.
- Sechs Objekte schrieben die Abdeckung als `vollstaendig` ohne Umlaut.

Beide Werte sind jetzt im Schema als Aufzählung festgelegt und können nicht
erneut auseinanderlaufen.

### Neu: JSON Schema und CI-Prüfung

- `schema/bam-database.schema.json` beschreibt das Datenmodell vollständig,
  einschließlich der zulässigen Werte, des ID-Musters und der Lebenszyklusfelder.
- `validate_db.py` prüft gegen das Schema und zusätzlich die Regeln, die ein
  Schema nicht ausdrücken kann: Eindeutigkeit der Bezeichner, Zusammenhang von
  Präfix und Regulierung, `score` gleich `likelihood` plus `impact`,
  Auflösbarkeit aller Verweise aus ISO-Katalog und Regulatory Change Management.
- `.github/workflows/validate.yml` führt beides bei jeder Änderung an Daten,
  Schema oder Prüfskript aus und erzeugt Compliance Trace probeweise.

Damit sind die Zusagen aus `docs/IDENTIFIERS.md` maschinell durchgesetzt. Ein
Schema, das nicht erzwungen wird, ist nach wenigen Monaten falsch.

`jsonschema` ist optional. Fehlt das Paket, laufen die semantischen Prüfungen
weiter und das Skript sagt, was übersprungen wurde.

### Neu: versionierte Daten-URLs

`build_ids.py` legt zusätzlich an:

| Adresse | Inhalt |
|---|---|
| `/data/index.json` | Verzeichnis der verfügbaren Modellversionen |
| `/data/2.0/bam_database.json` | Das Modell in genau diesem Stand |
| `/data/2.0/bam-database.schema.json` | Das zugehörige Schema |
| `/data/latest/…` | Verweis auf den aktuellen Stand |

Damit kann ein fremdes System BAM beziehen, ohne das Repository anzufassen,
und sich auf eine Version festlegen.

### Behoben: falsche Fundstellen bei DORA und EU AI Act

Sechs Objekte verwiesen auf Artikel, die etwas anderes regeln als das Objekt
beschreibt. Nach `docs/IDENTIFIERS.md` ändern sich dabei nur die Felder
`article` und `requirement.source`; die Bezeichner bleiben unverändert, und
bestehende Bewertungen bleiben gültig.

| Objekt | bisher | jetzt | Grund |
|---|---|---|---|
| `DORA-018-MELDUNG` | Art. 17-18 | **Art. 19-20** | Die Meldung schwerwiegender Vorfälle steht in Art. 19, die Harmonisierung von Inhalt und Vorlagen in Art. 20. Art. 18 ist die Klassifizierung. |
| `DORA-026-DRITTPARTEI` | Art. 26-28 | **Art. 28-30** | Art. 26 ist das erweiterte Testen mittels TLPT. Das Drittparteienkapitel beginnt bei Art. 28, die Vertragsbestimmungen stehen in Art. 30. |
| `DORA-030-REGISTER` | Art. 28-30 | **Art. 28 Abs. 3** | Die Pflicht zum Informationsregister steht dort. Die Überschneidung mit `DORA-026-DRITTPARTEI` entfällt damit. |
| `AIACT-062-MELDUNG` | Art. 62 + Art. 74 | **Art. 73** | Art. 62 regelt Maßnahmen für KMU und Start-ups. Die Meldung schwerwiegender Vorfälle steht in Art. 73. |
| `CROSS-INCIDENT-001` | … DORA Art. 17-18 … AI Act Art. 62 | **… DORA Art. 19-20 … AI Act Art. 73** | Dieselben beiden Fehler in der zusammengesetzten Fundstelle. |
| `CROSS-LIEFERKETTE-001` | … DORA Art. 26-28 … | **… DORA Art. 28-30 …** | wie bei `DORA-026-DRITTPARTEI`. |

Zusätzlich zeigten die Querverweise in `NIS2-023-MELDUNG` und
`AIACT-062-MELDUNG` auf DORA Art. 17, also auf den Behandlungsprozess statt
auf die Meldepflicht. Beide verweisen jetzt auf Art. 19.

`DORA-024-TESTS` mit Art. 24-26 wurde mitgeprüft und ist korrekt.

### Offen

- **`DORA-017-KLASSIFIZIERUNG`** behält Art. 17-18. Die Fundstelle trägt, weil
  das Objekt Behandlungsprozess und Klassifizierung abdeckt. Der
  Anforderungstext greift mit „strukturierte Meldepflichten mit definierten
  Fristen" allerdings auf Art. 19 vor, was zum Nachbarobjekt gehört.
- **`AIACT-062-MELDUNG`** nennt im Anforderungstext die *Betreiber*, Art. 73
  verpflichtet jedoch die *Anbieter*. Die Betreiberseite ist in Art. 26
  geregelt. Zu entscheiden ist, ob der Text auf Anbieter umgestellt oder die
  Fundstelle um den einschlägigen Absatz aus Art. 26 ergänzt wird.


---

## [2.0.4] – 2026-10-07

Modellversion unverändert 2.0. Das Datenmodell wurde nicht angefasst.

### Neu: Bericht und Druckansicht

Neben dem Arbeitspapier aus 2.0.3 gibt es jetzt eine Dokumentfassung
für Leitungsorgan, Ablage und Prüfer.

- Schaltfläche **Bericht drucken (PDF)** im Reiter Export. Sie erzeugt
  Deckblatt, Zusammenfassung je Regulierung und die Feststellungen als
  Fließtext, nach Risikoscore absteigend, dazu eine Liste der noch
  nicht bewerteten Prüffragen.
- Eigenes Druck-Stylesheet (A4, Seitenumbrüche vor jedem Abschnitt,
  keine umbrochenen Einzelpositionen). Das PDF entsteht über den
  Druckdialog des Browsers; es wird **keine PDF-Bibliothek** benötigt.
- Der Bericht ist bewusst kein ausgedrucktes Tabellenblatt. Die
  21-spaltige Matrix bleibt dem Export in CSV und XLSX vorbehalten,
  der serverseitige Berichtsgenerator kommt mit 2.4.
- Der Erfüllungsgrad wird als Untergrenze ausgewiesen, solange nicht
  alle Prüffragen bewertet sind.

### Neu: Container-Image

- `Dockerfile`, `compose.yml`, `.dockerignore` und `requirements.txt`.
  `docker compose up` genügt, danach ist das Dashboard unter
  `http://localhost:5000` erreichbar.
- Im Container läuft waitress statt des Flask-Entwicklungsservers, der
  Prozess läuft nicht als root, und ein Healthcheck prüft
  `/api/v2/meta`.
- `bam_database.json` ist als Volume eingebunden, sodass ein eigener
  Modellstand ohne Neubau des Images verwendet werden kann.
- Der Port ist in `compose.yml` bewusst auf `127.0.0.1` gebunden. BAM
  Core 2.0.x kennt weder Authentifizierung noch Mandanten und gehört
  nicht ungeschützt ins Netz.

### Geändert

- Das Dashboard lädt beim Start zusätzlich `/api/v2/meta`, damit
  Modellversion und Modellstand im Bericht erscheinen.

---

## [2.0.3] – 2026-10-07

Modellversion unverändert 2.0. Das Datenmodell wurde nicht angefasst,
alle BAM-IDs bleiben gültig, bestehende Zitate und der DOI der
Modellversion 2.0 sind davon nicht betroffen.

### Neu: Export der Gap-Analyse

Ergebnisse lassen sich jetzt in einer Form ausgeben, die in
Audit-Arbeitspapieren weiterverwendbar ist.

- Neues Modul `bam_export.py` mit den Formaten CSV, XLSX und JSON.
- Neuer Endpunkt `POST /api/v2/export/gap`. Der Bewertungsstand wird im
  Request übergeben; der Endpunkt ist zustandslos und speichert nichts.
  `POST` bedeutet hier "Daten mitgeben", nicht "Daten anlegen".
- Neuer Endpunkt `GET /api/v2/export/gap` liefert dasselbe
  Arbeitspapier ohne Bewertung, also eine leere Vorlage.
- Neuer Endpunkt `GET /api/v2/export/formats` nennt die Formate, die
  die jeweilige Installation ausliefern kann.
- Neuer Reiter **Export** im Dashboard, mit Feldern für Organisation,
  bewertende Stelle und Anmerkung sowie der Option, nur Feststellungen
  auszugeben. Ist der API-Endpunkt nicht erreichbar, erzeugt das
  Dashboard ersatzweise eine CSV im Browser.

Das Arbeitspapier umfasst 21 Spalten: Identifikation, Anforderung mit
Fundstelle, Prüffrage, Bewertung, Feststellung, Priorität, Risikoscore,
Bußgeldrahmen, Maßnahme mit Aufwandsschätzung in Personentagen,
Zeithorizont, Control, Nachweisart, ISO-27001-Zuordnung, Querverweise
und die dauerhafte Adresse des Bezeichners.

Die XLSX-Mappe enthält zusätzlich ein Deckblatt mit Organisation,
bewertender Stelle, Exportzeitpunkt und Modellstand sowie eine
Zusammenfassung je Regulierung mit Erfüllungsgrad. Die Punktlogik
entspricht der des Dashboards: erfüllt zählt 1, teilweise erfüllt 0,5,
nicht erfüllt 0, bezogen auf alle Objekte mit Prüffrage.

### Geändert

- `GET /api/v2/meta` gibt zusätzlich `version` und `released` zurück.
- `bam_database.json` führt die Felder `version` und `released`, damit
  Modellversion und Modellstand nicht mehr aus `schema_version`
  abgeleitet werden müssen.

### Abhängigkeiten

- XLSX benötigt `openpyxl`. Fehlt das Paket, antwortet der Endpunkt mit
  einem Hinweis und `501`; CSV und JSON funktionieren unverändert.

---

## [2.0.2] – 2026-09-09 und [2.0.1] – 2026-09-08

Technische Re-Releases ohne inhaltliche Änderung gegenüber 2.0. Sie
wurden angelegt, damit die Zenodo-Verknüpfung greift und ein DOI
vergeben wird; das ursprüngliche 2.0-Release lag vor der Aktivierung.

---

## [2.0] – 2026-09-08

Modellversion 2.0.

### Neu

- **Regulatory Change Management.** Änderungsvorgänge werden als eigene
  Einträge geführt, mit Lebenszyklus, Delta-Einordnung und Berechnung
  der betroffenen Objekte.
- **ISO/IEC 27001:2022 Control-Mapping** über alle 93 Controls des
  Annex A.
- **Lebenszyklusfelder** je Objekt: `lifecycle`, `valid_from`, sowie
  `superseded_by` und `supersedes`, wo einschlägig.
- **`docs/IDENTIFIERS.md`** mit den verbindlichen Zusagen zu Aufbau,
  Stabilität und Zitierweise der BAM-IDs.
- **`CITATION.cff`** und **`.zenodo.json`**, damit das Modell zitierfähig
  ist und je Modellversion einen DOI erhält.
- **`build_ids.py`** erzeugt Compliance Trace, die auflösbaren Seiten
  unter `bam.brain-media.de/id/<BAM-ID>`, menschenlesbar und als JSON.

### Einmalige ID-Normalisierung

Diese sechs Bezeichner wurden vor Inkrafttreten der Stabilitätszusage
angepasst. Es ist die letzte Umbenennung; künftige Änderungen an
Objekten erzeugen neue IDs mit `supersedes`.

| bisher | neu | Grund |
|---|---|---|
| `CRA-001-SECURITY-BY-DESIGN` | `CRA-001a-SECURITY-BY-DESIGN` | Symmetrie zu `CRA-001b`; ohne Buchstabe wäre die Vorschrift als Ganzes gemeint |
| `CRA-002b-CVD` | `CRA-002c-CVD` | Der Buchstabe in der ID widersprach der Fundstelle Anh. I §2c |
| `NIS2-021-NETZ` | `NIS2-901-NETZSEGMENTIERUNG` | Fasst §2e und §2i zusammen, ist damit eine eigene Ableitung ohne Fundstelle |
| `NIS2-090-PLAN` | `NIS2-900-UMSETZUNGSPLAN` | `090` war ein Zähler, keine Artikelnummer |
| `AIACT-090-OMNIBUS-FRIST` | `AIACT-900-OMNIBUS-FRIST` | wie vor |
| `CROSS-DSGVO-VVT-ROPA` | `CROSS-INVENTAR-001` | Bricht das Muster `CROSS-<THEMA>-<LFDNR>` |

Unverändert bleiben 53 Bezeichner. `NIS2-021-DOKU` behält seine Form,
weil die fehlende Buchstabenangabe hier Bedeutung trägt: Das Objekt
bezieht sich auf Art. 21 Abs. 2 insgesamt.

### Zu prüfen

Bei vier Objekten stand eine fachliche Prüfung der Fundstelle im Feld
`article` aus, dazu die Vereinheitlichung der Control-Nummern in
`iso27001_mapping`. Beides ist mit 2.0.5 erledigt.

---

## [1.x] – bis 2026-08

Frühere Stände ohne durchgehende Versionierung. Die Stabilitätszusage
für Bezeichner gilt ab Modellversion 2.0.

---

## Geplant

Siehe [`ROADMAP.md`](ROADMAP.md). Die Roadmap nennt bewusst keine
Termine, sondern eine Reihenfolge.
