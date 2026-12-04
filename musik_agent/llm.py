"""Dünne Hülle um die Claude API (Anthropic Python SDK)."""

from __future__ import annotations

from typing import Any, TypeVar

import anthropic
from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)

# Server-seitiger Fallback: lehnt das Modell eine Anfrage ab (stop_reason "refusal"),
# übernimmt automatisch ein passendes anderes Modell im selben Aufruf.
FALLBACK_BETA = "server-side-fallback-2026-07-01"
MAX_PAUSE_RESUMES = 5


class RefusalError(RuntimeError):
    """Das Modell (und der Fallback) haben die Anfrage abgelehnt."""


def make_client() -> anthropic.Anthropic:
    # Liest ANTHROPIC_API_KEY oder ein Profil von `ant auth login`.
    return anthropic.Anthropic()


def _check_refusal(response: Any) -> None:
    if response.stop_reason == "refusal":
        details = getattr(response, "stop_details", None)
        explanation = getattr(details, "explanation", None) or "keine Begründung"
        raise RefusalError(f"Anfrage abgelehnt: {explanation}")


def text_of(response: Any) -> str:
    return "".join(b.text for b in response.content if b.type == "text").strip()


def ask(
    client: anthropic.Anthropic,
    *,
    model: str,
    system: str,
    prompt: str,
    tools: list[dict] | None = None,
    effort: str = "high",
    max_tokens: int = 16000,
) -> Any:
    """Freitext-Anfrage, optional mit Server-Tools (z.B. Websuche)."""
    messages: list[dict] = [{"role": "user", "content": prompt}]
    for _ in range(MAX_PAUSE_RESUMES + 1):
        response = client.beta.messages.create(
            model=model,
            max_tokens=max_tokens,
            system=system,
            messages=messages,
            tools=tools or [],
            output_config={"effort": effort},
            betas=[FALLBACK_BETA],
            fallbacks="default",
        )
        _check_refusal(response)
        if response.stop_reason != "pause_turn":
            return response
        # Lange Websuchen pausieren manchmal: Antwort zurückschicken, Server macht weiter.
        messages = [*messages, {"role": "assistant", "content": response.content}]
    return response


def ask_structured(
    client: anthropic.Anthropic,
    *,
    model: str,
    system: str,
    prompt: str,
    schema: type[T],
    effort: str = "high",
    max_tokens: int = 16000,
) -> T:
    """Anfrage mit garantiert gültigem JSON, geparst in ein Pydantic-Modell."""
    response = client.beta.messages.parse(
        model=model,
        max_tokens=max_tokens,
        system=system,
        messages=[{"role": "user", "content": prompt}],
        output_format=schema,
        output_config={"effort": effort},
        betas=[FALLBACK_BETA],
        fallbacks="default",
    )
    _check_refusal(response)
    if response.parsed_output is None:
        raise RuntimeError(f"Keine gültige Antwort erhalten (stop_reason={response.stop_reason})")
    return response.parsed_output
