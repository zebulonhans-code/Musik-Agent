"""Einstellungen aus Umgebungsvariablen (und optional einer .env-Datei)."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parent
DEFAULT_PROFILE = PACKAGE_DIR / "kuenstlerprofil.md"


def load_dotenv(path: Path = Path(".env")) -> None:
    """Liest einfache KEY=VALUE-Zeilen. Bereits gesetzte Variablen gewinnen."""
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        value = value.strip().strip('"').strip("'")
        if value:
            os.environ.setdefault(key.strip(), value)


@dataclass(frozen=True)
class Settings:
    model: str
    songs_dir: Path
    suno_backend: str

    @classmethod
    def from_env(cls) -> "Settings":
        load_dotenv()
        return cls(
            model=os.environ.get("MUSIK_AGENT_MODEL", "claude-opus-5-5"),
            songs_dir=Path(os.environ.get("MUSIK_AGENT_SONGS_DIR", "songs")),
            suno_backend=os.environ.get("SUNO_BACKEND", "manual"),
        )
