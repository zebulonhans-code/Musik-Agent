"""End-to-end-Test der Pipeline ohne Netz: echte SDK-Aufrufe gegen einen Fake-Server."""

from __future__ import annotations

import json
from pathlib import Path

import anthropic
import httpx2
import pytest

from musik_agent import library, pipeline
from musik_agent.config import DEFAULT_PROFILE, Settings
from musik_agent.llm import RefusalError
from musik_agent.lyrics import MAX_LYRICS_CHARS, Song, trim_to_limits

TOPICS = {
    "datum": "2026-12-04",
    "themen": [
        {
            "titel": "Mieten",
            "zusammenfassung": "Mieten steigen.",
            "linke_perspektive": "Konzerne profitieren.",
            "fakten": ["+8 %"],
            "bilder": ["Kartons im Flur"],
            "quellen": ["https://example.org"],
            "songpotenzial": 6,
        },
        {
            "titel": "Erbschaftsteuer",
            "zusammenfassung": "Schlupfloch für Milliardenerben.",
            "linke_perspektive": "Wer erbt, zahlt weniger als wer arbeitet.",
            "fakten": ["Steuersatz nahe null bei großen Betriebsvermögen"],
            "bilder": ["Notartermin mit Sekt"],
            "quellen": ["https://example.org/2"],
            "songpotenzial": 9,
        },
    ],
}
SONG = {
    "titel": "Geerbt, nicht verdient",
    "style": "german punk rap, distorted guitars, boom bap drums, 140 bpm, gang vocals",
    "lyrics": "[Verse 1]\nZeile eins\n\n[Chorus]\n(Hey!) Refrain",
    "idee": "Wut auf Erbenprivilegien.",
}


def _msg(content, stop_reason="end_turn"):
    return {
        "id": "msg_test",
        "type": "message",
        "role": "assistant",
        "model": "claude-opus-5-5",
        "content": content,
        "stop_reason": stop_reason,
        "stop_sequence": None,
        "usage": {"input_tokens": 10, "output_tokens": 10},
    }


class FakeServer:
    def __init__(self, refuse=False):
        self.requests: list[dict] = []
        self.refuse = refuse

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        body = json.loads(request.content)
        self.requests.append({"body": body, "headers": dict(request.headers)})
        if self.refuse:
            return httpx2.Response(200, json=_msg([], stop_reason="refusal"))
        fmt = body.get("output_config", {}).get("format")
        if fmt is None:  # Recherche mit Websuche
            assert body["tools"][0]["type"] == "web_search_20260209"
            return httpx2.Response(200, json=_msg([{"type": "text", "text": "Briefing ..."}]))
        props = fmt["schema"]["properties"]
        payload = TOPICS if "themen" in props else SONG
        return httpx2.Response(200, json=_msg([{"type": "text", "text": json.dumps(payload)}]))


def _client(server: FakeServer) -> anthropic.Anthropic:
    return anthropic.Anthropic(
        api_key="test", http_client=httpx2.Client(transport=httpx2.MockTransport(server))
    )


def test_full_run(tmp_path: Path):
    server = FakeServer()
    settings = Settings(model="claude-opus-5-5", songs_dir=tmp_path / "songs", suno_backend="manual")
    report, runs = pipeline.run(_client(server), settings, profil_path=DEFAULT_PROFILE)

    # Bestes Thema zuerst, Song dazu
    assert report.themen[0].titel == "Erbschaftsteuer"
    assert len(runs) == 1
    folder = runs[0].folder
    assert (folder / "lyrics.txt").read_text(encoding="utf-8").startswith("[Verse 1]")
    assert "TITLE" in (folder / "suno_eingabe.txt").read_text(encoding="utf-8")
    assert runs[0].suno.status == "warte_auf_audio"
    assert (settings.songs_dir / "themen_2026-12-04.json").is_file()
    assert "Geerbt, nicht verdient" in (settings.songs_dir / "index.html").read_text(encoding="utf-8")

    # Jede Anfrage: richtiges Modell, Effort gesetzt, Refusal-Fallback aktiv
    assert len(server.requests) == 3
    for r in server.requests:
        assert r["body"]["model"] == "claude-opus-5-5"
        assert r["body"]["fallbacks"] == "default"
        assert "effort" in r["body"]["output_config"]
        assert "server-side-fallback-2026-07-01" in r["headers"]["anthropic-beta"]
    # Künstlerprofil steckt im System-Prompt des Songwriters
    assert "Künstlerprofil" in server.requests[2]["body"]["system"]

    # Audio nachträglich anhängen
    mp3 = tmp_path / "download.mp3"
    mp3.write_bytes(b"ID3fake")
    added = library.attach_audio(folder, [mp3])
    assert added == ["geerbt-nicht-verdient_v1.mp3"]
    assert library.read_meta(folder)["status"] == "audio_fertig"
    index = library.build_index(settings.songs_dir).read_text(encoding="utf-8")
    assert "<audio controls" in index


def test_refusal_is_reported(tmp_path: Path):
    settings = Settings(model="claude-opus-5-5", songs_dir=tmp_path, suno_backend="manual")
    with pytest.raises(RefusalError):
        pipeline.run(_client(FakeServer(refuse=True)), settings, profil_path=DEFAULT_PROFILE)


def test_trim_keeps_section_boundaries():
    lyrics = "\n\n".join(f"[Verse {i}]\n" + "x" * 400 for i in range(12))
    song = trim_to_limits(Song(titel="t", style="a, b", lyrics=lyrics, idee="i"))
    assert len(song.lyrics) <= MAX_LYRICS_CHARS
    assert song.lyrics.rstrip().endswith("x")


def test_slugify():
    assert library.slugify("Größer, Schöner: Ärger!") == "groesser-schoener-aerger"
