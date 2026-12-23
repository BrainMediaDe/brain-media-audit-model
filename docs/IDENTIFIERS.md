# BAM-IDs: Aufbau, Stabilität, Zitierweise

## 1. Zweck

Regulatorische Anforderungen brauchen einen stabilen Bezugspunkt, auf
den sich Werkzeuge, Artikel und Audits verlassen können — vergleichbar
mit der Rolle, die CVE-Kennungen in der Schwachstellenverwaltung
einnehmen. BAM-IDs sollen diese Rolle übernehmen können. Dafür gilt ab
2.0 verbindlich:

## 2. Grundregel

Eine einmal vergebene BAM-ID wird **nicht wiederverwendet, nicht
gelöscht und nicht umbenannt** — auch dann nicht, wenn sich die zugrunde
liegende Vorschrift ändert oder neu nummeriert wird.

Die IDs sind ausdrücklich **opak**. Wenn NIS-2 neu gefasst wird, bleibt
`NIS2-021d-LIEFERKETTE` bestehen, auch wenn Art. 21 dann anders
nummeriert ist. Das fühlt sich beim Lesen falsch an und ist trotzdem
die einzige Variante, die trägt.

## 3. Aufbau

Das Muster lautet `<FRAMEWORK>-<ARTIKELNUMMER><BUCHSTABE>-<SLUG>`, zum
Beispiel `NIS2-021d-LIEFERKETTE`. Slug und Buchstabe sind reine
Lesehilfen, kein Bestandteil der Identität — die ID als Ganzes ist der
Schlüssel.

Fehlt der Buchstabe, obwohl die Fundstelle in Buchstaben gegliedert
ist, meint die ID **die Vorschrift als Ganzes**. `NIS2-021-DOKU`
bezieht sich damit auf Art. 21 Abs. 2 insgesamt, nicht auf einen
einzelnen Buchstaben.

`CROSS`-Objekte folgen dem Muster `CROSS-<THEMA>-<LFDNR>`, weil sie
keiner einzelnen Fundstelle zugeordnet sind.

### Fristen (ab 2.1)

Fristen tragen eigene Bezeichner nach dem Muster
`FRIST-<FRAMEWORK>-<ARTIKELNUMMER><BUCHSTABE>-<SLUG>`, zum Beispiel
`FRIST-NIS2-023a-FRUEHWARNUNG`. Für sie gilt dieser Text unverändert:
Sie sind stabil, opak, werden nicht wiederverwendet und nicht gelöscht,
und sie sind unter derselben Adresse auflösbar wie Objekt-IDs.

Zwei Besonderheiten:

- **Der Buchstabe ist hier auch eine Stufenangabe.** In einer Meldekette
  steht `a` für die erste Stufe, `b` für die zweite. Wo der Rechtsakt
  selbst in Buchstaben gegliedert ist, fallen beide zusammen; wo nicht,
  ist der Buchstabe eine reine Lesehilfe wie der Slug.
- **Objekte und Fristen teilen sich einen Namensraum.** Beide liegen
  unter `/id/`, und eine ID wird nur einmal vergeben. `validate_db.py`
  und `build_ids.py` prüfen das.

Die maßgebliche Reihenfolge einer Kette steht in `deadlines.chains`,
nicht im Bezeichner. Wer sie aus den Buchstaben liest, liest eine
Lesehilfe.

### Bezeichner im Zustand (ab 3.0)

Für die Bezeichner in einer Zustandsdatei gilt dieser Text
**ausdrücklich nicht**, und das ist kein Versehen.

`EV-0001` für einen Nachweis und `INC-2026-004` für einen Vorfall sind
nur innerhalb ihrer Datei eindeutig. Sie werden nicht zitiert, nicht
aufgelöst und nicht dauerhaft vergeben, weil sie nichts beschreiben,
was allgemein gilt. Zwei Organisationen können beide ein `EV-0001`
führen, und das ist richtig so: Der Nachweis gehört dem Betreiber.

Zugesagt ist nur die Richtung: Eine Zustandsdatei verweist mit
`bam_id` und `deadline_id` in den Kanon, nie umgekehrt. Der Kanon
kennt keine Zustandsdatei und wird es nie.

## 4. Zitierweise

Ein bestimmter Modellstand wird als `BAM:<ID>@<VERSION>` referenziert,
zum Beispiel `BAM:NIS2-023-MELDUNG@2.0`. Eine dritte Stelle wie in
`3.0.1` bezeichnet eine fachliche Korrektur ohne neue Objekte. Das
erlaubt, sich auf den genauen Stand eines Objekts zu einem bestimmten
Zeitpunkt zu beziehen, unabhängig davon, wie sich das Objekt später
weiterentwickelt.

Aufgelöst werden IDs unter `https://bam.brain-media.de/id/<BAM-ID>`,
menschenlesbar als HTML und maschinenlesbar als JSON.

## 5. Ändern vs. Neuanlegen

Nicht jede inhaltliche Präzisierung rechtfertigt ein neues Objekt.
Die Faustregel: **Wenn jemand mit bestehender Bewertung erneut prüfen
müsste, ist es ein neues Objekt.** Reine Formulierungsschärfung am
bestehenden Objekt bleibt dagegen eine Änderung an derselben ID.

## 6. Lebenszyklus

Jedes Objekt trägt ab 2.0 die Felder `lifecycle`, `valid_from` und
gegebenenfalls `superseded_by` beziehungsweise `supersedes`. Ein
abgelöstes Objekt wird nicht gelöscht, sondern bleibt mit Verweis auf
seinen Nachfolger stehen.

## 7. Synthetische Objekte

Synthetische Objekte bilden Sachverhalte ab, die sich nicht aus einem
einzelnen Artikel ergeben, etwa übergreifende Umsetzungsplanungen,
eigene Zusammenfassungen mehrerer Buchstaben oder Fristenobjekte aus
einem Änderungsvorgang.

Wo die Nummer bei einzelnen Objekten ein laufender Zähler statt einer
Fundstelle ist, bleibt sie nach Abschnitt 3 unverändert. Neu vergebene
IDs folgen dieser Aufteilung: **Nummernkreis ab 900** für synthetische
Objekte ohne eigene Fundstelle.

Bei Fristen bezeichnet der Nummernkreis ab 900 dasselbe: eine Frist
ohne eigene Artikelnummer im europäischen Rechtsakt. Das betrifft vor
allem die Fristen aus nationalem Recht. `FRIST-NIS2-900-REGISTRIERUNG`
steht für § 33 Abs. 1 BSIG, nicht für einen Artikel 900 der
NIS-2-Richtlinie.

## 8. Fachliche Korrekturen

Stellt sich heraus, dass die Fundstelle (Feld `article`) eines Objekts
falsch zugeordnet war, wird das Feld korrigiert — die ID selbst ändert
sich dadurch nicht. Eine laufende Liste offener Prüfungen führt das
`CHANGELOG.md`.

## 9. Vergabe

Neue BAM-IDs vergibt ausschließlich die Modellpflege. Externe
Beiträge (siehe [`CONTRIBUTING.md`](CONTRIBUTING.md)) schlagen Inhalte
vor, nicht eigene Bezeichner — sonst zerfasert ein offenes Projekt an
genau dieser Stelle.
