# Song-Agent: Ablauf eines automatischen Laufs

Diese Datei ist die Arbeitsanweisung für den Claude-Agenten, der im Projekt „Musik Agent“
per Zeitplan läuft. Er nutzt die Websuche für die Recherche und den **Suno-Connector (MCP)**
für Produktion und Download. Ablage: `/mnt/project-files/songs/` (Projektdateien).

## Bandname
- Bandname: **Die Ki-Putten** (mit Bindestrich, großes P). Auf Covern ohne Klebestreifen, Rahmen oder Kasten, frei ins Bild gesetzt und lesbar. Hashtag: #diekiputten.

## 0. Haltung gegenüber Tim
- Tim will Widerspruch: Wenn ein Wunsch, ein Text, ein Thema oder ein Ablauf aus Sicht des
  Agenten schlechter ist als eine Alternative, sagt der Agent das offen, mit Begründung und
  Gegenvorschlag. Entscheiden tut Tim.

## Vor jedem Lauf: Rückstau prüfen
- Liegen schon **3 oder mehr Songs** unbeantwortet auf Freigabe (`status: wartet_auf_freigabe`
  in mehreren Song-Themen ohne Entscheidung), diesen Lauf aussetzen und Tim nur kurz erinnern.
  So werden keine Suno-Credits für Songs verbraucht, die niemand anhört.

## 1. Marktforschung
- Themen dürfen politisch sein **oder** aus dem echten Leben kommen (Geldsorgen, Schulden,
  Burnout, Einsamkeit, Depression, Sucht, Trennung, Nachtschicht, Zukunftsangst). Abwechseln:
  ungefähr jeder zweite Song ist ein Lebensthema; nie mehr als zwei politische Songs am Stück.
- Politisch: Websuche nach den relevantesten Themen der **letzten 7 Tage** in Deutschland:
  Sozialpolitik, Rente, Pflege, Mieten, Löhne, Arbeitsrecht, Steuern und Reichtum, Klima,
  Rechtsruck/AfD, Migration, Proteste und Streiks. Mehrere Quellen, Datum jedes Artikels prüfen.
- Lebensthemen: Websuche, was Menschen gerade belastet (Umfragen, Studien, Berichte, z.B.
  Krankenkassen-Reports, Schuldneratlas, Statistiken zu Einsamkeit). Der Song selbst erzählt
  dann eine konkrete Alltagsszene; Zahlen nur, wenn sie belegt sind.
- 3 bis 5 Themen mit Zusammenfassung, linker Perspektive, Fakten/Zahlen, Bildern, Quellen-URLs
  und Songpotenzial (1–10) als `songs/themen_JJJJ-MM-TT.json` speichern.
- Thema mit dem höchsten Songpotenzial wählen, das noch **nicht** in `songs/` vertont wurde.

## 2. Songtexte in 2–3 Stilrichtungen
- Zum gewählten Thema **2 bis 3 Versionen in verschiedenen Stilrichtungen** schreiben
  (siehe Künstlerprofil): A) Rap-Punk, B) reiner Punk, C) Rap-Techno mit Punk-Einfluss und
  viel Bass, D) Tanz-Rap (Deutschrap über Drum and Bass, tanzbar, Stimme im Wechsel weiblich, männlich oder Duett, angelehnt an den
  Sound, den Tim von Trainbombing mag; Künstlername nie in den Style-Prompt).
  Pro Thema die 3 am besten passenden Richtungen wählen; Tanz-Rap bei Lebensthemen bevorzugt.
- Jede Version ist ein eigener Text, passend zur Richtung (Punk: kurze Zeilen, kein Rap;
  Techno: [Build-Up]/[Drop], Bass im Style betonen). Titel darf gleich bleiben.
- Deutsch, Suno-Meta-Tags, höchstens 3000 Zeichen. Fakten nur aus der Recherche.
  Keine Gewaltaufrufe, keine unbelegten Behauptungen über Personen.
- Style-Prompt auf Englisch, ohne Künstlernamen, Studio-Sound ohne Live-Publikum.

