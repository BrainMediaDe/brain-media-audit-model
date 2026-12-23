# BAM Core MCP-Server

Schreibgeschützter Zugang zum Kanon von BAM Core für KI-Agenten über das Model Context Protocol (MCP).

- **Endpunkt:** `https://bam.brain-media.de/mcp` (mit und ohne abschließenden Schrägstrich)
- **Transport:** Streamable HTTP, zustandslos, Antworten als JSON
- **Anmeldung:** keine
- **Daten:** BAM Core, aktuelle Modellversion und frühere Versionen, CC BY-SA 4.0
- **Code:** AGPLv3, Quelle unter https://github.com/BrainMediaDe/brain-media-audit-model

Der Server liest nur. Er speichert keine Anfragen und kennt keinen Zustand einer Organisation.

## Werkzeuge

| Werkzeug | Zweck |
|---|---|
| `bam_info` | Modellversion, Umfang je Rechtsakt, Lizenz, Zitierweise |
| `bam_search` | Volltextsuche über Objekte und Fristen |
| `bam_get` | Vollständiges Objekt, Frist oder Meldekette zu einer ID, optional für eine frühere Modellversion |
| `bam_list` | Objekte nach Rechtsakt, Priorität oder Tag, sortiert nach Risikowert |
| `bam_crosswalk` | Objekte zu einer Fundstelle, etwa `ISO 27001 5.24`, `DORA Art. 19`, `CRA Art. 14` |
| `bam_deadlines` | Fristen, Auslöser und Meldeketten |
| `bam_changes` | Regulatorische Änderungsverfahren und betroffene BAM-IDs |

Dazu kommt eine Ressource mit dem vollständigen Kanon als JSON.

## Einbinden

**Claude (Web, Desktop, Mobil):** Einstellungen, Konnektoren, „Benutzerdefinierten Konnektor hinzufügen“, Adresse `https://bam.brain-media.de/mcp`, ohne Anmeldung.

**Claude Code:**

```bash
claude mcp add --transport http bam-core https://bam.brain-media.de/mcp
```

**Andere Clients** mit Unterstützung für Streamable HTTP tragen die Adresse als Remote-Server ein.

## Beispiele

- „Welche Meldefristen laufen an, wenn eine Bank mit personenbezogenen Daten angegriffen wird?“ (`bam_search`, `bam_deadlines` mit `CROSS-INCIDENT-001` und `DSGVO-033-MELDEPFLICHT`)
- „Welche BAM-Objekte deckt ISO 27001 Control 5.24 ab?“ (`bam_crosswalk`)
- „Zeig mir NIS2-021d-LIEFERKETTE mit Maßnahmen und Nachweis.“ (`bam_get`)

## Zitieren

`BAM:<ID>@<Version>`, zum Beispiel `BAM:NIS2-023-MELDUNG@3.0.1`. Jede ID ist unter `https://bam.brain-media.de/id/<ID>/` auflösbar.

## Betrieb

- PHP 8.1 oder neuer, keine weiteren Abhängigkeiten. Apache mit `.htaccess` oder jeder andere Webserver, der `index.php` ausführt.
- Daten ablegen: `python3 build_mcp.py` im Wurzelverzeichnis des Repositorys kopiert `bam_database.json` und die archivierten Versionen nach `mcp/data/bam-<Version>.json`. Die höchste Version gilt automatisch als aktuell, ältere bleiben abrufbar.
- Prüfen: `python3 test_mcp.py` lokal oder `python3 test_mcp.py https://bam.brain-media.de/mcp/` gegen den laufenden Server.
- Den Ordner `mcp/` vollständig auf den Webserver legen, dazu die `.htaccess` aus `build_ids.py` ins Hauptverzeichnis. Sie sorgt dafür, dass `/mcp` ohne Umleitung antwortet; Claude entfernt den Schrägstrich am Ende der Adresse. Ohne diese Regel funktioniert ersatzweise `/mcp/index.php`.

BAM Core ist ein Datenmodell, keine Rechtsberatung. Maßgeblich ist der Rechtsakt.
