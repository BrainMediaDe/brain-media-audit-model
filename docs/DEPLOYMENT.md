# BAM Core - Deployment Guide

Copyright (c) 2026 Dr. Holger Reibold / Brain-Media.de
Lizenz: AGPLv3 (Code) / CC BY-SA 4.0 (Datenmodell) - siehe
[LICENSE](../LICENSE) und [LICENSE-DATA](../LICENSE-DATA).

Dieser Guide beschreibt drei Wege, BAM Core zu betreiben:

- **Teil A - Lokal (WSL/Linux/macOS):** zum Ausprobieren, Entwickeln,
  fuer Einzelnutzer
- **Teil B - Debian 13 Server:** produktiver Betrieb mit systemd +
  Nginx + TLS
- **Teil C - Docker:** containerisierter Betrieb (optional)

---

## Teil A - Lokal (WSL / Linux / macOS)

### Voraussetzungen

- Python 3.10+
- `pip3`

### Setup

```bash
git clone https://github.com/BrainMediaDe/brain-media-audit-model.git
cd brain-media-audit-model
chmod +x deploy/setup_wsl.sh
./deploy/setup_wsl.sh
```

Das Skript installiert `flask` und `flask-cors`, prueft das
Datenmodell und startet die lokale API + Dashboard im Vordergrund.

Dashboard: **http://localhost:5000**

Beenden mit `Strg+C`. Erneuter Start:

```bash
python3 bam_api_local.py
```

### BAM per RAG befragen (optional)

