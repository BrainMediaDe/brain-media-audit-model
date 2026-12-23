#!/usr/bin/env python3
"""
Brain-Media Audit Model (BAM) Core - build_mcp.py

Copyright (c) 2026 Dr. Holger Reibold / Brain-Media.de
Lizenz: GNU Affero General Public License v3.0 (AGPLv3)

Legt die Modelldaten fuer den MCP-Server ab (ab Release 3.2):

    python3 build_mcp.py

Kopiert bam_database.json und jede archivierte Modellversion aus
archive/ als mcp/data/bam-<Version>.json. Der Server waehlt die hoechste
Version als aktuelle; aeltere bleiben ueber den Parameter version
abrufbar. Danach den Ordner mcp/ auf den Webserver legen.
"""

import json
import re
import shutil
import sys
from pathlib import Path

BASE = Path(__file__).parent
DATA = BASE / "mcp" / "data"


def version_of(path: Path) -> str:
    db = json.loads(path.read_text(encoding="utf-8"))
    v = str(db.get("version") or "")
    if not re.fullmatch(r"\d+\.\d+(\.\d+)?", v):
        sys.exit(f"{path}: Feld 'version' fehlt oder hat kein Format X.Y oder X.Y.Z")
    return v


def main() -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    quellen = [BASE / "bam_database.json"] + sorted((BASE / "archive").glob("bam_database-*.json"))
    gesehen = {}
    for q in quellen:
        v = version_of(q)
        if v in gesehen:
            continue  # bam_database.json hat Vorrang vor dem Archiv
        ziel = DATA / f"bam-{v}.json"
        shutil.copyfile(q, ziel)
        gesehen[v] = q.name
        print(f"  {q.name:32} -> mcp/data/{ziel.name}")
    print(f"{len(gesehen)} Modellversion(en) abgelegt, aktuell: {max(gesehen, key=lambda x: tuple(map(int, x.split('.'))))}")


if __name__ == "__main__":
    main()
