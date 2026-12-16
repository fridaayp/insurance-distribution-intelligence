"""Navigation helpers: pages are registered once per run in app.py."""
from __future__ import annotations

import streamlit as st


def register_pages(pages: dict) -> None:
    st.session_state["_pages"] = pages


def profile_link(label: str, partner: str | None = None) -> None:
    page = st.session_state.get("_pages", {}).get("profile")
    if page is None:
        return
    st.page_link(
        page, label=label, icon=":material/person_search:",
        query_params={"partner": partner} if partner else None,
    )