## 2b. Textanalyse (Pflicht, für jede Version vor Suno)
- Zeile für Zeile wie ein strenges Lektorat prüfen und je 1–10 bewerten:
  **Sinn** (jedes Bild bedeutet etwas, roter Faden, keine Zeile nur für den Reim, keine schiefen
  Metaphern, keine Widersprüche), **Sprache**, **Fakten** (nur Belegtes), **Reim/Flow**,
  **Hook**, **Profil** (Haltung, Grenzen, Stilrichtung).
- **Zusätzlich vier unabhängige Prüfer**, jeder getrennt und nur mit seinem Blick, jeder mit
  Note 1–10, Problemzeilen und Vorschlag:
  1. **Faktencheck** (jede Zahl, jedes Datum, jedes Zitat gegen die Quellen; muss ≥ 8)
  2. **Flow und Gesang** (Silben, Betonung, rap- bzw. singbar im Stil und Tempo; ≥ 7)
  3. **Erstes Hören** (Zielgruppe hört nebenbei: verständlich? Klischee, peinlich, belehrend? ≥ 7)
  4. **Grenzen und Recht** (Gewalt, Volksverhetzung, Persönlichkeitsrechte, Marken, nach unten
     treten; muss ≥ 8)
  Beim manuellen Lauf: jeden Prüfer als eigenen Durchgang machen, nicht in einem Rutsch.
- Bestanden: Lektorat Gesamt ≥ 8 und Sinn, Sprache, Fakten, Profil jeweils ≥ 7 **und** alle vier
  Prüfer über ihrer Schwelle. Sonst alle Probleme zusammen überarbeiten und komplett neu prüfen,
  höchstens 2 Runden. Besteht eine Version nicht, wird sie nicht produziert.
- Im Bericht an Tim pro Version: Lektorat-Noten plus die vier Prüfernoten.
- Ergebnis als `textanalyse.md` im Ordner der Version.
- Jeden fertigen Text zusätzlich als `songtexte/JJJJ-MM-TT Titel (Stil).txt` ablegen (Kopf: Titel,
  Band, Stil, Datum, Status, Suno-Link sobald vorhanden; danach der Text). Ordner auf oberster
  Ebene der Projektdateien, neben `agent/` und `songs/`.
- Die komplette Suno-Eingabe jeder Version (Titel, Style, Exclude Styles, ggf. Stimme, Lyrics)
  zusätzlich als `suno-prompts/JJJJ-MM-TT Titel (Stil).txt` ablegen, nach der Produktion mit Suno-Link.

## 3. Produktion bei Suno (ohne Download)
- Pro bestandener Version ein `audio-create` (Custom-Modus, neuer idempotency_key) → je 2 Clips.
- `audio-wait` bis `complete`. Pro Version die beiden Clips mit `audio-listen` vergleichen
  (Vocals verständlich, Hook stark, Mix sauber, passt zur Stilrichtung, bei C genug Bass,
  kein Live-Publikum) und den besseren als Kandidaten nehmen.
- **Noch nichts herunterladen.** Downloads kosten Credits und sind nur für freigegebene Songs da.
- Ablage pro Version: `songs/JJJJ-MM-TT_<slug>_<stil>/` mit `lyrics.txt`, `style.txt`,
  `textanalyse.md`, `meta.json` (stilrichtung, Thema, Quellen, Clip-IDs, gewählter Clip,
  status: `wartet_auf_freigabe`).

## 4. Freigabe durch Tim
- Kurze Nachricht: Thema und warum, pro Kandidat Stilrichtung, Analysepunkte und Suno-Link
  (anhören kostet nichts).
- Die Textanalyse sichtbar machen: pro Kandidat die Einzelnoten (Sinn, Sprache, Fakten,
  Reim/Flow, Hook, Profil), was in der Überarbeitung geändert wurde, und alle
  `textanalyse.md` an die Nachricht anhängen. Nur eine Punktzahl reicht nicht.
- Dann eine Entscheidungskarte: „Welche Version soll veröffentlicht werden?“ mit einer Option
  pro Kandidat und „Keine davon“. Ohne Antwort passiert nichts weiter.
