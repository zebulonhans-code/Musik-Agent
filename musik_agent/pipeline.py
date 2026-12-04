"""Die komplette Pipeline: Themen → Songtext → Suno → Ablage."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import anthropic

from . import library
from .config import Settings
from .lyrics import STILRICHTUNGEN, load_profile, write_checked_song
from .research import Topic, TopicReport, research_topics
from .suno import SunoResult, get_backend


@dataclass
class SongRun:
    folder: Path
    titel: str
    suno: SunoResult


def save_report(settings: Settings, report: TopicReport) -> Path:
    settings.songs_dir.mkdir(parents=True, exist_ok=True)
    path = settings.songs_dir / f"themen_{report.datum}.json"
    path.write_text(report.model_dump_json(indent=2) + "\n", encoding="utf-8")
    return path


def load_report(path: Path) -> TopicReport:
    return TopicReport.model_validate(json.loads(path.read_text(encoding="utf-8")))


def next_stil(songs_dir: Path) -> str:
    """Rotation: die Stilrichtung, die bisher am seltensten benutzt wurde."""
    counts = {stil: 0 for stil in STILRICHTUNGEN}
    if songs_dir.is_dir():
        for meta_path in songs_dir.glob("*/meta.json"):
            stil = json.loads(meta_path.read_text(encoding="utf-8")).get("stilrichtung")
            if stil in counts:
                counts[stil] += 1
    return min(counts, key=lambda k: counts[k])  # bei Gleichstand: Reihenfolge in STILRICHTUNGEN


def make_songs(
    client: anthropic.Anthropic,
    settings: Settings,
    topics: list[Topic],
    *,
    profil_path: Path,
    wunsch: str | None = None,
    stil: str = "auto",
) -> list[SongRun]:
    profil = load_profile(profil_path)
    backend = get_backend(settings.suno_backend)
    runs = []
    for topic in topics:
        song_stil = next_stil(settings.songs_dir) if stil == "auto" else stil
        song, reviews = write_checked_song(
            client, model=settings.model, topic=topic, profil=profil, wunsch=wunsch, stil=song_stil
        )
        folder = library.save_song(settings.songs_dir, song, topic, settings.model, stil=song_stil)
        library.save_reviews(folder, reviews)
        if not reviews[-1].bestanden:
            # Text hat die Analyse nicht bestanden: keine Suno-Credits verbrauchen
            runs.append(SongRun(folder=folder, titel=song.titel, suno=SunoResult(
                status="text_abgelehnt",
                hinweis=f"Textanalyse nicht bestanden ({reviews[-1].gesamt}/10), siehe textanalyse.md",
            )))
            continue
        result = backend.produce(song, folder)
        if result.audio_files:
            library.attach_audio(folder, result.audio_files)
        runs.append(SongRun(folder=folder, titel=song.titel, suno=result))
    library.build_index(settings.songs_dir)
    return runs


def run(
    client: anthropic.Anthropic,
    settings: Settings,
    *,
    anzahl_themen: int = 5,
    anzahl_songs: int = 1,
    fokus: str | None = None,
    profil_path: Path,
    wunsch: str | None = None,
    stil: str = "auto",
) -> tuple[TopicReport, list[SongRun]]:
    report = research_topics(
        client, model=settings.model, anzahl=anzahl_themen, fokus=fokus, heute=date.today()
    )
    save_report(settings, report)
    runs = make_songs(
        client, settings, report.themen[:anzahl_songs], profil_path=profil_path, wunsch=wunsch,
        stil=stil,
    )
    return report, runs
