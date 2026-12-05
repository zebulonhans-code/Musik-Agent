"""Standard-Backend: legt eine fertige Eingabe zum Einfügen in Suno ab.

Funktioniert ohne API-Zugang und ohne Risiko für deinen Suno-Account.
"""

from __future__ import annotations

from pathlib import Path

from ..lyrics import Song
from .base import SunoBackend, SunoResult

ANLEITUNG = """\
So produzierst du den Song bei Suno
===================================

Weg A: suno.com (Browser oder App)
  1. https://suno.com/create öffnen und "Custom" (Advanced) wählen.
  2. TITLE, STYLE und LYRICS unten jeweils ins passende Feld kopieren.
  3. Create drücken. Suno macht zwei Versionen.
  4. Gefällt dir eine: Download > MP3 (oder WAV).
  5. Im Projektordner ausführen:
       musik-agent audio "{folder}" ~/Downloads/DATEI.mp3
     Dann liegt das Audio beim Text und erscheint in songs/index.html.

Weg B: Suno MCP in Claude (Beta, Early Access: https://suno.com/mcp)
  Sag Claude: "Produziere diesen Song mit Suno" und füge den Block unten ein.
  Der Song landet in deiner Suno-Bibliothek, Download dann wie bei Weg A.
"""


class ManualBackend(SunoBackend):
    name = "manual"

    def produce(self, song: Song, folder: Path) -> SunoResult:
        eingabe = (
            ANLEITUNG.format(folder=folder)
            + "\n---------------- TITLE ----------------\n"
            + song.titel
            + "\n\n---------------- STYLE ----------------\n"
            + song.style
            + "\n\n---------------- LYRICS ----------------\n"
            + song.lyrics
            + "\n"
        )
        path = folder / "suno_eingabe.txt"
        path.write_text(eingabe, encoding="utf-8")
        return SunoResult(
            status="warte_auf_audio",
            hinweis=f"Suno-Eingabe liegt bereit: {path}",
        )