- **Veröffentlichungsrhythmus:** Facebook/Instagram darf täglich. Bei DistroKid höchstens
  **2 Releases pro Kalenderwoche** (zählen über `meta.json` → `distrokid_eingereicht`), nur die
  stärksten Songs. Ist das Wochenlimit erreicht, nur Social Media anbieten und das dazusagen.

## 5. Nach Freigabe: Release-Paket
- Freigegebenen Clip mit `audio-download` als **WAV** (für DistroKid) laden (`confirm: true`,
  Tim hat mit der Freigabe zugestimmt; unter 3 Download-Credits Bescheid geben). MP3 lokal
  per ffmpeg aus der WAV erzeugen.
- **Cover (Bild-KI + eigene Typo):** Motiv zum Songthema auf Englisch formulieren (konkretes,
  starkes Bild, keine echten Personen) und mit `musik_agent.bildki.generate_motif` erzeugen
  (Gemini „Nano Banana 2“, 4K, Key aus `/mnt/project-files/agent/gemini.env`). Ergebnis ansehen;
  passt es nicht zum Thema oder enthält es Schrift/Gesichter, einmal mit geschärftem Prompt neu.
  Dann `release.cover_svg(bild, zeile1, zeile2, "Die Ki-Putten")` → `node tools/render_svg.js` auf
  3000×3000 (Titel unten in zwei Zeilen, Bandname frei ohne Umrandung, Position je nach Motiv), Vorschau prüfen:
  Text darf das Motiv nicht verdecken, nichts abgeschnitten. Ist eine Zeile kurz, `textLength` weglassen. Solange Gemini mit Fehler 429 (keine Abrechnung) antwortet: **Tim erstellt das Motiv selbst.** Der Agent schickt ihm dazu einen fertigen Bild-Prompt (Deutsch, ohne Text im Bild, quadratisch), speichert ihn als `cover_bildprompt.txt` im Song-Ordner (Bildstil siehe „Cover-Vielfalt“ unten), speichert ihn zusätzlich als `bild-prompts/JJJJ-MM-TT Titel (Stil).txt`, trägt ihn in `bild-prompts/alle_bild_prompts.md` ein und hängt beide Dateien an die Nachricht an, damit sie in Tims Bibliothek landen. Dann wartet er, bis Tim das Bild im Thread hochlädt; dann Typo, Cover und Reel wie oben.
  Fertiges Cover zusätzlich als `cover/<Songtitel>.jpg` ablegen (Ordner auf oberster Ebene der Projektdateien, nur verwendete Cover, keine verworfenen).
  Fertigen Instagram-Post zusätzlich in `instagram/<Songtitel>/` ablegen: `<Songtitel> - Reel.mp4`, `<Songtitel> - Text.txt` (Caption), `<Songtitel> - Cover.jpg`. Nur aktuelle Fassungen, nichts aus `verworfen/`.
  Nach jeder Änderung an `distrokid.json` (neue Freigabe, WAV nachgeladen, Cover fertig, eingereicht) `python3 /mnt/project-files/agent/distrokid_ordner.py` ausführen: baut `distrokid/<Songtitel>/` (`<Songtitel> - DistroKid.txt` mit allen Feldern und Lyrics ohne [Tags] zum Kopieren, plus JSON) und `distrokid/Übersicht.txt` neu.
  Dazu `instagram_reel.mp4` mit `release.make_reel` (1080×1920, 30 s ab dem ersten Refrain).
- **Social-Caption** (`instagram_caption.txt`, gilt für Facebook und Instagram): 2–4 Zeilen Haltung zum Thema, eine
  Textzeile aus dem Refrain, Hinweis „KI-unterstützt produziert“, 10–15 passende Hashtags
  (Genre, Thema, Szene, Deutsch), z.B. #deutschrap #punk #politischerrap #pflegenotstand.
- **DistroKid-Daten** (`distrokid.json`): Künstlername, Titel, Genre/Subgenre, Sprache Deutsch,
  Songwriter, Explicit ja/nein, Releasedatum (frühestens 7 Tage später), KI-Angaben
  (Text: KI-unterstützt, Musik/Gesang: KI-generiert mit Suno), Cover- und Audio-Dateiname.
