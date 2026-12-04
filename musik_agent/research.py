"""Schritt 1: Aktuelle politische Themen per Websuche finden und bewerten."""

from __future__ import annotations

from datetime import date

import anthropic
from pydantic import BaseModel, Field

from . import llm

WEB_SEARCH_TOOL = {"type": "web_search_20260209", "name": "web_search", "max_uses": 12}

RESEARCH_SYSTEM = """Du bist Rechercheur*in für eine politisch linke Hip-Hop/Punk-Band aus Deutschland.
Du findest die Themen, die gerade wirklich diskutiert werden, und prüfst sie auf Songpotenzial:
Betrifft es viele Menschen im Alltag? Gibt es eine klare Ungerechtigkeit, Gewinner und Verlierer?
Gibt es starke Bilder, Zahlen oder Zitate? Arbeite mit Quellen und erfinde nichts.
Die Band macht nicht nur politische Songs, sondern auch Songs über Probleme aus dem echten Leben
(Geldsorgen, Schulden, Burnout, Einsamkeit, Depression, Sucht, Trennung, Nachtschicht,
Zukunftsangst). Auch solche Themen gehören in die Auswahl, belegt durch aktuelle Studien,
Umfragen oder Berichte."""


class Topic(BaseModel):
    titel: str = Field(description="Kurzer Arbeitstitel des Themas")
    zusammenfassung: str = Field(description="2-4 Sätze: Was ist passiert, warum ist es gerade aktuell?")
    linke_perspektive: str = Field(description="Wer verliert, wer profitiert, was ist die linke Kritik?")
    fakten: list[str] = Field(description="Konkrete Zahlen, Fakten, Zitate, die im Text vorkommen können")
    bilder: list[str] = Field(description="Alltagsbilder und Szenen für Songzeilen")
    quellen: list[str] = Field(description="URLs der genutzten Quellen")
    songpotenzial: int = Field(description="1 (schwach) bis 10 (perfekt für einen Song)")


class TopicReport(BaseModel):
    datum: str
    themen: list[Topic]


def research_topics(
    client: anthropic.Anthropic,
    *,
    model: str,
    anzahl: int = 5,
    fokus: str | None = None,
    heute: date | None = None,
) -> TopicReport:
    heute = heute or date.today()
    fokus_text = f"Schwerpunkt: {fokus}." if fokus else "Schwerpunkt: Deutschland, gern auch Europa/Welt, wenn es hier diskutiert wird."

    # 1) Recherche mit Websuche (Freitext mit Quellen)
    briefing = llm.ask(
        client,
        model=model,
        system=RESEARCH_SYSTEM,
        prompt=(
            f"Heute ist der {heute.isoformat()}. Finde die {anzahl} politisch relevantesten Themen "
            f"der letzten 14 Tage. {fokus_text}\n"
            "Suche gezielt nach Nachrichten, Debatten im Bundestag, Protesten, Sozialpolitik, "
            "Mieten, Löhnen, Klima, Rechtsruck, Migration, Reichtum und Steuern, und nach mindestens "
            "einem Lebensthema (was Menschen gerade belastet, z.B. Geld, Psyche, Einsamkeit). Prüfe, dass die "
            "Themen wirklich aktuell sind. Schreibe für jedes Thema ein Briefing mit Fakten, Zahlen, "
            "Bildern und Quellen-URLs."
        ),
        tools=[WEB_SEARCH_TOOL],
        effort="high",
    )
    briefing_text = llm.text_of(briefing)

    # 2) Briefing in feste Struktur überführen (ohne Tools, mit Schema)
    report = llm.ask_structured(
        client,
        model=model,
        system=RESEARCH_SYSTEM,
        prompt=(
            f"Datum: {heute.isoformat()}\n\nHier ist das Recherche-Briefing:\n\n{briefing_text}\n\n"
            "Überführe es in die vorgegebene Struktur. Übernimm nur Fakten und Quellen aus dem Briefing. "
            "Sortiere nach Songpotenzial absteigend."
        ),
        schema=TopicReport,
        effort="low",
    )
    report.themen.sort(key=lambda t: t.songpotenzial, reverse=True)
    return report
