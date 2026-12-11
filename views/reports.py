from datetime import date

import streamlit as st

import auth
from utils.calculations import visible_projects
from utils.exports import (meetings_table, projects_table, tasks_table, team_table, to_csv,
                           to_excel)


def show():
    if not auth.is_pi():
        st.error("Only the PI can export reports.")
        return
    st.title("Reports")
    stamp = date.today().isoformat()
    reports = {"Projects": projects_table, "Tasks": tasks_table,
               "Team": team_table, "Meetings": meetings_table}

    st.subheader("Full exports")
    choice = st.selectbox("Report", list(reports))
    frame = reports[choice]()
    st.dataframe(frame, hide_index=True, width="stretch")
    a, b = st.columns(2)
    a.download_button("Download Excel", to_excel({choice: frame}),
                      f"{choice.lower()}_{stamp}.xlsx", type="primary")
    b.download_button("Download CSV", to_csv(frame), f"{choice.lower()}_{stamp}.csv", "text/csv")

    st.subheader("Individual project report")
    projects = {p["id"]: p for p in visible_projects(auth.current_user(), include_archived=True)}
    if not projects:
        st.info("No projects yet.")
        return
    project_id = st.selectbox("Project", list(projects),
                              format_func=lambda i: f"{projects[i]['code']} · {projects[i]['name']}")
    sheets = {name: build(project_id) for name, build in reports.items()}
    safe_code = "".join(c if c.isalnum() or c in "-_" else "_" for c in projects[project_id]["code"])
    st.download_button("Download project report (Excel, 4 sheets)", to_excel(sheets),
                       f"report_{safe_code}_{stamp}.xlsx", type="primary")
    part = st.selectbox("CSV section", list(sheets))
    st.download_button("Download section as CSV", to_csv(sheets[part]),
                       f"{safe_code}_{part.lower()}_{stamp}.csv", "text/csv")
