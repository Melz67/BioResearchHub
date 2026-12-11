import pandas as pd
import plotly.express as px
import streamlit as st

import auth
import database as db
from utils.calculations import tasks_frame, upcoming_meetings, visible_projects
from utils.exports import pretty_date


def _chart(frame, column, order, title):
    counts = frame[column].value_counts().reindex(order, fill_value=0).reset_index()
    counts.columns = [title, "Tasks"]
    figure = px.bar(counts, x=title, y="Tasks", color_discrete_sequence=["#0F766E"])
    figure.update_layout(height=300, margin=dict(l=0, r=0, t=10, b=0))
    figure.update_yaxes(rangemode="tozero", dtick=1 if counts["Tasks"].max() <= 10 else None)
    st.subheader(f"Tasks by {title.lower()}")
    st.plotly_chart(figure, width="stretch")


def show():
    user = auth.current_user()
    st.title("Dashboard")
    projects = visible_projects(user)
    tasks = tasks_frame(user)
    ids = [p["id"] for p in projects]
    meetings = upcoming_meetings(ids)
    if auth.is_pi():
        members = db.query("SELECT COUNT(*) AS n FROM team_members WHERE active = 1")[0]["n"]
    else:
        marks = ",".join("?" * len(ids)) or "NULL"
        members = db.query(
            "SELECT COUNT(DISTINCT m.id) AS n FROM project_members pm JOIN team_members m "
            f"ON m.id = pm.member_id WHERE m.active = 1 AND pm.project_id IN ({marks})", ids)[0]["n"]

    completed = int((tasks["status"] == "Completed").sum())
    values = [
        ("Active projects", sum(p["status"] == "Active" for p in projects)),
        ("Team members", members),
        ("Total tasks" if auth.is_pi() else "My tasks", len(tasks)),
        ("Completed", completed),
        ("Pending", len(tasks) - completed),
        ("Overdue", int(tasks["overdue"].sum())),
        ("Upcoming meetings", len(meetings)),
    ]
    for column, (label, value) in zip(st.columns(4) + st.columns(4), values):
        column.metric(label, value, border=True)

    st.subheader("Project progress")
    if not projects:
        st.info("No projects yet.")
    for p in projects:
        st.progress(p["progress"] / 100,
                    text=f"{p['code']} · {p['name']}: {p['progress']}% "
                         f"({p['done_tasks']}/{p['total_tasks']} tasks)")

    left, right = st.columns(2)
    with left:
        _chart(tasks, "status", db.TASK_STATUSES, "Status")
    with right:
        _chart(tasks, "priority", db.PRIORITIES, "Priority")

    left, right = st.columns(2)
    with left:
        st.subheader("Upcoming deadlines")
        due = tasks[(tasks["status"] != "Completed") & tasks["due_date"].notna()].head(8)
        if due.empty:
            st.info("No open deadlines.")
        else:
            st.dataframe(pd.DataFrame({
                "Due": due["due_date"].map(pretty_date), "Task": due["title"],
                "Project": due["code"], "Assigned to": due["assignee"],
                "State": due["overdue"].map({True: "🔴 Overdue", False: "🟢 On time"}),
            }), hide_index=True, width="stretch")
        st.subheader("Upcoming meetings")
        if meetings:
            st.dataframe([{**m, "Date": pretty_date(m["Date"])} for m in meetings],
                         hide_index=True, width="stretch")
        else:
            st.info("No upcoming meetings.")
    with right:
        st.subheader("Recent activity")
        activity = [(r.updated_at, f"Task **{r.title}** ({r.code}): {r.status}")
                    for r in tasks.itertuples()]
        marks = ",".join("?" * len(ids)) or "NULL"
        activity += [(m["updated_at"], f"Meeting **{m['title']}** ({m['code']}) saved")
                     for m in db.query(
                         "SELECT m.title, m.updated_at, p.code FROM meetings m JOIN projects p "
                         f"ON p.id = m.project_id WHERE m.project_id IN ({marks})", ids)]
        if not activity:
            st.info("Nothing yet. Add a task or a meeting.")
        for when, text in sorted(activity, reverse=True)[:8]:
            st.markdown(f"- {text}  \n  :gray[{when[:16]}]")
