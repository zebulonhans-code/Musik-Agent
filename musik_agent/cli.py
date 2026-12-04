"""Kommandozeile: `musik-agent --help`."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import library, pipeline
from .config import DEFAULT_PROFILE, Settings


def _client():
    from .llm import make_client

    return make_client()


def cmd_themen(args, settings: Settings) -> None:
    from .research import research_topics

    report = research_topics(_client(), model=settings.model, anzahl=args.anzahl, fokus=args.fokus)
    path = pipeline.save_report(settings, report)
    for i, t in enumerate(report.themen, 1):
        print(f"{i}. [{t.songpotenzial}/10] {t.titel}\n   {t.zusammenfassung}\n")
    print(f"Gespeichert: {path}\nSong dazu: musik-agent song --themen-datei {path} --nr 1")


def cmd_song(args, settings: Settings) -> None:
    report = pipeline.load_report(Path(args.themen_datei))
    idx = args.nr - 1
    if not 0 <= idx < len(report.themen):
        sys.exit(f"Thema Nr. {args.nr} gibt es nicht (1 bis {len(report.themen)}).")
    runs = pipeline.make_songs(
        _client(), settings, [report.themen[idx]], profil_path=Path(args.profil), wunsch=args.wunsch,
        stil=args.stil,
    )
    _print_runs(runs, settings)


def cmd_run(args, settings: Settings) -> None:
    report, runs = pipeline.run(
        _client(),
        settings,
        anzahl_themen=args.anzahl,
        anzahl_songs=args.songs,
        fokus=args.fokus,
        profil_path=Path(args.profil),
        wunsch=args.wunsch,
        stil=args.stil,
    )
    print("Themen:")
    for i, t in enumerate(report.themen, 1):
        print(f"  {i}. [{t.songpotenzial}/10] {t.titel}")
    print()
    _print_runs(runs, settings)


def cmd_audio(args, settings: Settings) -> None:
    added = library.attach_audio(Path(args.ordner), [Path(f) for f in args.dateien])
    index = library.build_index(settings.songs_dir)
    print(f"Hinzugefügt: {', '.join(added)}\nAnhören: {index.resolve()}")


def cmd_release(args, settings: Settings) -> None:
    from . import release

    folder = Path(args.ordner)
    meta = library.read_meta(folder)
    cover = release.make_cover(Path(args.bild), folder / "cover_3000.jpg", meta["titel"], args.kuenstler)
    audio = folder / args.audio if args.audio else folder / meta["audio"][0]
    reel = release.make_reel(cover, audio, folder / "instagram_reel.mp4", start_s=args.start)
    print(f"Cover: {cover}\nReel: {reel}")


def cmd_index(args, settings: Settings) -> None:
    print(library.build_index(settings.songs_dir).resolve())


def _print_runs(runs, settings: Settings) -> None:
    for r in runs:
        print(f"♪ {r.titel}\n  Ordner: {r.folder}\n  {r.suno.hinweis}\n")
    print(f"Übersicht: {(settings.songs_dir / 'index.html').resolve()}")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="musik-agent",
        description="Recherchiert aktuelle politische Themen, schreibt Songtexte und bereitet sie für Suno vor.",
    )
    sub = p.add_subparsers(dest="cmd", required=True)

    def profil_arg(sp):
        sp.add_argument("--profil", default=str(DEFAULT_PROFILE), help="Künstlerprofil (Markdown)")
        sp.add_argument("--wunsch", help="Zusätzlicher Wunsch für den Text, z.B. 'kürzer, wütender'")
        sp.add_argument("--stil", default="auto", choices=["auto", "rap-punk", "punk", "rap-techno", "tanz-rap"],
                        help="Stilrichtung; auto rotiert (Standard)")

    sp = sub.add_parser("run", help="Alles: Themen recherchieren, Songs schreiben, für Suno vorbereiten")
    sp.add_argument("--anzahl", type=int, default=5, help="Wie viele Themen recherchieren")
    sp.add_argument("--songs", type=int, default=1, help="Zu wie vielen Top-Themen ein Song entsteht")
    sp.add_argument("--fokus", help="Themenschwerpunkt, z.B. 'Mieten in Berlin'")
    profil_arg(sp)
    sp.set_defaults(func=cmd_run)

    sp = sub.add_parser("themen", help="Nur Themen recherchieren")
    sp.add_argument("--anzahl", type=int, default=5)
    sp.add_argument("--fokus")
    sp.set_defaults(func=cmd_themen)

    sp = sub.add_parser("song", help="Song zu einem bereits recherchierten Thema")
    sp.add_argument("--themen-datei", required=True)
    sp.add_argument("--nr", type=int, default=1)
    profil_arg(sp)
    sp.set_defaults(func=cmd_song)

    sp = sub.add_parser("audio", help="Heruntergeladene Suno-MP3s zu einem Song hinzufügen")
    sp.add_argument("ordner", help="Songordner unter songs/")
    sp.add_argument("dateien", nargs="+", help="Audiodateien")
    sp.set_defaults(func=cmd_audio)

    sp = sub.add_parser("release", help="Cover (3000×3000) und Instagram-Reel für einen Song bauen")
    sp.add_argument("ordner", help="Songordner")
    sp.add_argument("bild", help="Coverbild (z.B. von Suno), wird zugeschnitten und skaliert")
    sp.add_argument("--audio", help="Audiodatei im Ordner (Standard: erste)")
    sp.add_argument("--kuenstler", help="Künstlername fürs Cover")
    sp.add_argument("--start", type=float, default=30.0, help="Start des Reel-Ausschnitts in Sekunden")
    sp.set_defaults(func=cmd_release)

    sp = sub.add_parser("index", help="songs/index.html neu bauen")
    sp.set_defaults(func=cmd_index)
    return p


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    args.func(args, Settings.from_env())


if __name__ == "__main__":
    main()
