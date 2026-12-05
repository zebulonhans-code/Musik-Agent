"""Schritt 2: Songtext und Suno-Style-Prompt zu einem Thema schreiben."""

from __future__ import annotations

from pathlib import Path

import anthropic
from pydantic.json_schema import SkipJsonSchema
from pydantic import BaseModel, Field

from . import llm
from .research import Topic

# Suno-Grenzen (Custom Mode, aktuelle Modelle). Etwas Puffer eingeplant.
MAX_LYRICS_CHARS = 3000
MAX_STYLE_CHARS = 900


STILRICHTUNGEN = {
    "rap-punk": "A) Rap-Punk",
    "punk": "B) Reiner Punk",
    "rap-techno": "C) Rap-Techno mit Punk-Einfluss, viel Bass",
    "tanz-rap": "D) Tanz-Rap: Deutschrap über Drum and Bass, tanzbar, viel Bass",
}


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
    stil: str = "rap-punk",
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
        + f"Stilrichtung laut Künstlerprofil: {STILRICHTUNGEN[stil]}\n\n"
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


# ---------------------------------------------------------------------------
# Textanalyse: prüft, ob der Text Sinn ergibt, bevor Suno Credits verbraucht
# ---------------------------------------------------------------------------

PASS_SCORE = 8
MAX_REVISIONS = 2


class Problem(BaseModel):
    zeile: str = Field(description="Die betroffene Zeile wörtlich")
    kategorie: str = Field(
        description="sinn | logik | grammatik | fakten | reim_flow | hook | profil"
    )
    erklaerung: str = Field(description="Was genau nicht stimmt")
    vorschlag: str = Field(description="Konkrete bessere Zeile")


class Gutachten(BaseModel):
    """Urteil eines zusätzlichen, spezialisierten Prüfers."""
    note: int = Field(description="1-10: Wie gut besteht der Text in deinem Prüfbereich?")
    probleme: list[Problem]
    fazit: str = Field(description="1-2 Sätze")
    pruefer: SkipJsonSchema[str] = ""


# Zusätzliche Prüfer neben dem Lektorat. Jeder sieht nur seinen Bereich und muss bestehen.
PRUEFER: dict[str, tuple[str, int]] = {
    "Faktencheck": (
        "Du prüfst ausschließlich Fakten. Gehe jede Zahl, jedes Datum, jeden Ort, jede Person und "
        "jedes Zitat im Text durch und gleiche es mit den belegten Fakten ab. Alles, was nicht "
        "belegt ist, zu genau ist (z.B. gerundete Zahlen als exakt dargestellt) oder falsch "
        "zugeordnet wird, ist ein Problem. Meinung und Zuspitzung sind erlaubt, falsche Tatsachen nicht.",
        8,
    ),
    "Flow und Gesang": (
        "Du bist Produzent*in. Prüfe, ob sich jede Zeile im angegebenen Stil und Tempo rappen bzw. "
        "singen lässt: Silbenzahl pro Zeile ähnlich, keine Zungenbrecher, Betonung auf natürlichen "
        "Silben, Refrain kurz genug zum Mitrufen, Abschnitte nicht zu lang für den Stil.",
        7,
    ),
    "Erstes Hören": (
        "Du bist jemand aus der Zielgruppe und hörst den Song zum ersten Mal nebenbei. Verstehst du "
        "beim ersten Hören, worum es geht? Wo steigst du aus? Welche Zeilen sind Klischee, peinlich "
        "oder belehrend? Was bleibt hängen? Sei ehrlich wie ein Freund, nicht höflich.",
        7,
    ),
    "Grenzen und Recht": (
        "Du prüfst rechtliche und inhaltliche Grenzen: keine Gewaltaufrufe, keine Volksverhetzung, "
        "keine unbelegten Tatsachenbehauptungen über reale Personen, keine Beleidigung von "
        "Privatpersonen, keine geschützten Markennamen als Angriff, kein Treten nach unten "
        "(gegen Arme, Geflüchtete, Kranke). Satire gegen Mächtige ist erlaubt.",
        8,
    ),
}


