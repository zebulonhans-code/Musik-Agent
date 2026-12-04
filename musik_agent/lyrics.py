"""Schritt 2: Songtext und Suno-Style-Prompt zu einem Thema schreiben."""

from __future__ import annotations

from pathlib import Path

import anthropic
from pydantic import BaseModel, Field

from . import llm
from .research import Topic

# Suno-Grenzen (Custom Mode, aktuelle Modelle). Etwas Puffer eingeplant.
MAX_LYRICS_CHARS = 3000
MAX_STYLE_CHARS = 900


class Song(BaseModel):
    titel: str = Field(description="Songtitel, kurz und einprägsam")
    style: str = Field(
        description=(
            "Suno-Style-Prompt auf Englisch: Genres, Instrumente, Tempo/BPM, Stimme, Stimmung. "
            "Komma-getrennt, KEINE Künstler- oder Bandnamen, Studio-Sound ohne Live-Publikum."
        )
    )
    lyrics: str = Field(
        description=(
            "Kompletter Songtext auf Deutsch mit Suno-Meta-Tags in eckigen Klammern, z.B. "
            "[Intro], [Verse 1], [Pre-Chorus], [Chorus], [Bridge], [Outro]."
        )
    )
    idee: str = Field(description="1-2 Sätze: Kernaussage und Dramaturgie des Songs")


LYRICS_SYSTEM = """Du bist Songwriter*in einer deutschen Band, die Rap und Punk mischt.
Halte dich an das Künstlerprofil. Schreibe originelle Texte: keine Kopien oder Zitate bestehender Songs,
keine Floskeln wie "wir stehen auf" ohne konkretes Bild.

Format-Regeln für Suno:
- Struktur über Meta-Tags in eckigen Klammern, jede Sektion beginnt mit einem Tag.
- Gut funktioniert: [Intro], [Verse 1], [Pre-Chorus], [Chorus], [Verse 2], [Bridge], [Breakdown], [Chorus], [Outro].
- Regieanweisungen ebenfalls in eckigen Klammern, z.B. [Gang Vocals], [Guitar Solo], [Beat Drop].
- Shouts im Refrain in Großbuchstaben, als gestapelte Studio-Vocals (kein Live-Publikum).
- Songtext höchstens {max_lyrics} Zeichen, Style-Prompt höchstens {max_style} Zeichen.
- Im Style-Prompt nie Namen echter Künstler*innen nennen (Suno blockiert das)."""


def load_profile(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def write_song(
    client: anthropic.Anthropic,
    *,
    model: str,
    topic: Topic,
    profil: str,
    wunsch: str | None = None,
) -> Song:
    system = (
        LYRICS_SYSTEM.format(max_lyrics=MAX_LYRICS_CHARS, max_style=MAX_STYLE_CHARS)
        + "\n\n"
        + profil
    )
    fakten = "\n".join(f"- {f}" for f in topic.fakten)
    bilder = "\n".join(f"- {b}" for b in topic.bilder)
    prompt = (
        f"Thema: {topic.titel}\n\n"
        f"Worum es geht: {topic.zusammenfassung}\n\n"
        f"Linke Perspektive: {topic.linke_perspektive}\n\n"
        f"Fakten:\n{fakten}\n\nBilder:\n{bilder}\n\n"
        + (f"Zusätzlicher Wunsch: {wunsch}\n\n" if wunsch else "")
        + "Schreibe den Song."
    )
    song = llm.ask_structured(
        client, model=model, system=system, prompt=prompt, schema=Song, effort="high"
    )
    return trim_to_limits(song)


def trim_to_limits(song: Song) -> Song:
    """Kürzt zur Sicherheit, falls das Modell die Grenzen reißt."""
    style = song.style
    if len(style) > MAX_STYLE_CHARS:
        style = style[:MAX_STYLE_CHARS].rsplit(",", 1)[0]
    lyrics = song.lyrics
    if len(lyrics) > MAX_LYRICS_CHARS:
        # An einer Sektionsgrenze abschneiden, nicht mitten in der Zeile
        cut = lyrics[:MAX_LYRICS_CHARS]
        lyrics = cut[: cut.rfind("\n[")] if "\n[" in cut else cut
    return song.model_copy(update={"style": style, "lyrics": lyrics.strip()})