Voraussetzung: [LM Studio](https://lmstudio.ai/) laeuft lokal mit
geladenem Modell (z. B. Gemma) auf Port 1234.

```bash
pip3 install openai --break-system-packages
python3 bam_rag.py
```

---

## Teil B - Debian 13 (Trixie) Server

Fuer den dauerhaften Betrieb auf einem eigenen Server (z. B. vServer,
Raspberry Pi, NAS) als systemd-Dienst mit Gunicorn, optional hinter
Nginx mit TLS.

### Architekturuebersicht

```
Internet -> Nginx (Port 443, TLS) -> Gunicorn (127.0.0.1:5000) -> bam_api_local.py -> bam_database.json
```

### B.1 Automatisches Setup

```bash
git clone https://github.com/BrainMediaDe/brain-media-audit-model.git
cd brain-media-audit-model
chmod +x deploy/setup_debian13.sh
sudo ./deploy/setup_debian13.sh
```

Das Skript:

1. installiert `python3`, `python3-venv`, `python3-pip`, `git`
2. legt einen unprivilegierten Benutzer `bam` an
3. kopiert das Projekt nach `/opt/bam-core`
4. erstellt ein Virtualenv und installiert `requirements.txt`
5. richtet `/var/log/bam-core` ein
6. installiert und startet `bam-core.service` (systemd)

Nach dem Lauf ist BAM Core lokal unter `http://127.0.0.1:5000`
erreichbar (noch nicht von aussen).

### B.2 Manuelles Setup (Schritt fuer Schritt)

Falls das Setup-Skript angepasst werden soll oder Sie die Schritte
nachvollziehen wollen:

```bash
# 1. Pakete
sudo apt update
sudo apt install -y python3 python3-venv python3-pip git

# 2. Benutzer
sudo useradd --system --home /opt/bam-core --shell /usr/sbin/nologin bam

# 3. Dateien
sudo mkdir -p /opt/bam-core
sudo cp -r . /opt/bam-core/
sudo chown -R bam:bam /opt/bam-core

# 4. Virtualenv
sudo -u bam python3 -m venv /opt/bam-core/venv
sudo -u bam /opt/bam-core/venv/bin/pip install -r /opt/bam-core/requirements.txt

# 5. Logs
sudo mkdir -p /var/log/bam-core
sudo chown bam:bam /var/log/bam-core

# 6. systemd
sudo cp /opt/bam-core/deploy/bam-core.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now bam-core

# 7. Status pruefen
sudo systemctl status bam-core
curl http://127.0.0.1:5000/api/v2/meta
```

### B.3 Reverse Proxy & TLS (Nginx + Let's Encrypt)

BAM Core lauscht standardmaessig nur auf `127.0.0.1:5000`. Fuer den
Zugriff von aussen wird Nginx als Reverse Proxy mit TLS empfohlen.

```bash
# Nginx installieren
sudo apt install -y nginx certbot python3-certbot-nginx

# Konfiguration einrichten
sudo cp /opt/bam-core/deploy/nginx-bam-core.conf /etc/nginx/sites-available/bam-core
sudo nano /etc/nginx/sites-available/bam-core   # server_name anpassen!
sudo ln -s /etc/nginx/sites-available/bam-core /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx

# TLS-Zertifikat ausstellen (DNS muss bereits auf den Server zeigen)
sudo certbot --nginx -d bam.example.org
```

Nach erfolgreicher Zertifikatsausstellung ist BAM Core unter
`https://bam.example.org` erreichbar. Certbot richtet die
automatische Erneuerung des Zertifikats per Cron/Timer ein.

### B.4 Firewall

```bash
sudo apt install -y ufw
sudo ufw allow OpenSSH
sudo ufw allow 'Nginx Full'
sudo ufw enable
```

### B.5 Updates einspielen

```bash
cd /opt/bam-core
sudo -u bam git pull
sudo -u bam venv/bin/pip install -r requirements.txt
sudo systemctl restart bam-core
```

### B.6 Logs & Monitoring

```bash
# Live-Logs des Dienstes
journalctl -u bam-core -f

# Zugriffs-/Fehlerlogs von Gunicorn
tail -f /var/log/bam-core/access.log
tail -f /var/log/bam-core/error.log
```

### B.7 Deinstallation

```bash
sudo systemctl disable --now bam-core
sudo rm /etc/systemd/system/bam-core.service
sudo systemctl daemon-reload
sudo rm -rf /opt/bam-core /var/log/bam-core
sudo userdel bam
```

---

## Teil C - Docker (optional)

Fuer Nutzer, die einen containerisierten Betrieb bevorzugen.
Dockerfile und compose.yml liegen im Repository. Hier stehen
deshalb keine Abschriften davon, die auseinanderlaufen koennen,
sondern nur die Befehle.

### Fertiges Abbild verwenden

Das Abbild liegt in der GitHub Container Registry. Die compose.yml
im Repository genuegt, es wird nichts gebaut und nichts geklont:

```bash
docker compose up
```

Dashboard: **http://localhost:5000**

Der Port ist in compose.yml bewusst an 127.0.0.1 gebunden. BAM Core
kennt weder Authentifizierung noch Mandanten und gehoert nicht
ungeschuetzt ins Netz. Wer es im LAN bereitstellen will, liest
zuerst Teil B dieser Anleitung und stellt einen Reverse Proxy mit
Zugriffsschutz davor.

### Selbst bauen

```bash
docker compose -f compose.dev.yml up --build
```

### Eigener Modellstand

Wer einen eigenen oder erweiterten Kanon fahren will, legt seine
bam_database.json neben die compose.yml und bindet sie ein, ohne
das Abbild neu zu bauen. Die dafuer noetigen Zeilen stehen
auskommentiert in compose.yml.

---

## Wo der Bewertungsstand liegt (ab 3.0)

Ab Version 3.0 trennt BAM den Kanon vom Bewertungsstand der
Organisation. Fuer den Betrieb heisst das:

Der Server liefert ausschliesslich den Kanon aus und schreibt
nichts. Alle Aenderungen entstehen im Browser. Ueber **Zustand
sichern** in der Kopfzeile laedt der Anwender seinen Stand als
JSON-Datei herunter, ueber **Zustand laden** liest er ihn wieder
ein. Diese Datei gehoert in die eigene Datensicherung; ein
Container, der neu erzeugt wird, enthaelt sie nicht.

Die Zustandsdatei laesst sich gegen Schema und Kanon pruefen:

```bash
python3 validate_state.py zustand.json
```

Die Pruefung meldet nicht nur Formfehler, sondern auch die
fachlichen Befunde: eine Bewertung "ja" ohne Nachweis, einen
abgelaufenen Nachweis und eine Meldung nach Fristablauf.

Eine vollstaendige Umgebung, die Sicherung und Nachweisablage
mitbringt, erscheint ab Mitte Dezember 2026 als BAM
Infrastructure.

---

## Troubleshooting

| Problem | Loesung |
|---|---|
| `ModuleNotFoundError: flask` | `pip3 install -r requirements.txt --break-system-packages` (lokal) bzw. Virtualenv pruefen (Server) |
| Port 5000 bereits belegt | In `bam_api_local.py` und `bam-core.service` Port anpassen |
| `systemctl status bam-core` zeigt `failed` | `journalctl -u bam-core -e` fuer Details; meist fehlende Datei-Berechtigungen (`chown -R bam:bam /opt/bam-core`) |
| Dashboard laedt, aber keine Daten | Pruefen, ob `bam_database.json` im selben Verzeichnis wie `bam_api_local.py` liegt. Liegt der Kanon woanders, Pfad ueber die Umgebungsvariable `BAM_DB` setzen |
| Gap-Check weg nach Browserwechsel | Der Bewertungsstand liegt im Browser, nicht auf dem Server. Ueber "Zustand sichern" exportieren und im anderen Browser laden |
| Nginx 502 Bad Gateway | `systemctl status bam-core` pruefen - laeuft Gunicorn auf 127.0.0.1:5000? |
| `certbot` schlaegt fehl | DNS-Eintrag fuer die Domain pruefen (muss auf Server-IP zeigen), Port 80 muss von aussen erreichbar sein |

---

## Einsatzbereich dieses Deployments

Dieses Deployment ist **Einzelplatz** und ohne Authentifizierung
gedacht fuer den internen Gebrauch, etwa in der eigenen
Compliance-Abteilung. Mandantenfaehigkeit, Rollen und eine
Rechteverwaltung sind nicht Bestandteil von BAM Core 3.0;
Mandantenfaehigkeit ist fuer 3.1 vorgesehen.

Falls Sie BAM Core fuer mehrere Kunden/Mandanten als Dienst
anbieten moechten: Beachten Sie, dass dies gemaess AGPLv3 §13
(Network Use) die Pflicht zur Offenlegung Ihres (ggf. modifizierten)
Quellcodes an die Nutzer dieses Dienstes ausloest.
