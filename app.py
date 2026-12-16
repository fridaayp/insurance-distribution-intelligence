"""Insurance Distribution Intelligence — Streamlit entry point.

Run with:  streamlit run app.py
Pages live in src/views/, shared UI in src/ui/, analytics in src/.
"""
from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))

from src.context import Context, load_data  # noqa: E402
from src.ui.nav import register_pages  # noqa: E402
from src.ui.sidebar import render_sidebar  # noqa: E402
from src.ui.theme import inject_css  # noqa: E402
from src.views import executive, forecast, partner_profile, partners, performance, projects  # noqa: E402

st.set_page_config(
    page_title="Insurance Distribution Intelligence",
    page_icon="assets/logo.png",
    layout="wide",
    initial_sidebar_state="expanded",
)
inject_css()


def _ctx() -> Context:
    return st.session_state["_ctx"]


# Page functions read the shared filter context set by the sidebar on each run.
def overview():
    executive.render(_ctx())


def performance_analysis():
    performance.render(_ctx())


def partnership_intelligence():
    partners.render(_ctx())


def partner_profile_page():
    partner_profile.render(_ctx())


def machine_learning():
    forecast.render(_ctx())


def project_management():
    projects.render(_ctx())


PAGES = {
    "overview": st.Page(overview, title="Executive Overview", icon=":material/dashboard:", url_path="overview", default=True),
    "performance": st.Page(performance_analysis, title="Performance Analysis", icon=":material/analytics:", url_path="performance"),
    "partners": st.Page(partnership_intelligence, title="Partnership Intelligence", icon=":material/handshake:", url_path="partners"),
    "profile": st.Page(partner_profile_page, title="Partner Profile", icon=":material/person_search:", url_path="partner-profile"),
    "ml": st.Page(machine_learning, title="Machine Learning", icon=":material/trending_up:", url_path="forecast"),
    "projects": st.Page(project_management, title="Project Management", icon=":material/assignment:", url_path="projects"),
}

navigation = st.navigation(list(PAGES.values()), position="hidden")
register_pages(PAGES)

data = load_data()
ctx = render_sidebar(data, list(PAGES.values()))
st.session_state["_ctx"] = ctx

if ctx.df.empty and navigation.url_path not in ("forecast", "projects"):
    st.warning("No records match the selected filters. Widen the period or change the partner/channel filter.")
    st.stop()

navigation.run()

st.divider()
with st.expander("Data dictionary & methodology", icon=":material/menu_book:"):
    st.markdown(
        """
- **Premium attainment** = total actual premium ÷ total target premium.
- **Premium shortfall** = target − actual (shown as *surplus* when actual exceeds target).
- **Policy conversion** = total policies issued ÷ total leads.
- **Persistency** = simple mean of monthly row-level persistency rates; not cohort-based or weighted.
- **Underperformance alert** = cumulative partner attainment below the sidebar threshold.
- **Monthly drop alert** = partner premium down ≥30% versus the immediately preceding calendar month.
- **Insights & recommendations** = transparent rules that prompt review; they are not proof of cause.
- **Synthetic data** = generated for this portfolio prototype; no real insurer, customer or partner is represented.
"""
    )
    export = ctx.df.assign(month=ctx.df["month"].dt.strftime("%Y-%m-%d"))
    st.download_button(
        "Download filtered data (CSV)", export.to_csv(index=False).encode("utf-8"),
        "distribution_performance_filtered.csv", "text/csv", icon=":material/download:",
    )
