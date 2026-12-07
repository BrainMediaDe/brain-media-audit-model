# Architekturentscheidungen

Dieses Dokument hält fest, welche Festlegungen BAM Core trägt, warum,
und was sie kosten. Jede Entscheidung nennt ihren Preis. Eine
Entscheidung ohne Preis ist keine Entscheidung, sondern ein Wunsch.

Die Einträge werden nicht überschrieben. Ändert sich eine Festlegung,
bekommt sie einen neuen Eintrag, und der alte wird als überholt
gekennzeichnet. Das ist dieselbe Zusage wie bei den Bezeichnern in
[IDENTIFIERS.md](IDENTIFIERS.md): Wer sich auf eine Begründung beruft,
soll sie wiederfinden.

---

## E-1: Kanon und Zustand sind getrennte Dateien

**Gültig ab 3.0.**

`bam_database.json` beschreibt den Rechtsakt. Der Stand einer
Organisation steht in einer eigenen Datei nach
[`schema/bam-state.schema.json`](../schema/bam-state.schema.json).

**Grund.** Bis 2.1 trug jedes der 59 Objekte ein Feld `status` mit den
Werten `ausstehend`, `in_umsetzung` oder `erfuellt`. Alle 59 standen
auf `ausstehend`. Der Wert trug also keine Information und war
trotzdem ein Versprechen: Hier kannst du deinen Stand hinterlegen. Wer
das tat, hatte seine Bewertung in einer Datei, die beim nächsten
Modell-Update überschrieben wird, und keinen Weg, beides zu
verheiraten.

Dazu kommt die Lizenz. Der Kanon steht unter CC BY-SA 4.0 und wird
mit einer DOI zitiert. Eine Bewertung ist nichts, was man
weiterlizenziert. Sie gehört dem Betreiber.

**Preis.** Ein Bruch an der Datenstruktur. Jeder, der `status`
ausgelesen hat, muss seinen Code ändern. Deshalb ist es eine
Hauptversion und kein Patch.

**Verworfen.** `status` als optionales Feld stehen lassen und
daneben eine Zustandsdatei einführen. Das hätte zwei Orte für
dieselbe Aussage ergeben, und zwei Orte für dieselbe Aussage laufen
auseinander. Das ist beim ISO-Katalog bereits passiert: Dort liefen
Katalog und Objekte bei 13 von 93 Controls auseinander, bis die
Richtung in 2.1 erzeugt statt gepflegt wurde.

---

## E-2: Der Zustand ist eine Datei, keine Datenbank

**Gültig ab 3.0.**

Der Zustand liegt als eine JSON-Datei je Organisation vor. Kein
Datenbankserver, kein Schema-Migrationswerkzeug, keine
Verbindungszeichenfolge.

**Grund.** Das Leitziel lautet: so einfach wie möglich zu betreiben,
für jedermann. Eine Datenbank verlangt Installation, Sicherung,
Wiederherstellung und jemanden, der das kann. Eine Datei verlangt
einen Ordner. Sichern heißt kopieren, und eine Wiederherstellung ist
ein Zurückkopieren, das jeder versteht und jeder prüfen kann.

Dazu passt, was BAM ohnehin ist: Der Kanon ist eine Datei. Die
Einzeldatei-Fassung ist eine Datei. Ein Zustand als Datei hält das
zusammen, statt mitten in der Lieferkette eine neue Betriebsart
einzuführen.

Und es passt zum Nachweis. Eine Datei lässt sich signieren,
versionieren und einem Prüfer übergeben. Ein Datenbankauszug ist eine
Behauptung über eine Datenbank.

**Preis.** Gleichzeitige Schreibzugriffe gehen damit nicht. Zwei
Personen, die gleichzeitig bewerten, überschreiben sich. Die Datei
wird außerdem groß, wenn die Historie wächst, denn sie wird nie
gekürzt. Für eine Organisation mit 59 Anforderungen ist beides kein
Problem; für fünfzig Mandanten mit Rollen und Freigabeprozess ist es
eines. Genau deshalb steht E-6.

**Verworfen.** SQLite als Mittelweg. Technisch eine Datei, aber nicht
lesbar, nicht diff-bar, nicht von Hand zu reparieren und nicht in ein
Git-Repository zu legen. Der Vorteil wäre Schreibsperren gewesen, und
die braucht die Einzelplatzfassung nicht.

---

## E-3: Nachweise werden referenziert, nicht gespeichert

**Gültig ab 3.0.**

