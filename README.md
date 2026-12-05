# Musik-Agent

Ein Agent, der aktuelle politische Themen recherchiert, dazu linke Songtexte im Mix aus
Hip-Hop, Rap und Punk schreibt, sie für Suno vorbereitet und alles zum Anhören ablegt.

```
Themen-Recherche ──► Songtext + Style-Prompt ──► Suno ──► songs/<song>/ + songs/index.html
 (Claude + Websuche)      (Claude, Künstlerprofil)    (Backend)    (Text, Meta, MP3, Player)
```

Ein Beispiel-Ergebnis liegt in [`examples/`](examples/2026-12-04_1424_geerbt-nicht-verdient/suno_eingabe.txt).

## Einrichtung

Voraussetzung: Python 3.10 oder neuer.

```bash
git clone https://github.com/zebulonhans-code/Musik-Agent.git
cd Musik-Agent
python3 -m venv .venv && source .venv/bin/activate
pip install -e .
```

Zugang zur Claude API (eine der beiden Varianten):

- `ant auth login` (Browser-Anmeldung mit einem Claude-Console-Account, kein Key nötig), oder
- API-Key in der [Claude Console](https://platform.claude.com) anlegen, `.env.example` nach `.env`
  kopieren und `ANTHROPIC_API_KEY=` eintragen. Die `.env` wird nie committet.

Die API wird nach Verbrauch abgerechnet (separat von einem Claude.ai-Abo). Ein kompletter Lauf
(Recherche mit bis zu 12 Websuchen + ein Song) kostet nach grober Schätzung 20 bis 60 Cent.

## Benutzung

```bash
# Alles in einem: 5 Themen recherchieren, Song zum besten Thema schreiben
musik-agent run

# Mit Schwerpunkt, drei Songs, Extrawunsch
musik-agent run --fokus "Mieten und Wohnungsnot" --songs 3 --wunsch "mehr Punk, kürzere Strophen"

# Schrittweise: erst Themen anschauen, dann Song zu Thema Nr. 2
musik-agent themen
musik-agent song --themen-datei songs/themen_2026-12-04.json --nr 2

# Heruntergeladene Suno-MP3s zum Song legen
musik-agent audio songs/2026-12-04_1424_geerbt-nicht-verdient ~/Downloads/geerbt.mp3
```

Danach `songs/index.html` im Browser öffnen: alle Songs mit Player, Text und Style.

Pro Song entsteht ein Ordner:

| Datei | Inhalt |
|---|---|
| `lyrics.txt` | Songtext mit Suno-Meta-Tags (`[Verse 1]`, `[Chorus]`, ...) |
| `style.txt` | Style-Prompt für Suno (Englisch, ohne Künstlernamen) |
| `suno_eingabe.txt` | Anleitung + Titel/Style/Text zum Einfügen in Suno |
| `meta.json` | Thema, Fakten, Quellen, Modell, Status, Audiodateien |
| `*_v1.mp3` ... | Audio, sobald vorhanden |

### Stilrichtungen

Der Agent wechselt zwischen drei Stilrichtungen (`--stil auto`, Standard, rotiert):

| `--stil` | Sound |
|---|---|
| `rap-punk` | Rap-Strophen, Punk-Refrain mit verzerrten Gitarren |
| `punk` | Reiner Punk, schnell, geschriene Vocals, kein Rap |
| `rap-techno` | Rap über harten Techno, Punk-Shouts im Hook, viel Bass |

### Sound und Haltung anpassen

Alles Inhaltliche steht in [`musik_agent/kuenstlerprofil.md`](musik_agent/kuenstlerprofil.md):
Haltung, Grenzen, Sound und Sprache. Einfach bearbeiten, oder eine eigene Datei mit
`--profil meinprofil.md` übergeben.

## Suno: der Stand und die Optionen (Dezember 2026)

Suno hat **keine öffentliche API für alle**. Der Schritt „bei Suno produzieren“ ist deshalb
austauschbar gebaut (`SUNO_BACKEND`), der Rest der Pipeline läuft unabhängig davon.

| Weg | Status | Automatisch? | Risiko |
|---|---|---|---|
| **`manual`** (Standard): Eingabe in suno.com einfügen, MP3 laden, `musik-agent audio` | funktioniert sofort | halb: Text und Style fertig, Klicken + Download von Hand | keins |
| **Suno MCP** in Claude, ChatGPT oder Gemini ([suno.com/mcp](https://suno.com/mcp)) | offizielle Beta seit 28.10.2026, Early-Access-Anmeldung, alle Suno-Pläne | Claude erzeugt den Song direkt in deiner Suno-Bibliothek | keins, offizieller Weg |
| **`official`**: Suno Developer API ([platform.suno.com](https://platform.suno.com)) | nur ausgewählte Partner, keine öffentliche Doku | ja, sobald Zugang da ist | keins |
| Drittanbieter-„Suno-APIs“ und inoffizielle Wrapper | verfügbar | ja | hoch, siehe unten |

**Empfehlung:** Jetzt `manual` nutzen und dich parallel für den
[Suno MCP Early Access](https://suno.com/mcp) und das API-Programm anmelden. Mit dem MCP
kannst du die fertige `suno_eingabe.txt` direkt in Claude einfügen und „Produziere diesen
Song mit Suno“ sagen. Sobald es API-Zugang gibt, wird nur `musik_agent/suno/official.py`
ausgefüllt.

**Warum keine inoffiziellen Wrapper?** Sie steuern deinen Suno-Account per Browser-Cookie
oder Browser-Automatisierung bzw. laufen über fremde Accounts. Das verstößt gegen Sunos
Nutzungsbedingungen, kann zur Sperrung deines Accounts führen, bricht bei jeder
Website-Änderung, und bei Drittanbietern sind Rechte an den Songs (wichtig, falls du
veröffentlichen willst) und der Umgang mit deinen Texten unklar. Technisch ließe sich so ein
Backend in 50 Zeilen ergänzen, empfohlen ist es nicht.

**Rechte:** Kommerzielle Nutzung (Spotify, YouTube-Monetarisierung) setzt bei Suno einen
bezahlten Plan zum Zeitpunkt der Erstellung voraus. Prüfe die aktuellen Bedingungen auf suno.com.

## Wie es intern funktioniert

- `research.py`: Claude (`claude-opus-5-5`) mit Websuche findet Themen der letzten 14 Tage,
  danach werden sie per Structured Output in Titel, Fakten, Bilder, Quellen und ein
  Songpotenzial (1–10) zerlegt.
- `lyrics.py`: schreibt Titel, Style-Prompt und Songtext nach Künstlerprofil und hält Sunos
  Längengrenzen ein (Text ≤ 3000, Style ≤ 900 Zeichen).
- Textanalyse (`review_song`): ein Lektorat prüft Sinn, Sprache, Fakten, Reim/Flow, Hook und
  Profil. Unter 8/10 wird überarbeitet (max. 2 Runden); besteht der Text dann nicht, geht er
  nicht zu Suno. Ergebnis steht in `textanalyse.md` im Songordner.
- `suno/`: Backends (`manual`, `official`). Neue Backends implementieren nur `produce()`.
- `library.py`: Ablage, Audio anhängen, `index.html`.
- Lehnt das Modell eine Anfrage ab, springt automatisch ein Fallback-Modell ein
  (`fallbacks: "default"`); lehnt auch das ab, bricht der Lauf mit einer klaren Meldung ab.

Modell ändern: `MUSIK_AGENT_MODEL` in `.env`. Tests ohne Netz: `pip install -e '.[dev]' && pytest`.
