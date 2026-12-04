"""Cover-Motiv per Bild-KI (Google Gemini, „Nano Banana 2“).

Key: GEMINI_API_KEY als Umgebungsvariable oder in einer env-Datei (z.B. agent/gemini.env).
Titel und Bandname setzt danach `release.make_cover` selbst, damit die Schrift exakt stimmt.
"""

from __future__ import annotations

import base64
import json
import os
import urllib.request
from pathlib import Path

MODEL = os.environ.get("GEMINI_IMAGE_MODEL", "gemini-3.1-flash-image")
ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

STIL = (
    "Album cover artwork, square. Gritty punk / protest poster aesthetic: screen-print and "
    "collage look, halftone dots, torn paper, photocopy grain, bold red, black and off-white, "
    "high contrast, strong single central motif, dramatic composition. Leave the bottom fifth "
    "calm and dark for a title band. No text, no letters, no logos, no real or recognizable people."
)


def load_key(env_file: Path | None = None) -> str:
    key = os.environ.get("GEMINI_API_KEY")
    if not key and env_file and env_file.is_file():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            if line.strip().startswith("GEMINI_API_KEY="):
                key = line.split("=", 1)[1].strip().strip('"').strip("'")
    if not key:
        raise RuntimeError("GEMINI_API_KEY fehlt (Umgebungsvariable oder agent/gemini.env).")
    return key


def generate_motif(motiv: str, dest: Path, *, key: str, size: str = "4K") -> Path:
    """Erzeugt ein quadratisches Motiv-Bild und speichert es als PNG."""
    body = {
        "contents": [{"parts": [{"text": f"{STIL}\n\nMotif: {motiv}"}]}],
        "generationConfig": {
            "responseModalities": ["IMAGE"],
            "imageConfig": {"aspectRatio": "1:1", "imageSize": size},
        },
    }
    req = urllib.request.Request(
        ENDPOINT.format(model=MODEL),
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json", "x-goog-api-key": key},
    )
    with urllib.request.urlopen(req, timeout=180) as resp:
        data = json.loads(resp.read())
    for cand in data.get("candidates", []):
        for part in cand.get("content", {}).get("parts", []):
            inline = part.get("inlineData") or part.get("inline_data")
            if inline and inline.get("data"):
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(base64.b64decode(inline["data"]))
                return dest
    raise RuntimeError(f"Kein Bild in der Antwort: {json.dumps(data)[:500]}")
