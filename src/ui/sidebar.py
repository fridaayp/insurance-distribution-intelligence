"""Sidebar: brand, navigation links, global filters, author card."""
from __future__ import annotations

import base64

import pandas as pd
import streamlit as st

from src.context import ALL_CHANNELS, ALL_PARTNERS, ROOT, Context


@st.cache_data(show_spinner=False)
def _logo_b64() -> str:
    return base64.b64encode((ROOT / "assets" / "logo.png").read_bytes()).decode()


def render_sidebar(data: pd.DataFrame, pages: list) -> Context:
    with st.sidebar:
        st.markdown(
            f'<div class="idi-brand"><img src="data:image/png;base64,{_logo_b64()}" alt="">'
            '<div><div class="idi-brand-name">Insurance Distribution Intelligence</div>'
            '<div class="idi-brand-tag">From data to decisions</div></div></div>',
            unsafe_allow_html=True,
        )
        st.divider()
        for page in pages:
            st.page_link(page, width="stretch")
        st.divider()

        st.markdown('<div class="idi-side-label">Global filters</div>', unsafe_allow_html=True)
        partner = st.selectbox(
            "Partner", [ALL_PARTNERS] + sorted(data["partner"].unique()), key="f_partner"
        )
        channels = data["channel"] if partner == ALL_PARTNERS else data.loc[data["partner"] == partner, "channel"]
        channel_options = [ALL_CHANNELS] + sorted(channels.unique())
        if st.session_state.get("f_channel") not in channel_options:
            st.session_state["f_channel"] = ALL_CHANNELS
        channel = st.selectbox("Distribution channel", channel_options, key="f_channel")

        months = sorted(data["month"].dt.to_period("M").unique())
        labels = {m: m.strftime("%b %Y") for m in months}
        default_start = pd.Period("2026-01", "M") if pd.Period("2026-01", "M") in months else months[0]
        st.session_state.setdefault("f_start", default_start)
        c1, c2 = st.columns(2, gap="small")
        with c1:
            start = st.selectbox("From", months, format_func=labels.get, key="f_start")
        end_options = [m for m in months if m >= start]
        if st.session_state.get("f_end") not in end_options:
            st.session_state["f_end"] = end_options[-1]
        with c2:
            end = st.selectbox("To", end_options, format_func=labels.get, key="f_end")

        threshold = st.slider(
            "Underperformance threshold",
            min_value=50, max_value=110, value=85, step=5, format="%d%%", key="f_threshold",
            help="Partners whose cumulative premium attainment is below this level are flagged for review.",
        ) / 100

        if st.button("Reset filters", width="stretch", type="tertiary"):
            for key in ("f_partner", "f_channel", "f_start", "f_end", "f_threshold"):
                st.session_state.pop(key, None)
            st.rerun()

        st.divider()
        st.markdown(
            '<div class="idi-author"><div class="idi-avatar">FY</div><div>'
            '<div class="idi-author-name">Frida Yuniar Prastika</div>'
            '<div class="idi-author-role">Partnerships · Distribution · Analytics</div></div></div>'
            '<div class="idi-author-note">Portfolio prototype · Synthetic data only</div>',
            unsafe_allow_html=True,
        )

    return Context(data=data, partner=partner, channel=channel, start=start, end=end, threshold=threshold)
