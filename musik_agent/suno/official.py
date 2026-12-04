"""Platzhalter für Sunos offizielle Developer API.

Stand Dezember 2026: Suno betreibt ein Developer-Portal (platform.suno.com), gibt
API-Zugang aber nur an ausgewählte Partner. Öffentliche Endpunkte und Doku gibt es
noch nicht. Sobald du Zugang hast, wird hier `produce` implementiert:
Generierung starten, Status abfragen, MP3s nach `folder` herunterladen.
"""

from __future__ import annotations

import os
from pathlib import Path

from ..lyrics import Song
from .base import SunoBackend, SunoResult


class OfficialApiBackend(SunoBackend):
    name = "official"

    def __init__(self) -> None:
        self.api_key = os.environ.get("SUNO_API_KEY")

    def produce(self, song: Song, folder: Path) -> SunoResult:
        if not self.api_key:
            raise RuntimeError(
                "SUNO_API_KEY fehlt. Zugang gibt es derzeit nur über Sunos Partnerprogramm "
                "(platform.suno.com). Nutze bis dahin SUNO_BACKEND=manual."
            )
        raise NotImplementedError(
            "Die offizielle Suno API ist noch nicht öffentlich dokumentiert. "
            "Sobald du Zugang hast, kann dieses Backend implementiert werden."
        )