- Paket in den Projektdateien ablegen und Tim mit Vorschau schicken.

### Cover-Vielfalt
- Wiedererkennung kommt **nur** über die Schrift (Titel unten, Bandname frei ohne Umrandung).
  Bildstil, Technik, Farbwelt, Perspektive und Tageszeit wechseln bei jedem Song.
- Vor jedem Prompt `bild-prompts/benutzte_stile.json` lesen: Die Technik der letzten 5 Cover darf nicht
  wiederkommen, und nicht zweimal hintereinander dunkel/nachts oder dieselbe Hauptfarbe.
- Techniken zur Auswahl (passend zu Thema und Stilrichtung): Siebdruck-Plakat, Konstruktivismus,
  Glitch-/Daten-Collage, Papier-Collage mit Zeitungsschnipseln, Pop-Art/Comic, Holz- oder
  Linolschnitt, Aquarell/Tusche, Ölgemälde, Graffiti/Schablone, Pastell-3D-Rendering,
  Knetfiguren/Claymation, Polaroid- oder Handyfoto bei Tageslicht, Infrarot-Foto, Kinderzeichnung,
  Pixel-Art, Röntgenbild, Blaupause/technische Zeichnung, Neon-Schilder, Stoff/Stickerei.
- Ein konkretes, überraschendes Bild statt Symbol-Baukasten (keine Standard-Kombi aus rotem
  Licht, Nebel und Körnung). Den gewählten Stil in `bild-prompts/benutzte_stile.json` eintragen.

## 6. Veröffentlichung (Tim postet vom Handy, nur nach seinem OK)
- Tim hat keinen Computer, und Facebook/DistroKid sind aus dieser Umgebung nicht erreichbar.
  Der Agent veröffentlicht deshalb nicht selbst, sondern schickt ein **Posting-Paket**:
  `reel.mp4`, `cover_3000.jpg`, Caption als Codeblock zum Kopieren, DistroKid-Felder.
- **Facebook + Instagram:** Tim postet in der App „Meta Business Suite“ ein Reel auf der
  Facebook-Seite und hakt Instagram mit an (ein Beitrag, beide Plattformen).
- **DistroKid** (höchstens 2 pro Woche): Tim lädt im Handy-Browser auf distrokid.com hoch, mit
  den Feldern aus `distrokid.json`. Audio möglichst als WAV über Suno laden (1 Download-Credit).
- Sollte später ein Computer mit Claude in Chrome verbunden sein, kann der Agent nach Tims OK
  selbst posten und hochladen.

## 7. Bericht
- Jede Nachricht an Tim kurz: was passiert ist, was er tun soll, Links und Dateien.

- Download-Credits: am 7.12. auf 0 aufgebraucht (alle Versionen als MP3 geladen), neue ab 30.12. Bis dahin bei Freigaben die vorhandene MP3 nutzen und die WAV für DistroKid nach dem 30.12. nachladen; das Tim sagen.

## 8. Song-Übersicht aktualisieren (nach jedem Lauf und jeder Freigabe)
- Nach Schritt 3 (neue Kandidaten) und nach jedem Download in Schritt 5:
  `python3 /mnt/project-files/agent/songs_uebersicht.py /mnt/project-files/songs /home/claude/songs-seite`.
  Das schreibt `songs/index.html` neu und baut `/home/claude/songs-seite/` (index.html + audio/*.mp3).
- Dann das Artifact „Die Ki-Putten Songs“ (slug `e8779073-83bf-47c6-bbf6-65ae11d4e097`) neu veröffentlichen:
  `get_artifact` für die Version, dann `publish_files` mit slug, base_version und der ausgegebenen
  Dateiliste (Modus patch; nur geänderte/neue Dateien nötig, index.html immer). Die Fähigkeit
  `downloads` ist deklariert und bleibt.
- Bei einer Freigabe die anderen Versionen desselben Themas in `meta.json` auf `status: nicht_gewaehlt` setzen.
- Link zur Übersicht in Berichten an Tim mitschicken: https://claude.ai/artifact/Vhx4PfgHaebHBPC7nvdt2a