class Review(BaseModel):
    sinn: int = Field(description="1-10: Ergibt jede Zeile Sinn, roter Faden, klare Aussage?")
    sprache: int = Field(description="1-10: Grammatik, natürliches Deutsch, keine Füllwörter nur für den Reim")
    fakten: int = Field(description="1-10: Stimmen alle Fakten mit der Recherche überein?")
    reim_flow: int = Field(description="1-10: Reime, Silben, Rapbarkeit")
    hook: int = Field(description="1-10: Bleibt der Refrain hängen, passt er zur Aussage?")
    profil: int = Field(description="1-10: Passt zum Künstlerprofil, hält dessen Grenzen ein?")
    gesamt: int = Field(description="1-10 Gesamturteil")
    probleme: list[Problem]
    fazit: str = Field(description="2-3 Sätze Gesamteinschätzung")
    gutachten: SkipJsonSchema[list[Gutachten]] = []

    @property
    def bestanden(self) -> bool:
        kritisch = min(self.sinn, self.sprache, self.fakten, self.profil)
        lektorat_ok = self.gesamt >= PASS_SCORE and kritisch >= PASS_SCORE - 1
        return lektorat_ok and all(g.note >= PRUEFER[g.pruefer][1] for g in self.gutachten)

    def alle_probleme(self) -> list[Problem]:
        return list(self.probleme) + [p for g in self.gutachten for p in g.probleme]


REVIEW_SYSTEM = """Du bist strenge*r Lektor*in für deutschsprachige Rap- und Punktexte.
Du prüfst Zeile für Zeile, ob der Text Sinn ergibt: Jedes Bild muss etwas bedeuten,
keine Zeile darf nur für den Reim existieren, Metaphern dürfen nicht schief sein,
Aussagen dürfen sich nicht widersprechen. Prüfe Fakten gegen die Recherche.
Sei konkret und ehrlich, lobe nichts, was schwach ist. Suno-Meta-Tags in eckigen
Klammern sind Regieanweisungen und keine Fehler."""


def review_song(
    client: anthropic.Anthropic, *, model: str, song: Song, topic: Topic, profil: str
) -> Review:
    fakten = "\n".join(f"- {f}" for f in topic.fakten)
    prompt = (
        f"Künstlerprofil:\n{profil}\n\nThema: {topic.titel}\n{topic.zusammenfassung}\n\n"
        f"Belegte Fakten aus der Recherche:\n{fakten}\n\n"
        f"Titel: {song.titel}\n\nText:\n{song.lyrics}\n\nAnalysiere den Text."
    )
    review = llm.ask_structured(
        client, model=model, system=REVIEW_SYSTEM, prompt=prompt, schema=Review, effort="high"
    )
    for name, (aufgabe, _) in PRUEFER.items():
        gutachten = llm.ask_structured(
            client, model=model, system=aufgabe, schema=Gutachten, effort="high",
            prompt=prompt.replace("Analysiere den Text.", f"Stil: {song.style}\n\nPrüfe den Text."),
        )
        gutachten.pruefer = name
        review.gutachten.append(gutachten)
    return review


def revise_song(
    client: anthropic.Anthropic, *, model: str, song: Song, review: Review, profil: str
) -> Song:
    probleme = "\n".join(
        f"- [{p.kategorie}] \"{p.zeile}\": {p.erklaerung} Vorschlag: {p.vorschlag}"
        for p in review.alle_probleme()
    )
    system = (
        LYRICS_SYSTEM.format(max_lyrics=MAX_LYRICS_CHARS, max_style=MAX_STYLE_CHARS)
        + "\n\n"
        + profil
    )
    prompt = (
        f"Überarbeite diesen Song. Behalte, was gut ist, behebe alle Probleme.\n\n"
        f"Titel: {song.titel}\nStyle: {song.style}\n\nText:\n{song.lyrics}\n\n"
        f"Lektorat ({review.gesamt}/10): {review.fazit}\n\nProbleme:\n{probleme}"
    )
    revised = llm.ask_structured(
        client, model=model, system=system, prompt=prompt, schema=Song, effort="high"
    )
    return trim_to_limits(revised)


def write_checked_song(
    client: anthropic.Anthropic,
    *,
    model: str,
    topic: Topic,
    profil: str,
    wunsch: str | None = None,
    stil: str = "rap-punk",
) -> tuple[Song, list[Review]]:
    """Schreiben → Analyse → ggf. überarbeiten, bis der Text besteht (max. 2 Runden)."""
    song = write_song(client, model=model, topic=topic, profil=profil, wunsch=wunsch, stil=stil)
    reviews = [review_song(client, model=model, song=song, topic=topic, profil=profil)]
    while not reviews[-1].bestanden and len(reviews) <= MAX_REVISIONS:
        song = revise_song(client, model=model, song=song, review=reviews[-1], profil=profil)
        reviews.append(review_song(client, model=model, song=song, topic=topic, profil=profil))
    return song, reviews
