# Roadmap

Diese Roadmap beschreibt die Entwicklungsrichtung von BAM Core. Sie
nennt bewusst **keine Termine**, sondern eine Reihenfolge.

Der Grund: Die Prioritäten von BAM ergeben sich nicht aus einer
internen Planung, sondern aus einer externen Uhr. Die Meldepflichten
des Cyber Resilience Act sind am 11.09.2026 anwendbar geworden, seine
Hauptpflichten greifen am 11.12.2027. Die Hochrisiko-Fristen des EU AI
Act laufen nach der Omnibus-Staffelung am 02.12.2027 und am 02.08.2028
aus, die Nachweispflichten nach dem neugefassten BSIG bis Ende 2028.
Was in dieser Liste oben steht, steht dort, weil ein Gesetz es dorthin
gestellt hat.

Stand: Modellversion 3.0.1 (Release 3.2.1). Die Releases 2.0.5, 2.0.6 und die
Modellversion 2.1 wurden gebaut, aber nie ausgeliefert; ihre Inhalte
stecken in 3.0. Der letzte veröffentlichte Stand war 2.0.4.

---

## Aktueller Stand (3.0)

- 59 BAM-Objekte über NIS-2, DORA, CRA, EU AI Act, DSGVO und
  Cross-Framework-Verknüpfungen
- 31 geprüfte Fristen in 6 Meldeketten, mit Ereigniskatalog und
  Kopplung an das Regulatory Change Management
- Kanon und Zustand getrennt: Der Kanon beschreibt den Rechtsakt, eine
  eigene Zustandsdatei den Stand einer Organisation
- Nachweise als eigene Objekte mit N:M-Beziehung zu den Anforderungen,
  Ablage über WebDAV, append-only Historie
- ISO/IEC 27001:2022 Control-Mapping über alle 93 Controls (74 Prozent
  Abdeckung), Katalogverweise werden erzeugt statt gepflegt
- Regulatory Change Management mit Lifecycle, Delta-Einordnung und
  Berechnung der betroffenen Objekte
