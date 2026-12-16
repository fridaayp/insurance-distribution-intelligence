"""Project Management page: illustrative initiative portfolio and decision log."""
from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from src.ui import theme
from src.ui.components import Kpi, insight_grid, kpi_grid, page_header, section

STATUS_COLORS = {"On track": theme.GOOD, "At risk": theme.WARN, "Delayed": theme.BAD, "Completed": theme.PRIMARY}
RISK_COLORS = {"Low": theme.GOOD, "Medium": theme.WARN, "High": theme.BAD}

PROJECTS = pd.DataFrame([
    ("Partner expansion", "Distribution growth", "Partnerships", "On track", 75, "Medium", "Partner shortlist", 14),
    ("Product launch readiness", "Product implementation", "Product", "At risk", 48, "High", "Readiness review", 7),
    ("Digital channel enablement", "Digital distribution", "Digital", "On track", 62, "Medium", "Pilot validation", 21),
    ("Partner productivity", "Performance improvement", "Distribution", "Delayed", 30, "High", "Recovery plan", 3),
    ("Operational efficiency", "Process improvement", "Operations", "Completed", 100, "Low", "Benefits review", 30),
], columns=["Project", "Workstream", "Owner", "Status", "Progress", "Risk", "Next milestone", "Days to milestone"])


def _priority(row) -> str:
    if row["Status"] == "Delayed" and row["Risk"] == "High":
        return "Critical"
    if row["Status"] == "Delayed" or row["Risk"] == "High":
        return "High"
    return "Monitor"


def _next_action(row) -> str:
    if row["Status"] == "Delayed":
        return "Confirm recovery plan and revised delivery date"
    if row["Risk"] == "High":
        return "Review risk mitigation and accountable owner"
    if row["Days to milestone"] <= 7:
        return "Validate milestone readiness"
    return "Review delivery progress"


