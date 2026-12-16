"""Reusable HTML components. All data-derived text is escaped."""
from __future__ import annotations

from dataclasses import dataclass, field
from html import escape

import streamlit as st

from src.ui.theme import TONE_COLORS


def _md(html: str) -> None:
    st.markdown(html, unsafe_allow_html=True)


def page_header(title: str, subtitle: str, eyebrow: str | None = None) -> None:
    eyebrow_html = f'<div class="idi-eyebrow">{escape(eyebrow)}</div>' if eyebrow else ""
    _md(
        f'<div class="idi-header">{eyebrow_html}<h1 class="idi-title">{escape(title)}</h1>'
        f'<p class="idi-subtitle">{escape(subtitle)}</p></div>'
    )


def context_bar(items: list[tuple[str, str]]) -> None:
    cells = "".join(
        f'<div><div class="idi-context-label">{escape(label)}</div>'
        f'<div class="idi-context-value">{escape(value)}</div></div>'
        for label, value in items
    )
    _md(f'<div class="idi-context" style="grid-template-columns:repeat({len(items)},minmax(0,1fr))">{cells}</div>')


def section(title: str, subtitle: str | None = None) -> None:
    sub = f"<p>{escape(subtitle)}</p>" if subtitle else ""
    _md(f'<div class="idi-section"><h3>{escape(title)}</h3>{sub}</div>')


@dataclass
class Kpi:
    label: str
    value: str
    note: str = ""
    tone: str | None = None  # colours the left accent bar
    rows: list[tuple[str, str, str]] = field(default_factory=list)  # (label, text, tone)
    help: str = ""
    small: bool = False  # for long text values such as partner names


def kpi_grid(kpis: list[Kpi], cols: int | None = None) -> None:
    cards = []
    for k in kpis:
        accent = f"--accent:{TONE_COLORS[k.tone]};" if k.tone else ""
        rows = "".join(
            f'<div class="idi-kpi-row"><span>{escape(label)}</span>'
            f'<strong class="tone-{tone}">{escape(text)}</strong></div>'
            for label, text, tone in k.rows
        )
        rows_html = f'<div class="idi-kpi-rows">{rows}</div>' if rows else ""
        note = f'<div class="idi-kpi-note">{escape(k.note)}</div>' if k.note else ""
        title = f' title="{escape(k.help)}"' if k.help else ""
        value_class = "idi-kpi-value small" if k.small else "idi-kpi-value"
        cards.append(
            f'<div class="idi-kpi" style="{accent}"{title}>'
            f'<div class="idi-kpi-label">{escape(k.label)}</div>'
            f'<div class="{value_class}">{escape(k.value)}</div>{note}{rows_html}</div>'
        )
    _md(f'<div class="idi-kpis" style="--cols:{cols or len(kpis)}">{"".join(cards)}</div>')


TONE_TAGS = {"good": "Positive", "bad": "Attention", "warn": "Watch", "info": "Context", "neutral": "Note"}


def insight_grid(insights: list[dict], cols: int = 3) -> None:
    """Render insight dicts with keys: title, body, tone."""
    if not insights:
        return
    cards = []
    for item in insights:
        tone = item.get("tone", "neutral")
        color = TONE_COLORS.get(tone, TONE_COLORS["neutral"])
        cards.append(
            f'<div class="idi-insight"><div class="idi-dot" style="background:{color}"></div><div>'
            f'<div class="idi-insight-tag tone-{tone}">{TONE_TAGS.get(tone, "Note")}</div>'
            f'<div class="idi-insight-title">{escape(item["title"])}</div>'
            f'<div class="idi-insight-body">{escape(item["body"])}</div></div></div>'
        )
    _md(f'<div class="idi-insights" style="--cols:{min(cols, len(cards))}">{"".join(cards)}</div>')


def badge(text: str, tone: str = "neutral") -> str:
    return f'<span class="idi-badge {tone}">{escape(text)}</span>'


def action_card(index: int, partner: str, priority: str, signal: str, actions: list[str]) -> None:
    tone = {"critical": "bad", "high": "bad", "medium": "warn"}.get(priority.lower(), "info")
    items = "".join(f"<li>{escape(a)}</li>" for a in actions)
    _md(
        f'<div class="idi-action"><div class="idi-action-head">'
        f'<span class="idi-action-partner">{index:02d} · {escape(partner)}</span>{badge(priority.title(), tone)}</div>'
        f'<div class="idi-action-signal">{escape(signal)}</div><ol>{items}</ol></div>'
    )
