"""Baut /mnt/project-files/distrokid/<Titel>/ aus songs/*/distrokid.json.

Pro Song: "<Titel> - DistroKid.txt" (Felder zum Abtippen/Kopieren am Handy, Lyrics ohne [Tags])
und "<Titel> - distrokid.json". Dazu "Übersicht.txt" mit Stand aller Songs.
Aufruf: python3 distrokid_ordner.py [/mnt/project-files]
"""
import json, re, shutil, sys
from pathlib import Path

BASIS = Path(sys.argv[1] if len(sys.argv) > 1 else "/mnt/project-files")
SONGS, ZIEL, COVER = BASIS / "songs", BASIS / "distrokid", BASIS / "cover"


def lyrics_sauber(text: str) -> str:
    zeilen = []
    for z in text.splitlines():
        z = z.strip()
        if re.fullmatch(r"\[.*\]", z):
            if zeilen and zeilen[-1] != "":
                zeilen.append("")
            continue
        zeilen.append(z)
    return re.sub(r"\n{3,}", "\n\n", "\n".join(zeilen)).strip()


def stand(ordner: Path, meta: dict, titel: str) -> tuple[str, str, str]:
    wavs = list(ordner.glob("*.wav"))
    audio = f"WAV da: {wavs[0].name}" if wavs else "WAV fehlt (Download-Credits erst ab 30.12., dann nachladen)"
    cov = COVER / f"{titel}.jpg"
    cover = f"fertig: cover/{cov.name}" if cov.exists() else "fehlt noch (Motiv von dir nötig)"
    if meta.get("distrokid_eingereicht"):
        upload = f"eingereicht am {meta['distrokid_eingereicht']}"
    elif wavs and cov.exists():
        upload = "bereit zum Hochladen (Wochenlimit 2 Releases beachten)"
    else:
        upload = "noch nicht bereit"
    return audio, cover, upload


def main() -> None:
    ZIEL.mkdir(exist_ok=True)
    uebersicht = []
    for dk in sorted(SONGS.glob("*/distrokid.json")):
        ordner = dk.parent
        d = json.loads(dk.read_text(encoding="utf-8"))
        meta_p = ordner / "meta.json"
        meta = json.loads(meta_p.read_text(encoding="utf-8")) if meta_p.exists() else {}
        if meta.get("status") == "nicht_gewaehlt":
            continue
        titel = d["titel"]
        audio, cover, upload = stand(ordner, meta, titel)
        ki = d.get("ki_angaben", {})
        lyr_p = ordner / "lyrics.txt"
        lyrics = lyrics_sauber(lyr_p.read_text(encoding="utf-8")) if lyr_p.exists() else "(keine lyrics.txt)"
        test = " (Test-Song)" if meta.get("status") in ("test", "audio_fertig") and "geerbt" in ordner.name else ""
        txt = f"""DISTROKID: {titel}{test}
Stand: {upload}

Künstler / Band: {d.get('kuenstler', 'Die Ki-Putten')}
Titel: {titel}
Release-Typ: {d.get('release_typ', 'Single')}
Hauptgenre: {d.get('genre', '')}
Zweites Genre: {d.get('zweites_genre', '')}
Sprache: {d.get('sprache', 'Deutsch')}
Explicit: {'Ja' if d.get('explicit') else 'Nein'}
Instrumental: {'Ja' if d.get('instrumental') else 'Nein'}
Songwriter: dein echter Vor- und Nachname (Pflicht, nicht der Bandname)
Releasedatum: {d.get('releasedatum', 'frühestens 7 Tage nach Upload')}

KI-Angaben:
  Text: {ki.get('text', 'KI-unterstützt')}
  Musik: {ki.get('musik', 'KI-generiert (Suno)')}
  Gesang: {ki.get('gesang', 'KI-generiert (Suno)')}

Audio: {audio}
Cover: {cover}
Suno: {meta.get('suno_link', '')}

LYRICS (zum Kopieren):
{lyrics}
"""
        z = ZIEL / titel
        z.mkdir(exist_ok=True)
        (z / f"{titel} - DistroKid.txt").write_text(txt, encoding="utf-8")
        shutil.copyfile(dk, z / f"{titel} - distrokid.json")
        uebersicht.append(f"{titel}{test}\n  {upload}\n  Audio: {audio}\n  Cover: {cover}\n")
        print(titel, "|", upload)
    (ZIEL / "Übersicht.txt").write_text(
        "DISTROKID-ÜBERSICHT Die Ki-Putten\nHöchstens 2 Releases pro Woche.\n\n" + "\n".join(uebersicht),
        encoding="utf-8")


if __name__ == "__main__":
    main()
