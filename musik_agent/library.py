"""Schritt 4: Songs ablegen und eine Hörseite (index.html) erzeugen."""

from __future__ import annotations

import html
import json
import re
import shutil
import unicodedata
from datetime import datetime
from pathlib import Path

from .lyrics import Song
from .research import Topic

AUDIO_EXTS = {".mp3", ".wav", ".m4a", ".ogg", ".flac"}


def slugify(text: str) -> str:
    text = text.replace("ß", "ss").replace("ä", "ae").replace("ö", "oe").replace("ü", "ue")
    text = text.replace("Ä", "Ae").replace("Ö", "Oe").replace("Ü", "Ue")
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-zA-Z0-9]+", "-", text).strip("-").lower()[:60] or "song"


def save_song(songs_dir: Path, song: Song, topic: Topic, model: str, stil: str | None = None) -> Path:
    now = datetime.now()
    base = f"{now:%Y-%m-%d_%H%M}_{slugify(song.titel)}"
    folder, n = songs_dir / base, 2
    while folder.exists():
        folder, n = songs_dir / f"{base}-{n}", n + 1
    folder.mkdir(parents=True)

    (folder / "lyrics.txt").write_text(song.lyrics + "\n", encoding="utf-8")
    (folder / "style.txt").write_text(song.style + "\n", encoding="utf-8")
    meta = {
        "titel": song.titel,
        "idee": song.idee,
        "style": song.style,
        "stilrichtung": stil,
        "thema": topic.model_dump(),
        "modell": model,
        "erstellt": now.isoformat(timespec="seconds"),
        "audio": [],
        "status": "text_fertig",
    }
    write_meta(folder, meta)
    return folder


def save_reviews(folder: Path, reviews: list) -> None:
    """Schreibt alle Analyse-Runden als textanalyse.md in den Songordner."""
    parts = ["# Textanalyse\n"]
    for i, r in enumerate(reviews, 1):
        parts.append(
            f"## Runde {i}: {r.gesamt}/10 {'(bestanden)' if r.bestanden else '(nicht bestanden)'}\n\n"
            f"Sinn {r.sinn} · Sprache {r.sprache} · Fakten {r.fakten} · Reim/Flow {r.reim_flow} · "
            f"Hook {r.hook} · Profil {r.profil}\n\n{r.fazit}\n"
        )
        for p in r.probleme:
            parts.append(f"- **{p.kategorie}** „{p.zeile}“: {p.erklaerung} → _{p.vorschlag}_")
        for g in getattr(r, "gutachten", []):
            parts.append(f"\n### Prüfer {g.pruefer}: {g.note}/10\n\n{g.fazit}\n")
            for p in g.probleme:
                parts.append(f"- „{p.zeile}“: {p.erklaerung} → _{p.vorschlag}_")
        parts.append("")
    (folder / "textanalyse.md").write_text("\n".join(parts) + "\n", encoding="utf-8")
    meta = read_meta(folder)
    meta["textanalyse"] = {"runden": len(reviews), "gesamt": reviews[-1].gesamt,
                           "bestanden": reviews[-1].bestanden}
    if not reviews[-1].bestanden:
        meta["status"] = "text_abgelehnt"
    write_meta(folder, meta)


def read_meta(folder: Path) -> dict:
    return json.loads((folder / "meta.json").read_text(encoding="utf-8"))


def write_meta(folder: Path, meta: dict) -> None:
    (folder / "meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def attach_audio(folder: Path, audio_files: list[Path]) -> list[str]:
    """Kopiert Audiodateien in den Songordner und trägt sie in meta.json ein."""
    meta = read_meta(folder)
    added = []
    for src in audio_files:
        if src.suffix.lower() not in AUDIO_EXTS:
            raise ValueError(f"Kein unterstütztes Audioformat: {src.name}")
        n = len(meta["audio"]) + 1
        dest = folder / f"{slugify(meta['titel'])}_v{n}{src.suffix.lower()}"
        shutil.copy2(src, dest)
        meta["audio"].append(dest.name)
        added.append(dest.name)
    if meta["audio"]:
        meta["status"] = "audio_fertig"
    write_meta(folder, meta)
    return added


def build_index(songs_dir: Path) -> Path:
    """Erzeugt songs/index.html: alle Songs mit Player und Text, im Browser öffnen."""
    folders = sorted(
        (p for p in songs_dir.iterdir() if (p / "meta.json").is_file()), reverse=True
    ) if songs_dir.is_dir() else []

    cards = []
    for folder in folders:
        meta = read_meta(folder)
        lyrics = (folder / "lyrics.txt").read_text(encoding="utf-8")
        players = "".join(
            f'<audio controls preload="none" src="{html.escape(folder.name)}/{html.escape(a)}"></audio>'
            for a in meta.get("audio", [])
        ) or '<p class="pending">Noch kein Audio. Siehe suno_eingabe.txt im Ordner.</p>'
        cards.append(
            f"""<article>
  <h2>{html.escape(meta['titel'])}</h2>
  <p class="meta">{html.escape(meta['erstellt'][:10])} · Thema: {html.escape(meta['thema']['titel'])}</p>
  <p>{html.escape(meta.get('idee', ''))}</p>
  {players}
  <details><summary>Text</summary><pre>{html.escape(lyrics)}</pre></details>
  <details><summary>Style</summary><pre>{html.escape(meta['style'])}</pre></details>
</article>"""
        )

    page = f"""<!DOCTYPE html>
<html lang="de"><head><meta charset="utf-8"><title>Musik-Agent · Songs</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
body {{ font-family: system-ui, sans-serif; max-width: 760px; margin: 2rem auto; padding: 0 1rem; background: #111; color: #eee; }}
article {{ border: 1px solid #333; border-radius: 8px; padding: 1rem 1.25rem; margin-bottom: 1.25rem; background: #1a1a1a; }}
h1 {{ color: #e33; }} h2 {{ margin: 0 0 .25rem; }}
.meta, .pending {{ color: #999; font-size: .9rem; }}
audio {{ width: 100%; margin: .5rem 0; }}
pre {{ white-space: pre-wrap; font-family: inherit; }}
summary {{ cursor: pointer; color: #e33; }}
</style></head><body>
<h1>Songs</h1>
{''.join(cards) or '<p>Noch keine Songs.</p>'}
</body></html>
"""
    songs_dir.mkdir(parents=True, exist_ok=True)
    index = songs_dir / "index.html"
    index.write_text(page, encoding="utf-8")
    return index