- Stabile, dauerhaft auflösbare BAM-IDs unter
  [bam.brain-media.de](https://bam.brain-media.de/) (Compliance Trace)
- Lokale REST-API (lesend), Single-User-Dashboard, RAG-Anbindung

---

## Grundlage: Stabilität der Bezeichner und festgehaltene Entscheidungen

Zwei Dokumente tragen die Entwicklung: [docs/IDENTIFIERS.md](docs/IDENTIFIERS.md)
sagt zu, dass Bezeichner stabil bleiben, und
[docs/ENTSCHEIDUNGEN.md](docs/ENTSCHEIDUNGEN.md) hält fest, welche
Festlegungen gelten, warum, und was sie kosten. Eine Entscheidung ohne
Preis ist dort keine Entscheidung, sondern ein Wunsch.


Dieser Punkt steht vor allen Funktionen, weil alles Weitere darauf
aufsetzt. Er ist mit 2.0 eingelöst.

Für Schwachstellen gibt es CVE, für Fehlerklassen CWE, für
Angriffstechniken ATT&CK. Für regulatorische Anforderungen gab es
keinen etablierten Bezeichner. Es fehlte eine gemeinsame Sprache für
"die Anforderung, die NIS-2 Art. 21 Abs. 2 Buchst. d und DORA Art. 28
gleichzeitig abdeckt".

Seit 2.0 gilt verbindlich:

- `bam_id` ist stabil und wird nicht wiederverwendet.
- Ersetzte Objekte werden über `superseded_by` gekennzeichnet, nicht
  gelöscht.
- Jede Version führt im `CHANGELOG.md` neue, geänderte und ersetzte
  IDs einzeln auf.
- Änderungen am Schema erhöhen `schema_version`.
- Jede Objekt-ID ist über eine dauerhafte URL auflösbar.
- Jede Minor-Version wird archiviert und mit einem DOI versehen.

Die vollständigen Zusagen stehen in
[`docs/IDENTIFIERS.md`](docs/IDENTIFIERS.md).

---

## Zugänglichkeit: erledigt mit den Releases 2.0.3 bis 3.0

Diese Punkte hingen an keiner Modellversion. Sie wurden vorgezogen,
weil sie die Hürde senken, BAM überhaupt einzusetzen oder dagegen zu
bauen. Ohne sie bliebe jede weitere Funktion für Außenstehende schwer
erreichbar.

Der Maßstab dabei ist nicht, was technisch möglich ist, sondern wie
viel ein Anwender tun muss, bevor er das erste Mal etwas sieht.

### Export der Gap-Analyse — erledigt mit 2.0.3

Ergebnisse kommen aus BAM heraus, in einer Form, die in
Audit-Arbeitspapieren weiterverwendbar ist: CSV, XLSX und JSON über
`/api/v2/export/gap` und einen eigenen Reiter im Dashboard.

Der Vorläufer des Reportings aus 3.2. Dort kommt die serverseitige
Erzeugung prüffähiger Dokumente dazu.

### Container-Image und Druckansicht — erledigt mit 2.0.4

Der Einstieg setzte zuvor einen Repository-Klon, eine Python-Umgebung
und einen manuellen Start voraus. `docker compose up` ersetzt das. Das
war weniger eine Funktion als eine Entscheidung darüber, wie viele
Leute BAM je ausprobieren.

Dazu eine Druckansicht, die aus dem Bewertungsstand ein Dokument macht
statt eines ausgedruckten Tabellenblatts: Deckblatt, Zusammenfassung
und Feststellungen als Fließtext. Das PDF entsteht über den
Druckdialog des Browsers, ohne zusätzliche Bibliothek. Der
serverseitige Berichtsgenerator bleibt 3.2 vorbehalten.

### JSON Schema mit CI-Validierung — erledigt mit 2.0.5

Aus der nationalen Umsetzungsebene vorgezogen. Das Schema ist keine
Dokumentationsaufgabe, sondern
die Voraussetzung dafür, dass jemand anderes gegen BAM entwickeln kann,
ohne sich die Struktur aus den Daten zu erschließen.

`validate_db.py` prüft gegen das Schema und zusätzlich die Regeln, die
ein Schema nicht ausdrückt, und läuft als GitHub Action bei jedem
Commit. Ein nicht erzwungenes Schema ist nach wenigen Monaten falsch.

### Versionierte Daten-URLs — erledigt mit 2.0.5, ausgeliefert mit 3.0

Das Modell liegt unter `bam.brain-media.de/data/<version>/`, dazu
`/data/latest/` als Verweis auf den aktuellen Stand und
`/data/index.json` als Verzeichnis. Das Schema wird mit ausgeliefert.

### Einzeldatei und Container ohne Klonen — erledigt mit 2.0.6, ausgeliefert mit 3.0

`bam-core.html` ist eine autarke Datei: herunterladen, doppelklicken,
arbeiten. Kein Server, keine Installation, keine
Administratorrechte, keine Netzanfrage. Damit ist BAM Core auch dort
einsetzbar, wo niemand Software installieren darf.

`docker compose up` lädt jetzt ein fertiges Image, statt es zu bauen.
Eine einzelne `compose.yml` genügt, und `docker run` kommt ohne jede
Datei aus.

Daraus ergeben sich drei Lieferformen desselben Modells:

| Form | Für wen | Aufwand |
|---|---|---|
| `bam-core.html` | alle, auch ohne Installationsrechte | Doppelklick |
| Container | IT-Abteilungen, mehrere Nutzer an einem Server | ein Befehl |
| API und Daten-URLs | wer BAM einbaut | Entwicklerarbeit |

Die Einzeldatei führt beim ersten Öffnen den Betroffenheits-Check durch
und blendet aus, was nicht zutrifft. Wer nicht unter DORA fällt, soll
die neun DORA-Objekte nicht sehen. Fragen und Bewertung stammen aus dem
Compliance-Stresstest auf brain-media.de, damit beide Werkzeuge nicht
auseinanderlaufen.

Dazu lassen sich umgesetzte ISO-27001-Controls ankreuzen; daraus werden
die zugehörigen Prüffragen vorbelegt. Damit ist ein bestehendes ISMS
ein Einstieg in BAM und nicht nur eine Zuordnungstabelle.

---

## Fristenmanagement — erledigt mit 2.1, ausgeliefert mit 3.0

Fristen sind eigenständige Objekte im Block `deadlines`. Er führt 31
geprüfte Fristen, 6 Meldeketten und einen Katalog von 22 Ereignissen.
Jede Frist nennt ihre Fundstelle und das Datum, an dem sie geprüft
wurde.

| Typ | Anzahl | Bedeutung | Beispiel |
|---|---|---|---|
| `event_triggered` | 23 | Startet mit einem Ereignis, nicht mit einem Datum | 24h/72h/1 Monat nach NIS-2 Art. 23 |
| `statutory` | 5 | Fester Stichtag aus dem Rechtsakt | CRA Art. 14 seit 11.09.2026 |
| `recurring` | 3 | Wiederkehrende Pflicht | TLPT-Zyklus, DORA Art. 26 Abs. 1 |
| `derived` | 0 | Selbst gesetztes Zieldatum | gehört in das Zustandsformat |

Der wichtigste Typ ist `event_triggered`. Meldefristen sind kein
Kalender, sondern eine Stoppuhr: Sie starten mit der Kenntniserlangung
und laufen in Stunden. BAM Core bildet diese Ketten als Ablauf ab,
nicht als Termin.

Damit das rechenbar wird, benennt der Ereigniskatalog die Startpunkte
einmal zentral, und eine Stufe, die den Anker der nächsten erzeugt,
sagt das über `produces_event`. Erst dadurch lässt sich aus einer Kette
ein Zeitplan machen statt einer Liste von Zahlen.

**Zwei Uhren gleichzeitig.** Der schwierigste Fall ist DORA: Die
Erstmeldung ist spätestens vier Stunden nach der Einstufung als
schwerwiegend fällig und zugleich spätestens 24 Stunden nach Kenntnis
des Vorfalls. Das Feld `trigger.cap` bildet die zweite Uhr ab.

Fristen sind an `regulatory_change_management` gekoppelt. Die beiden
Hochrisiko-Stichtage des EU AI Act tragen `previous_date` und
`change_ref`; der Omnibus-Eintrag verschiebt die Frist damit, statt ihr
zu widersprechen.

Im Dashboard steht unter **Fristen** die Meldeuhr: Zeitpunkte der
Ereignisse eintragen, Kette mit absoluten Zeitpunkten und Restlaufzeit
ablesen. In der Einzeldatei ebenso, dort ohne jede Netzanfrage.

**`derived` bleibt im Kanon leer.** Ein Zieldatum beschreibt eine
Organisation, keinen Rechtsakt. Es gehört in das Zustandsformat aus
3.0. Der Typ ist dokumentiert, damit das Zustandsformat darauf
verweisen kann.

### Die ISO-Felder — entschieden mit 2.1, ausgeliefert mit 3.0

Das Datenmodell führte drei Felder für dieselbe Sache. Entschieden ist:

| Feld | Entscheidung |
|---|---|
| `iso27001_2022_controls` je Objekt | bleibt maßgeblich, Zählung 2022 |
| `iso27001_2022.controls[].bam_ids` | wird erzeugt (`build_iso_index.py`), nicht mehr gepflegt |
| `iso27001_mapping` | als veraltet gekennzeichnet, entfällt mit 3.2 |

Die 13 Controls, bei denen Katalog und Objekte auseinanderliefen, sind
damit dauerhaft erledigt: `validate_db.py` meldet eine Abweichung ab
2.1 als Fehler, und die CI prüft den Stand bei jeder Änderung. Alle 93
Controls tragen jetzt mindestens einen Verweis.

Ein Feld zu entfernen trifft Außenstehende, deshalb die Ankündigung
eine Version vor der Entfernung.

---

## Zustandswende — erledigt mit 3.0

Der Kanon beschreibt ab 3.0 nur noch den Rechtsakt. Der Stand einer
Organisation steht in einer eigenen Datei nach
`schema/bam-state.schema.json`.

Was dort liegt: Bewertung je `bam_id` mit Begründung,
Verantwortlichem und Zieldatum, Nachweisinstanzen mit URI, Prüfsumme
und Gültigkeitszeitraum, Fristenzustand einschließlich des
selbst gesetzten Zieldatums, laufende Vorfälle mit den Zeitpunkten
ihrer Ereignisse und den tatsächlichen Abgaben, und eine append-only
Historie.

**Der Bruch, der die Hauptversion begründet:** Das Feld `status`
entfällt im Kanon. Es führte eine Bewertung in einer Datei, die frei
lizenziert und mit einer DOI zitiert wird; alle 59 Objekte standen auf
`ausstehend`. Wer dort seinen Stand hinterlegte, verlor ihn beim
nächsten Modell-Update.

**Der Zustand ist eine Datei, keine Datenbank.** Sichern heißt
kopieren. Das ist die Festlegung, die das Leitziel „für jedermann
betreibbar" trägt, und sie kostet gleichzeitige Schreibzugriffe. Die
Begründung und der Preis stehen in
[docs/ENTSCHEIDUNGEN.md](docs/ENTSCHEIDUNGEN.md).

**Nachweise werden referenziert, nicht gespeichert.** Ein
Nachweisobjekt trägt URI und Prüfsumme; die Datei bleibt beim
Betreiber. Die Anbindung ist generisch über WebDAV vorgesehen und
funktioniert damit mit Nextcloud, ownCloud, Seafile und SharePoint
gleichermaßen. BAM wird ausdrücklich kein Dokumentenmanagement.

Ein Nachweis belegt mehrere Anforderungen. Damit gilt „Collect Once.
Comply Many." auch für den Nachweis und nicht nur für die
Anforderung: Ein Berechtigungsreview belegt gleichzeitig Pflichten aus
NIS-2, DORA und ISO 27001.

**Prüfintervalle stehen nicht im Kanon.** Für die meisten
Nachweisarten nennt kein Rechtsakt eines. Wo doch, führt es das
Fristenmodell als `recurring`, und das Nachweisobjekt verweist darauf.
Ein Intervall aus eigener Festlegung sagt das auch so.

`validate_state.py` prüft eine Zustandsdatei gegen Schema und Kanon
und nennt drei Dinge, die ein Schema nicht sieht: eine Bewertung
„erfüllt" ohne Nachweisverweis ist eine Selbstauskunft, ein
abgelaufener Nachweis ist eine Lücke, und eine Meldung nach
Fristablauf ist ein Befund.

---

## Als Nächstes

### Schreibende Zustands-API — erledigt mit Release 3.1.0

Die Modellversion bleibt dabei 3.0. Geändert hat sich die
Implementierung, nicht der Kanon, deshalb gibt es dafür keine neue
DOI und keine Zitation, die nachgezogen werden müsste.

3.0 hat Kanon und Zustand getrennt, aber geschrieben wurde der Zustand
weiter im Browser. Für die Einzeldatei ist das stimmig, für eine
Betriebsumgebung trug die Trennung damit nicht: Zwei Browser führten
zwei Stände, und ein abgelaufener Nachweis fiel niemandem auf,
solange niemand exportierte.

Seit 3.1.0 nimmt die API den Zustand entgegen und legt ihn als Datei
ab, unter einer Dateisperre, atomar ausgetauscht und bei jedem
Schreibzugriff gegen das Schema geprüft. Ohne beschreibbares
Zustandsverzeichnis arbeitet das Dashboard weiter wie vorher; die
Einzeldatei bleibt unberührt.

Damit steht auch die Voraussetzung für die OpenAPI-Spezifikation, die
weiter unten als erwogen geführt wird.

### 3.2 Mandantenfähigkeit

Mehrere Organisationen, Rollen (Owner, Reviewer, Auditor),
Freigabeworkflow, revisionssicheres Protokoll. Die Schwelle vom
Einzelplatzwerkzeug zum mehrbenutzerfähigen System.

Diese Version braucht einen anderen Speicher als eine Datei, weil
gleichzeitige Schreibzugriffe damit nicht gehen. Das ist eine eigene
Entscheidung mit eigenem Preis und deshalb eine eigene Version, siehe
E-6 in [docs/ENTSCHEIDUNGEN.md](docs/ENTSCHEIDUNGEN.md).

Sie bleibt eine Erweiterung für den, der sie braucht, und wird keine
Voraussetzung für den, der nur wissen will, wo er steht.

### 3.3 Reporting

Erzeugung prüffähiger Dokumente aus Kanon und Zustand zusammen. Erst
mit dem Zustand aus 3.0 ist das möglich, denn ein Bericht ohne
Bewertungsstand ist eine Inhaltsangabe des Modells.

- Anwendbarkeitserklärung (Statement of Applicability) aus dem
  ISO-27001-Mapping
- Managementbericht für das Leitungsorgan
- Maßnahmenplan mit Aufwandsschätzung und Priorisierung nach Risiko
  pro Personentag
- Prüferpaket mit Anforderung, Nachweisverweis und Änderungshistorie

Zusätzlich wird `book_reference` von der reinen Titelangabe auf eine
Kapitelzuordnung erweitert, damit Berichte auf die erläuternde Stelle
verweisen können statt auf den Gesamttitel.

---

## Später

### 3.4 Nationale Umsetzungsebene

BAM bildet NIS-2 heute auf EU-Artikelebene ab. Geprüft wird in
Deutschland gegen das neugefasste BSI-Gesetz. Die Fristen aus 3.0
führen die nationale Fundstelle bereits im Feld `national_basis`;
geplant ist dasselbe für die Anforderungsobjekte.

Reihenfolge bei der Framework-Erweiterung: BSIG vor vollständiger
ISO-27001-Abdeckung vor ISO 42001 vor BSI IT-Grundschutz vor
ISO 22301. Aufsichtsrechtliche Anforderungen aus MaRisk und BAIT sind
als eigener Zweig vorgemerkt, weil sie sich großflächig mit NIS-2,
DORA und ISO 27001 überschneiden und damit gut in die
Cross-Framework-Logik passen.

### BAM Infrastructure

Eine vollständige Einplatz-Umgebung als Container: BAM Core, der
Zustandsspeicher und die Nachweisablage in einer compose-Datei, ein
Befehl. Eigenes Repository, eigene Versionsfolge, der Kanon bleibt
unberührt.

Der Gegenstand ist nicht ein weiteres Werkzeug, sondern die
Betriebsart. BAM Core ist ein Datenmodell mit Referenzimplementierung;
BAM Infrastructure ist die Antwort auf die Frage, wie man das
betreibt, ohne ein Betriebsteam zu haben.

Erwogen als Bestandteil: Wazuh als Quelle technisch erhobener
Nachweise und eine Automatik zur Erfassung der internen
Infrastruktur. Beides gehört in die Infrastruktur, nicht in den
Kanon, denn beides beschreibt eine Organisation.

---

## Erwogen, noch nicht entschieden

- **Nextcloud-Integration.** Eine schlanke App, die BAM in eine
  bestehende Nextcloud-Instanz einbindet und deren Anmeldung
  durchreicht. Die Voraussetzung dafür steht seit 3.0: Der Zustand
  liegt getrennt vom Kanon, und die Nachweisablage ist über WebDAV
  generisch angebunden. Eine geteilte Installation braucht dann noch
  den Zustand je Benutzer, also 3.2. Die tiefere Verzahnung, also
  Nachweise aus Files, Maßnahmen in Deck und Fristen im Kalender, wäre
  ein weiterer Schritt danach.
- **Maschinenlesbarer Änderungsfeed.** Die Einträge aus
  `regulatory_change_management` als eigene, abonnierbare Datei, damit
  nachgelagerte Systeme Änderungen auswerten können, ohne das gesamte
  Modell zu vergleichen. Entspricht dem, was redaktionell bereits als
  Compliance Delta erscheint.
- **Mehrländer-Mapping.** Dieselbe EU-Anforderung gegen mehrere
  nationale Umsetzungen. Fachlich der größte offene Punkt und
  gleichzeitig der, der am wenigsten allein zu leisten ist. Beiträge
  zu Österreich und zur Schweiz wären der naheliegende Anfang, siehe
  "Mitwirken".
- ~~**MCP-Server.**~~ Erledigt in Release 3.2.0: schreibgeschützter
  Zugriff auf Anforderungen, Fristen, Zuordnungen und Änderungsverfahren
  unter `https://bam.brain-media.de/mcp`. Offen bleibt Change-Impact
  als eigenes Werkzeug, sobald Compliance Delta maschinenlesbar vorliegt.
- **OpenAPI-Spezifikation.** Sinnvoll erst, wenn die schreibende API
  für den Zustand steht. Das Zustandsformat aus 3.0 beschreibt, was
  sie schreiben müsste; die Endpunkte selbst fehlen noch.
- **Konnektoren für technische Nachweise.** Verzeichnisdienst,
  Schwachstellenscanner, Backup-Reports. Der Schritt von der
  Selbstauskunft zur Messung.
- **Lieferkette.** Eigener Objekttyp für Dienstleister, orientiert am
  DORA-Informationsregister und an NIS-2 Art. 21 Abs. 2 Buchst. d.
- **Risikoquantifizierung.** Erwartungswerte statt der heutigen
  Likelihood-Impact-Heuristik. Die Bußgeldrahmen liegen bereits im
  Modell.
- **OSCAL-Export.** Interoperabilität mit dem NIST-Format für Controls
  und Assessments. Derzeit ohne erkennbare Nachfrage im
  deutschsprachigen Raum.
- **Englische Fassung** des Datenmodells.

---

## Nicht geplant

Diese Punkte sind bewusst ausgeschlossen. Entsprechende Issues werden
geschlossen, nicht diskutiert.

- **Kein vollständiges GRC-Werkzeug.** BAM ist ein Datenmodell mit
  Referenzimplementierung. Der Wert liegt im Modell, nicht in der
  Oberfläche.
- **Kein Dokumentenmanagement.** Nachweisdateien verbleiben beim
  Betreiber. BAM speichert den Verweis, nicht das Dokument.
- **Keine automatische Erzeugung von Anforderungsobjekten aus
  Gesetzestexten durch Sprachmodelle.** Die fachliche Kuratierung ist
  der Kern des Modells. Für noch nicht entschiedene Verfahren werden
  weiterhin keine spekulativen Objekte angelegt, siehe `policy_rule`
  je Eintrag im Regulatory Change Management.
- **Keine Breite vor Tiefe.** Zusätzliche Frameworks werden nur
  aufgenommen, wenn sie auf allen sechs Ebenen ausgearbeitet sind.
- **Keine kryptografisch signierten Nachweise.** Technisch reizvoll,
  in der Prüfpraxis aber ohne erkennbare Nachfrage. Prüfer verlangen
  Plausibilität, nicht Beweisbarkeit.

---

## Mitwirken

Beiträge sind willkommen, insbesondere zu fehlenden Frameworks und zur
nationalen Umsetzungsebene. Wer die Umsetzung in Österreich oder der
Schweiz kennt, findet hier die größte offene Lücke. Hinweise dazu in
`docs/CONTRIBUTING.md`.

Vorschläge zur Roadmap gerne als Issue mit dem Label `roadmap`. Bitte
vorher den Abschnitt "Nicht geplant" lesen.
