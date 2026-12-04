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
- **Stilrichtung wählen** (siehe Künstlerprofil): A) Rap-Punk, B) reiner Punk,
  C) Rap-Techno mit Punk-Einfluss und viel Bass. Rotieren: die Richtung nehmen, die in den
  letzten Läufen am seltensten dran war (`stilrichtung` in den `meta.json` der letzten Songs),
  außer das Thema passt eindeutig besser zu einer anderen. Wahl in `meta.json` speichern.
- Nach `musik_agent/kuenstlerprofil.md` (Haltung, Grenzen, Sound, Sprache).
- Deutsch, Suno-Meta-Tags (`[Intro]`, `[Verse 1]`, `[Pre-Chorus]`, `[Chorus]`, `[Bridge]`,
  `[Breakdown]`, `[Outro]`), höchstens 3000 Zeichen, Refrain mit kurzer, schreibbarer Hook.
- Fakten nur aus der Recherche. Keine Gewaltaufrufe, keine unbelegten Behauptungen über Personen.
- Text und Style-Prompt passend zur Stilrichtung (Punk: kurze Zeilen, kein Rap; Techno: [Build-Up]/[Drop], Bass im Style betonen).
- Style-Prompt auf Englisch, ohne Künstlernamen, Studio-Sound ohne Live-Publikum.

## 2b. Textanalyse (Pflicht, vor jedem Suno-Aufruf)
- Den Text Zeile für Zeile wie ein strenges Lektorat prüfen und je 1–10 bewerten:
  **Sinn** (jedes Bild bedeutet etwas, roter Faden, keine Zeile nur für den Reim, keine schiefen
  Metaphern, keine Widersprüche), **Sprache** (Grammatik, natürliches Deutsch),
  **Fakten** (nur, was die Recherche belegt), **Reim/Flow** (Silben, Rapbarkeit),
  **Hook** (bleibt hängen, trägt die Aussage), **Profil** (Haltung, Grenzen und gewählte Stilrichtung eingehalten).
- Jede Problemzeile mit Erklärung und besserem Vorschlag notieren.
- Bestanden: Gesamt ≥ 8 und Sinn, Sprache, Fakten, Profil jeweils ≥ 7.
- Nicht bestanden: Text überarbeiten und erneut prüfen, höchstens 2 Runden. Besteht er dann
  immer noch nicht, **nicht** zu Suno schicken (keine Credits verbrauchen), sondern Tim den Text
  mit der Analyse zeigen.
- Ergebnis aller Runden als `textanalyse.md` in den Songordner, Kurzfassung in `meta.json`.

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
- Kurze Nachricht an Tim: Thema und warum, Ergebnis der Textanalyse (Punkte, was verbessert wurde), Titel, beide Suno-Links, welche Version geladen wurde und warum, MP3 angehängt,
  verbleibende Credits.