Ein Nachweisobjekt trägt eine URI und eine Prüfsumme. Die Datei selbst
bleibt dort, wo sie liegt.

**Grund.** BAM wird kein Dokumentenmanagement. Prüfunterlagen liegen
in einer Nextcloud, auf einem Dateiserver oder in SharePoint, und sie
liegen dort aus Gründen: Berechtigungen, Aufbewahrung, Sicherung. Ein
zweiter Ort wäre eine zweite Wahrheit.

Die Prüfsumme ist der Teil, der aus einem Verweis einen Nachweis
macht. Sie belegt, dass die Datei, die heute unter der URI liegt,
dieselbe ist, die bewertet wurde. Ein Verweis ohne Prüfsumme belegt
nur, dass dort einmal etwas lag.

Die Anbindung ist generisch über WebDAV vorgesehen, damit Nextcloud,
ownCloud, Seafile und SharePoint gleichermaßen funktionieren.
Nextcloud ist der dokumentierte Referenzfall, nicht die
Voraussetzung. `file://` und `https://` sind ebenso zulässig.

**Preis.** Ein toter Verweis bleibt unbemerkt, bis jemand ihn
abruft. BAM kann nicht garantieren, dass der Nachweis noch existiert,
sondern nur, dass er existierte und wie er aussah.

---

## E-4: Die Historie ist append-only

**Gültig ab 3.0.**

Einträge in `history` werden angefügt, nie geändert und nie entfernt.
Eine Berichtigung ist ein neuer Eintrag mit `action: "correction"`,
der auf den berichtigten zeigt. Der alte bleibt stehen.

**Grund.** Ohne diese Zusage ist die Zustandsdatei eine Momentaufnahme
und kein Nachweis. Ein Prüfer will wissen, wer wann was bewertet hat,
und nicht nur, was heute dort steht. Eine Historie, aus der man
löschen kann, beantwortet die Frage nicht, und zwar auch dann nicht,
wenn niemand gelöscht hat.

**Preis.** Die Datei wächst monoton. Ein Tippfehler bleibt für immer
sichtbar, mit seiner Korrektur daneben. Das ist unbequem und
beabsichtigt.

**Verworfen.** Eine Historie mit Bearbeitungsmöglichkeit und einem
Protokoll der Bearbeitungen. Das verschiebt das Problem eine Ebene
nach oben, statt es zu lösen.

---

## E-5: Prüfintervalle für Nachweise stehen nicht im Kanon

**Gültig ab 3.0.**

Wie oft ein Nachweis erneuert werden muss, steht in der
Zustandsdatei, nicht im Kanon. Das Nachweisobjekt nennt dazu
`interval_basis`: `rechtsakt`, `norm` oder `eigene_festlegung`.

**Grund.** Ein erster Entwurf für 3.0 wollte je Nachweisart ein
Intervall in den Kanon schreiben, abgeleitet aus dem Text der
Nachweisvorlage. Das Ergebnis wären 44 geschätzte Zahlen in einer
Datei gewesen, die zitiert wird. Für einen Berechtigungsreview nennt
kein Rechtsakt ein Intervall. Drei Monate wären eine verbreitete
Praxis, aber eine Praxis ist keine Fundstelle.

Wo ein Rechtsakt eine Frequenz nennt, führt sie das Fristenmodell
bereits als `recurring`: DORA Art. 24 Abs. 6 für die jährlichen
Tests, DORA Art. 26 Abs. 1 für den TLPT-Zyklus, § 39 Abs. 1 BSIG für
den Nachweis alle drei Jahre. Ein Nachweisobjekt mit
`interval_basis: "rechtsakt"` muss auf eine solche Frist verweisen;
der Validator verlangt das.

**Preis.** Jede Organisation muss ihre Intervalle selbst festlegen.
BAM liefert dafür keine Vorgabe und nimmt die Entscheidung nicht ab.
Das ist mehr Arbeit und die ehrlichere Variante.

---

## E-6: Mandantenfähigkeit ist die nächste Modellversion, nicht 3.0

**Gültig ab 3.0.**

3.0 liefert die Trennung von Kanon und Zustand und den Evidence
Layer. Mehrere Organisationen, Rollen, Freigabeworkflow und ein
revisionssicheres Protokoll folgen danach.

**Grund.** Die Roadmap führte Mandantenfähigkeit als 3.0 und den
Instanz-Layer als 2.2, setzte aber selbst fest: ohne getrennten
Zustand kein Mehrbenutzerbetrieb. Die Reihenfolge stand also schon
fest, nur die Nummern nicht.

