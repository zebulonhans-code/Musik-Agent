from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path

from ..lyrics import Song


@dataclass
class SunoResult:
    status: str  # "audio_fertig" | "warte_auf_audio"
    audio_files: list[Path] = field(default_factory=list)
    hinweis: str = ""


class SunoBackend(ABC):
    """Ein Backend bekommt einen fertigen Song und legt Audio im Songordner ab.

    Neue Backends (z.B. sobald Suno eine öffentliche API freigibt) implementieren
    nur `produce` und werden in `suno/__init__.py` registriert.
    """

    name: str = "base"

    @abstractmethod
    def produce(self, song: Song, folder: Path) -> SunoResult: ...
