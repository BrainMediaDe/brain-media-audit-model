#!/usr/bin/env python3
"""
Brain-Media Audit Model (BAM) Core - test_mcp.py

Copyright (c) 2026 Dr. Holger Reibold / Brain-Media.de
Lizenz: GNU Affero General Public License v3.0 (AGPLv3)

Pruefung des MCP-Servers (ab Release 3.2). Ohne pytest und ohne
MCP-Bibliothek, nur mit der Standardbibliothek:

    python3 test_mcp.py                                   # lokal, braucht php
    python3 test_mcp.py https://bam.brain-media.de/mcp/   # gegen einen Server

Lokal legt die Pruefung zuerst die Daten ab (build_mcp.py) und startet
den eingebauten Webserver von PHP. Geprueft werden beide
Protokollfassungen: die moderne ab 2026-07-28, in der jede Anfrage
ihre Version in _meta traegt, und die aeltere mit initialize.
"""

import json
import shutil
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

BASE = Path(__file__).parent
MODERN = "2026-07-28"
META_KEY = "io.modelcontextprotocol/protocolVersion"
ok = fail = 0


def check(name, cond, detail=""):
    global ok, fail
    if cond:
        ok += 1
        print(f"  ok      {name}")
    else:
        fail += 1
        print(f"  FEHLER  {name}  {detail}")


def post(url, body, headers=None):
    h = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
    h.update(headers or {})
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST", headers=h)
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            raw = r.read().decode()
            return r.status, (json.loads(raw) if raw else None)
    except urllib.error.HTTPError as e:
        raw = e.read().decode(errors="replace")
        try:
            return e.code, json.loads(raw)
        except ValueError:
            return e.code, None


def get(url, accept):
    req = urllib.request.Request(url, headers={"Accept": accept})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code


def modern(url, i, method, params=None, name=None, version=MODERN):
    p = dict(params or {})
    p["_meta"] = {META_KEY: version,
                  "io.modelcontextprotocol/clientInfo": {"name": "test_mcp", "version": "1"},
                  "io.modelcontextprotocol/clientCapabilities": {}}
    h = {"MCP-Protocol-Version": version, "Mcp-Method": method}
    if name is not None:
        h["Mcp-Name"] = name
    return post(url, {"jsonrpc": "2.0", "id": i, "method": method, "params": p}, h)


def run(url):
    print(f"Pruefe {url}\n\nAeltere Fassung (initialize)")
    st, js = post(url, {"jsonrpc": "2.0", "id": 1, "method": "initialize",
                        "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                                   "clientInfo": {"name": "test_mcp", "version": "1"}}})
    check("initialize", st == 200 and js["result"]["serverInfo"]["name"] == "bam-core", st)
    st, _ = post(url, {"jsonrpc": "2.0", "method": "notifications/initialized"})
    check("Benachrichtigung ergibt 202", st == 202, st)
    st, js = post(url, {"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    check("tools/list liefert sieben Werkzeuge", st == 200 and len(js["result"]["tools"]) == 7, st)

    print("\nModerne Fassung (" + MODERN + ")")
    st, js = modern(url, 3, "server/discover")
    r = (js or {}).get("result", {})
    check("server/discover", st == 200 and MODERN in r.get("supportedVersions", []) and r.get("resultType") == "complete", st)
    st, js = modern(url, 4, "tools/list")
    r = (js or {}).get("result", {})
    check("tools/list mit Cache-Angaben", st == 200 and len(r.get("tools", [])) == 7 and "ttlMs" in r and "cacheScope" in r, st)
    st, js = modern(url, 5, "tools/call", {"name": "bam_get", "arguments": {"id": "CROSS-INCIDENT-001"}}, name="bam_get")
    sc = (js or {}).get("result", {}).get("structuredContent", {})
    check("tools/call bam_get mit Zitierform", st == 200 and sc.get("citation", "").startswith("BAM:CROSS-INCIDENT-001@"), st)
    st, js = modern(url, 6, "tools/call", {"name": "bam_search", "arguments": {"query": "Meldung Sicherheitsvorfall", "limit": 3}}, name="bam_search")
    res = (js or {}).get("result", {}).get("structuredContent", {}).get("results", [])
    check("bam_search findet NIS2-023-MELDUNG zuerst", bool(res) and res[0].get("bam_id") == "NIS2-023-MELDUNG", res[:1])
    st, js = modern(url, 7, "tools/call", {"name": "bam_crosswalk", "arguments": {"reference": "ISO 27001 5.24"}}, name="bam_crosswalk")
    check("bam_crosswalk ISO 27001 5.24", st == 200 and js["result"]["structuredContent"]["count"] > 0, st)
    st, js = modern(url, 8, "tools/call", {"name": "bam_get", "arguments": {"id": "NIS2-020-GOVERNANCE", "version": "2.0"}}, name="bam_get")
    check("fruehere Modellversion abrufbar", st == 200 and js["result"]["structuredContent"].get("model_version") == "2.0", st)

    print("\nFehlerfaelle")
    st, js = modern(url, 9, "tools/list", version="2099-01-01")
    check("unbekannte Version ergibt 400 und -32022", st == 400 and js["error"]["code"] == -32022, st)
    st, js = modern(url, 10, "gibt/es/nicht")
    check("unbekannte Methode ergibt 404 und -32601", st == 404 and js["error"]["code"] == -32601, st)
    st, js = modern(url, 11, "tools/call", {"name": "bam_info", "arguments": {}}, name="falsch")
    check("abweichender Mcp-Name ergibt 400 und -32020", st == 400 and js["error"]["code"] == -32020, st)
    st, js = modern(url, 12, "tools/call", {"name": "bam_get", "arguments": {"id": "NIS2-999-NICHTS"}}, name="bam_get")
    check("unbekannte ID ergibt isError", st == 200 and js["result"].get("isError") is True, st)
    check("GET ohne Browser ergibt 405", get(url, "application/json") == 405)
    check("GET mit SSE ergibt 405", get(url, "text/event-stream") == 405)

    # Claude speichert die Adresse ohne Schraegstrich am Ende. Bis 3.2.0
    # pruefte dieses Skript nur die Form mit Schraegstrich und uebersah,
    # dass /mcp nicht antwortete.
    if url.endswith("/"):
        try:
            st, js = post(url.rstrip("/"), {"jsonrpc": "2.0", "id": 13, "method": "tools/list"})
        except Exception as e:
            st, js = repr(e), None
        check("Adresse ohne Schraegstrich antwortet direkt",
              st == 200 and len((js or {}).get("result", {}).get("tools", [])) == 7, st)


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def main():
    if len(sys.argv) > 1:
        run(sys.argv[1])
    else:
        if not shutil.which("php"):
            print("php nicht gefunden, lokale Pruefung uebersprungen. Gegen einen Server: python3 test_mcp.py <URL>")
            return 0
        subprocess.run([sys.executable, str(BASE / "build_mcp.py")], check=True, stdout=subprocess.DEVNULL)
        port = free_port()
        srv = subprocess.Popen(["php", "-S", f"127.0.0.1:{port}", "-t", str(BASE)],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            time.sleep(0.8)
            run(f"http://127.0.0.1:{port}/mcp/")
        finally:
            srv.terminate()
    print(f"\n{ok} bestanden, {fail} fehlgeschlagen")
    return 1 if fail else 0


if __name__ == "__main__":
    sys.exit(main())
