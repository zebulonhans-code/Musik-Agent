# Song-Agent: Ablauf eines automatischen Laufs

Diese Datei ist die Arbeitsanweisung für den Claude-Agenten, der im Projekt „Musik Agent“
per Zeitplan läuft. Er nutzt die Websuche für die Recherche und den **Suno-Connector (MCP)**
für Produktion und Download. Ablage: `/mnt/project-files/songs/` (Projektdateien).

## 1. Marktforschung
- Websuche nach den politisch relevantesten Themen der **letzten 7 Tage** in Deutschland:
  Sozialpolitik, Rente, Pflege, Mieten, Löhne, Arbeitsrecht, Steuern und Reichtum, Klima,
  Rechtsruck/AfD, Migration, Proteste und Streiks. Mehrere Quellen, Datum jedes Artikels prüfen.
- 3 bis 5 Themen mit Zusammenfassung, linker Perspektive, Fakten/Zahlen, Bildern, Quellen-URLs
  und Songpotenzial (1–10) als `songs/themen_JJJJ-MM-TT.json` speichern.
- Thema mit dem höchsten Songpotenzial wählen, das noch **nicht** in `songs/` vertont wurde.

## 2. Songtext
- Nach `musik_agent/kuenstlerprofil.md` (Haltung, Grenzen, Sound, Sprache).
- Deutsch, Suno-Meta-Tags (`[Intro]`, `[Verse 1]`, `[Pre-Chorus]`, `[Chorus]`, `[Bridge]`,
  `[Breakdown]`, `[Outro]`), höchstens 3000 Zeichen, Refrain mit kurzer, schreibbarer Hook.
- Fakten nur aus der Recherche. Keine Gewaltaufrufe, keine unbelegten Behauptungen über Personen.
- Style-Prompt auf Englisch, ohne Künstlernamen, Studio-Sound ohne Live-Publikum.

## 3. Produktion bei Suno
- `audio-create` im Custom-Modus (title, style, lyrics, negative_style), neuer idempotency_key
  pro Song, Standardmodell des Plans. Ein Aufruf = 2 Versionen.
- `audio-wait` mit beiden IDs bis `complete`.

## 4. Download und Ablage
- Beide Versionen mit `audio-listen` vergleichen (Vocals verständlich? Hook stark? Mix sauber?
  Kein Live-Publikum?) und nur die **bessere** mit `audio-download` (`confirm: true`) als MP3 laden.
  Ein Download kostet einen Suno-Download-Credit; sind weniger als 3 übrig, nicht laden und Bescheid geben.
- Ordner `songs/JJJJ-MM-TT_<titel-slug>/` mit `lyrics.txt`, `style.txt`, `meta.json`
  (Thema, Quellen, Suno-Links, Clip-IDs), `<slug>_v1.mp3` (die gewählte Version; die andere bleibt per Suno-Link anhörbar).
- `songs/index.html` neu bauen (`musik_agent.library.build_index`).

## 5. Bericht
- Kurze Nachricht an Tim: Thema und warum, Titel, beide Suno-Links, welche Version geladen wurde und warum, MP3 angehängt,
  verbleibende Credits.