def render(ctx=None) -> None:
    page_header(
        "Project Management",
        "Strategic initiatives, execution health, delivery risk and management decisions.",
        eyebrow="Execution",
    )
    st.caption("Illustrative initiative records for demonstration. They are not linked to the distribution dataset.")

    p = PROJECTS
    total, completed = len(p), int((p["Status"] == "Completed").sum())
    on_track = int((p["Status"] == "On track").sum())
    attention = int(p["Status"].isin(["At risk", "Delayed"]).sum())
    high_risk = int((p["Risk"] == "High").sum())
    kpi_grid([
        Kpi("Initiatives", str(total), f"{total - completed} active · {completed} completed"),
        Kpi("On track", str(on_track), f"{on_track / total:.0%} of portfolio", tone="good"),
        Kpi("Need attention", str(attention), f"{high_risk} high-risk", tone="bad" if attention else "good"),
        Kpi("Average progress", f"{p['Progress'].mean():.0f}%", "Mean reported completion", tone="info"),
    ])
    urgent = p[p["Status"] == "Delayed"].sort_values("Days to milestone")
    insight_grid([
        {"title": "Delivery health", "body": f"{attention} of {total} initiatives are at risk or delayed.",
         "tone": "bad" if attention else "good"},
        {"title": "Most urgent",
         "body": (f"{urgent.iloc[0]['Project']} is delayed with {urgent.iloc[0]['Days to milestone']} days to "
                  f"'{urgent.iloc[0]['Next milestone']}'.") if not urgent.empty else "No delayed initiative.",
         "tone": "bad" if not urgent.empty else "good"},
        {"title": "Risk exposure", "body": f"{high_risk} initiative(s) carry a high risk rating.",
         "tone": "warn" if high_risk else "good"},
    ])

    left, right = st.columns([1.3, 1], gap="medium")
    with left:
        section("Execution progress", "Completion by initiative, coloured by delivery status.")
        d = p.sort_values("Progress")
        fig = px.bar(d, x="Progress", y="Project", color="Status", orientation="h", text="Progress",
                     color_discrete_map=STATUS_COLORS, category_orders={"Project": d["Project"].tolist()},
                     custom_data=["Status", "Owner", "Next milestone"], labels={"Project": "", "Progress": ""})
        fig.update_traces(texttemplate="%{x:.0f}%", textposition="outside", cliponaxis=False, marker_cornerradius=4,
                          hovertemplate="<b>%{y}</b><br>%{x:.0f}% · %{customdata[0]}<br>Owner: %{customdata[1]}"
                                        "<br>Next: %{customdata[2]}<extra></extra>")
        fig.update_xaxes(range=[0, 115], ticksuffix="%", dtick=25, showgrid=True, gridcolor=theme.GRID)
        theme.show(fig, 360)
    with right:
        section("Risk profile", "Initiatives by risk rating.")
        r = p["Risk"].value_counts().reindex(["High", "Medium", "Low"], fill_value=0).rename_axis("Risk").reset_index(name="n")
        fig = px.bar(r, x="n", y="Risk", color="Risk", orientation="h", text="n", color_discrete_map=RISK_COLORS,
                     labels={"n": "", "Risk": ""})
        fig.update_traces(textposition="outside", cliponaxis=False, marker_cornerradius=4,
                          hovertemplate="%{y} risk: %{x}<extra></extra>")
        fig.update_xaxes(range=[0, r["n"].max() * 1.35], dtick=1, showgrid=True, gridcolor=theme.GRID)
        theme.show(fig, 360, legend=False)

    section("Management attention queue", "Delayed, at-risk, high-risk, or milestone within 7 days.")
    q = p[p["Status"].isin(["At risk", "Delayed"]) | (p["Risk"] == "High") | (p["Days to milestone"] <= 7)].copy()
    if q.empty:
        st.success("No initiative meets the attention rules.")
    else:
        q["Priority"] = q.apply(_priority, axis=1)
        q["Recommended next action"] = q.apply(_next_action, axis=1)
        q = q.sort_values(["Priority", "Days to milestone"], key=lambda s: s.map({"Critical": 0, "High": 1, "Monitor": 2}) if s.name == "Priority" else s)
        st.dataframe(
            q[["Project", "Owner", "Priority", "Status", "Risk", "Progress", "Next milestone", "Days to milestone", "Recommended next action"]],
            hide_index=True, width="stretch",
            column_config={
                "Progress": st.column_config.ProgressColumn(min_value=0, max_value=100, format="%d%%"),
                "Days to milestone": st.column_config.NumberColumn(format="%d days"),
            },
        )

    section("Project tracker", "Edit to try the workflow. Changes stay in this session; download to keep a copy.")
    edited = st.data_editor(
        p, hide_index=True, width="stretch", num_rows="fixed",
        column_config={
            "Status": st.column_config.SelectboxColumn(options=list(STATUS_COLORS)),
            "Risk": st.column_config.SelectboxColumn(options=list(RISK_COLORS)),
            "Progress": st.column_config.NumberColumn(min_value=0, max_value=100, step=1, format="%d%%"),
            "Days to milestone": st.column_config.NumberColumn(min_value=0, step=1),
        },
    )
    st.download_button("Download tracker (CSV)", edited.to_csv(index=False).encode("utf-8"), "project_tracker.csv",
                       "text/csv", icon=":material/download:")

    section("Decision log", "Record a decision, owner, status and target date.")
    with st.form("decision_log_form"):
        decision = st.text_area("Decision or next action", placeholder="What decision is needed, and why?")
        c1, c2 = st.columns(2)
        with c1:
            project = st.selectbox("Related project", p["Project"].tolist())
            owner = st.text_input("Accountable owner", placeholder="Role or team")
        with c2:
            status = st.selectbox("Decision status", ["Pending", "Approved", "Rejected", "On hold"])
            impact = st.selectbox("Business impact", ["High", "Medium", "Low"])
        due = st.date_input("Target date", value=None, format="DD/MM/YYYY")
        submitted = st.form_submit_button("Add to decision log", width="stretch", type="primary")
    log = st.session_state.setdefault("decision_log", [])
    if submitted:
        if not decision.strip():
            st.warning("Please enter the decision or next action.")
        else:
            log.append({"Related project": project, "Decision or next action": decision.strip(), "Owner": owner.strip(),
                        "Status": status, "Business impact": impact, "Target date": str(due) if due else ""})
            st.toast("Decision added to the log.", icon=":material/check_circle:")
    if log:
        frame = pd.DataFrame(log)
        st.dataframe(frame, hide_index=True, width="stretch")
        st.download_button("Download decision log (CSV)", frame.to_csv(index=False).encode("utf-8"), "decision_log.csv",
                           "text/csv", icon=":material/download:")
    st.caption("Prototype: records live in this browser session only and are not stored in a database.")
