"""Schritt 3: Song bei Suno produzieren. Austauschbare Backends."""

from __future__ import annotations

from .base import SunoBackend, SunoResult
from .manual import ManualBackend
from .official import OfficialApiBackend

BACKENDS: dict[str, type[SunoBackend]] = {
    "manual": ManualBackend,
    "official": OfficialApiBackend,
}


def get_backend(name: str) -> SunoBackend:
    try:
        return BACKENDS[name]()
    except KeyError:
        raise ValueError(
            f"Unbekanntes Suno-Backend '{name}'. Verfügbar: {', '.join(BACKENDS)}"
        ) from None


__all__ = ["SunoBackend", "SunoResult", "get_backend", "BACKENDS"]
