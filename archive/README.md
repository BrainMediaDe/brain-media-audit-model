# archive

Frühere Modellversionen, damit `/data/<version>/` bei jedem Neubau
vollständig entsteht.

Hintergrund: Eine veröffentlichte Zitation wie `BAM:NIS2-023-MELDUNG@2.0`
muss auflösbar bleiben, siehe `docs/IDENTIFIERS.md`. Bis 3.0 schrieb
`build_ids.py` nur die jeweils aktuelle Version nach `/data/`. Wer das
Ausgabeverzeichnis auf dem Server ersetzte statt zu überlagern, löschte
damit die älteren Stände und brach die Zusage. Seitdem liegen sie hier
und werden bei jedem Lauf mit ausgeliefert.

Dateien heißen `bam_database-<version>.json`, optional daneben
`bam-database-<version>.schema.json`. Sie werden nicht verändert.
