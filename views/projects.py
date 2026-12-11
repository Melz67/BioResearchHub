import streamlit as st

import auth
import database as db
import ui
from utils.calculations import project_members, visible_projects
from utils.exports import pretty_date


def _form(project=None):
    key = project["id"] if project else "new"
    members = db.query("SELECT id, full_name, active FROM team_members ORDER BY full_name")
    current = [m["id"] for m in project_members(project["id"], active_only=False)] if project else []
    names = {m["id"]: m["full_name"] + ("" if m["active"] else " (inactive)") for m in members}
    choices = [m["id"] for m in members if m["active"] or m["id"] in current]
    pi_choices = list(choices)
    if project and project["pi_id"] and project["pi_id"] not in pi_choices:
        pi_choices.append(project["pi_id"])

    with st.form(f"project_{key}", clear_on_submit=not project):
        name = st.text_input("Project name *", project["name"] if project else "")
        code = st.text_input("Project code *", project["code"] if project else "")
        description = st.text_area("Description", (project["description"] or "") if project else "")
        left, right = st.columns(2)
        with left:
            start = ui.date_field("Start date", ui.to_date(project["start_date"]) if project else None)
        with right:
            end = ui.date_field("Expected end date", ui.to_date(project["end_date"]) if project else None)
        status = st.selectbox("Status", db.PROJECT_STATUSES,
                              db.PROJECT_STATUSES.index(project["status"]) if project else 0)
        pi = st.selectbox("Project PI", pi_choices, format_func=names.get,
                          index=pi_choices.index(project["pi_id"])
                          if project and project["pi_id"] in pi_choices else 0)
        team = st.multiselect("Project team", choices, current, format_func=names.get)
        if not st.form_submit_button("Save project", type="primary"):
            return

    name, code = name.strip(), code.strip()
    if not name or not code:
        st.error("Project name and code are required.")
        return
    if start and end and end < start:
        st.error("Expected end date cannot be before the start date.")
        return
    if db.query("SELECT 1 FROM projects WHERE code = ? AND id != ?",
                (code, project["id"] if project else 0)):
        st.error("This project code is already used.")
        return
    values = (name, code, description.strip(), ui.iso(start), ui.iso(end), status, pi)
    with db.connect() as con:
        if project:
            project_id = project["id"]
            con.execute("UPDATE projects SET name=?, code=?, description=?, start_date=?, end_date=?, "
                        "status=?, pi_id=? WHERE id=?", values + (project_id,))
            con.execute("DELETE FROM project_members WHERE project_id=?", (project_id,))
        else:
            project_id = con.execute(
                "INSERT INTO projects (name, code, description, start_date, end_date, status, pi_id) "
                "VALUES (?,?,?,?,?,?,?)", values).lastrowid
        con.executemany("INSERT INTO project_members VALUES (?,?)",
                        [(project_id, m) for m in set(team) | ({pi} if pi else set())])
    ui.flash("Project saved.")


def _card(p):
    with st.container(border=True):
        st.subheader(f"{p['code']} · {p['name']}")
        icon = {"Planning": "🔵", "Active": "🟢", "On Hold": "🟠", "Completed": "⚪"}[p["status"]]
        st.write(f"{icon} {p['status']}  |  PI: {p['pi_name'] or '-'}  |  "
                 f"{pretty_date(p['start_date']) or '?'} → {pretty_date(p['end_date']) or 'open'}")
        st.write(p["description"] or "")
        team = ", ".join(m["full_name"] for m in project_members(p["id"])) or "No members"
        st.caption(f"Team: {team}")
        st.progress(p["progress"] / 100, text=f"Progress: {p['progress']}%")


def show():
    user = auth.current_user()
    st.title("Projects")
    if not auth.is_pi():
        projects = visible_projects(user)
        if not projects:
            st.info("You are not assigned to any project yet.")
        for p in projects:
            _card(p)
        return

    view, add, edit = st.tabs(["View", "Add project", "Edit / Archive"])
    with view:
        archived = st.toggle("Show archived projects")
        search = st.text_input("Search by name or code").strip().lower()
        shown = [p for p in visible_projects(user, include_archived=True)
                 if bool(p["archived"]) == archived and search in f"{p['code']} {p['name']}".lower()]
        if not shown:
            st.info("No projects to show.")
        for p in shown:
            _card(p)
    with add:
        _form()
    with edit:
        everything = {p["id"]: p for p in visible_projects(user, include_archived=True)}
        if not everything:
            st.info("No projects yet.")
            return
        chosen = everything[st.selectbox(
            "Project", list(everything),
            format_func=lambda i: f"{everything[i]['code']} · {everything[i]['name']}"
                                  + (" (archived)" if everything[i]["archived"] else ""))]
        _form(chosen)
        label = "Restore project" if chosen["archived"] else "Archive project"
        if st.button(label):
            db.execute("UPDATE projects SET archived = ? WHERE id = ?",
                       (0 if chosen["archived"] else 1, chosen["id"]))
            ui.flash(f"{label.split()[0]}d.")