Dazu kommt E-2. Mandantenfähigkeit heißt gleichzeitige
Schreibzugriffe, und die gehen mit einer Datei nicht. Sie braucht
deshalb einen anderen Speicher, und das ist eine eigene
Entscheidung mit eigenem Preis. Sie in dieselbe Version zu packen
hieße, zwei Brüche in einem Schritt zu machen und keinen davon
einzeln bewerten zu können.

Und es geht um das Leitziel. Rollen, Freigabeworkflow und
revisionssicheres Protokoll sind die Merkmale eines GRC-Werkzeugs.
BAM soll ausdrücklich keines werden. Wenn Mandantenfähigkeit kommt,
dann als Erweiterung für den, der sie braucht, und nicht als
Voraussetzung für den, der nur wissen will, wo er steht.

**Preis.** Wer heute mehrere Mandanten betreut, führt mehrere
Dateien und muss selbst dafür sorgen, dass nicht zwei Personen
gleichzeitig in derselben arbeiten. Für einen Berater mit einer
Handvoll Mandanten ist das zumutbar. Für eine Prüfungsgesellschaft
nicht, und die wartet auf die Mandantenfähigkeit.

**Nachtrag, Release 3.1.0.** Diese Entscheidung nannte dafür
ursprünglich die Modellversion 3.1. Die schreibende Zustands-API kam
als Release 3.1.0 und ließ die Modellversion bei 3.0, weil sie die
Implementierung ändert und nicht den Kanon. Um zwei Dinge namens 3.1
zu vermeiden, trägt die Mandantenfähigkeit jetzt die Modellversion
3.2. An der Entscheidung selbst ändert das nichts: Sie kommt nach der
Zustandswende, nicht mit ihr.

---

## E-7: Der Zustand nennt die Kanonversion, gegen die bewertet wurde

**Gültig ab 3.0.**

Jede Zustandsdatei trägt `canon.model_version`. Der Validator warnt,
wenn gegen einen anderen Kanon geprüft wird als den, gegen den
bewertet wurde.

**Grund.** „Erfüllt" ist keine absolute Aussage. Sie bezieht sich auf
einen Wortlaut. Ändert sich eine Anforderung, bleibt die Bewertung
stehen, ohne noch zu gelten. Mit der Versionsangabe lässt sich nach
einem Modell-Update sagen, welche Bewertungen von einer Änderung
betroffen sind, statt die Datei zu verwerfen oder blind
weiterzuverwenden. Die Grundlage dafür liegt bereits im Kanon: Das
Regulatory Change Management nennt je Änderung die betroffenen
Objekte.

**Preis.** Die Angabe muss gepflegt werden, und eine falsche Angabe
ist schlimmer als keine. Deshalb prüft der Validator sie, statt sie
nur zu dokumentieren.

---

## E-8: Die schreibende Zustands-API gehört in BAM Core

**Gültig ab Release 3.1.0.**

Den Zustand schreibt BAM Core, nicht BAM Infrastructure. Die
Betriebsumgebung setzt `BAM_STATE_DIR`, bindet einen beschreibbaren
Ordner ein und tut sonst nichts zur Sache.

**Grund.** Die naheliegende Alternative war ein eigener kleiner
Schreibdienst in der Umgebung. Er wäre schneller gebaut gewesen und
hätte den Kern unberührt gelassen. Dann gäbe es aber zwei Umsetzungen
desselben Zustandsformats, eine im Core für die Prüfung und eine in
der Umgebung für das Schreiben, und zwei Umsetzungen desselben
Formats laufen auseinander. Dazu kommt, dass das Dashboard aus dem
Core kommt: Ein Endpunkt, den nur die Umgebung kennt, hieße ein
Speichern-Knopf, der in der Einzeldatei ins Leere greift.

**Preis.** Die API war bis dahin rein lesend, und das war eine
Vereinfachung mit Wert. Mit dem Schreiben kommen Dateisperren, die
Prüfung jedes Schreibzugriffs und eine größere Angriffsfläche. Wer
BAM Core im Netz erreichbar macht, muss ab hier über Zugriffsschutz
nachdenken, und zwar auch dann, wenn er nur lesen lassen will.

**Nicht aufgegeben.** Ohne beschreibbares Zustandsverzeichnis
antwortet die API mit 503 und das Dashboard arbeitet im Browser
weiter. Die Einzeldatei kennt keinen Server und bekommt auch keinen.
