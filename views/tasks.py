from datetime import date

import pandas as pd
import streamlit as st

import auth
import database as db
import ui
from utils.calculations import project_members, tasks_frame, visible_projects
from utils.exports import pretty_date


def _filters(tasks):
    columns = st.columns(4)
    for column, (label, field) in zip(columns, [("Project", "project"), ("Assigned to", "assignee"),
                                                ("Priority", "priority"), ("Status", "status")]):
        chosen = column.multiselect(label, sorted(tasks[field].unique()), placeholder="All")
        if chosen:
            tasks = tasks[tasks[field].isin(chosen)]
    search = st.text_input("Search title or description").strip().lower()
    if search:
        text = (tasks["title"] + " " + tasks["description"].fillna("")).str.lower()
        tasks = tasks[text.str.contains(search, regex=False)]
    if st.checkbox("Overdue only"):
        tasks = tasks[tasks["overdue"]]
    return tasks


def _table(tasks):
    if tasks.empty:
        st.info("No tasks match.")
        return
    st.dataframe(pd.DataFrame({
        "Task": tasks["title"], "Project": tasks["code"], "Assigned to": tasks["assignee"],
        "Priority": tasks["priority"], "Status": tasks["status"],
        "Start": tasks["start_date"].map(pretty_date), "Due": tasks["due_date"].map(pretty_date),
        "Created": tasks["created_at"].map(pretty_date),
        "Overdue": tasks["overdue"].map({True: "🔴 Yes", False: ""}),
        "Description": tasks["description"],
    }), hide_index=True, width="stretch")


def _form(projects, task=None):
    names = {p["id"]: f"{p['code']} · {p['name']}" for p in projects}
    key = task["id"] if task else "new"
    project_id = st.selectbox(
        "Project", list(names), format_func=names.get, key=f"project_{key}",
        index=list(names).index(task["project_id"]) if task else 0)
    members = {m["id"]: m["full_name"] for m in project_members(project_id)}
    if not members:
        st.warning("This project has no active members. Add members first.")
        return
    options = list(members)
    current = options.index(task["assigned_to"]) if task and task["assigned_to"] in options else 0

    with st.form(f"task_{key}_{project_id}", clear_on_submit=False):
        title = st.text_input("Task title *", task["title"] if task else "")
        description = st.text_area("Description", (task["description"] or "") if task else "")
        assignee = st.selectbox("Assigned to", options, current, format_func=members.get)
        a, b = st.columns(2)
        priority = a.selectbox("Priority", db.PRIORITIES,
                               db.PRIORITIES.index(task["priority"]) if task else 1)
        status = b.selectbox("Status", db.TASK_STATUSES,
                             db.TASK_STATUSES.index(task["status"]) if task else 0)
        c, d = st.columns(2)
        with c:
            start = ui.date_field("Start date",
                                  ui.to_date(task["start_date"]) if task else date.today())
        with d:
            due = ui.date_field("Due date", ui.to_date(task["due_date"]) if task else None)
        if not st.form_submit_button("Save task", type="primary"):
            return

    if not title.strip():
        st.error("Task title is required.")
    elif not due:
        st.error("Due date is required.")
    elif start and due < start:
        st.error("Due date cannot be before the start date.")
    else:
        values = (project_id, assignee, title.strip(), description.strip(), priority,
                  ui.iso(start), ui.iso(due), status, db.now())
        if task:
            db.execute("UPDATE tasks SET project_id=?, assigned_to=?, title=?, description=?, "
                       "priority=?, start_date=?, due_date=?, status=?, updated_at=? WHERE id=?",
                       values + (task["id"],))
        else:
            db.execute("INSERT INTO tasks (project_id, assigned_to, title, description, priority, "
                       "start_date, due_date, status, updated_at, created_at) "
                       "VALUES (?,?,?,?,?,?,?,?,?,?)", values + (db.now(),))
        ui.flash("Task saved.")


def _status_update(tasks, user):
    mine = tasks[tasks["assigned_to"] == user["member_id"]]
    if mine.empty:
        st.info("No tasks are assigned to you.")
        return
    labels = {r.id: f"{r.code} · {r.title}" for r in mine.itertuples()}
    task_id = st.selectbox("My task", list(labels), format_func=labels.get)
    row = mine[mine["id"] == task_id].iloc[0]
    status = st.selectbox("New status", db.TASK_STATUSES, db.TASK_STATUSES.index(row["status"]),
                          key=f"status_{task_id}")
    if st.button("Update status", type="primary"):
        db.execute("UPDATE tasks SET status=?, updated_at=? WHERE id=? AND assigned_to=?",
                   (status, db.now(), int(task_id), user["member_id"]))
        ui.flash("Status updated.")


def show():
    user = auth.current_user()
    st.title("Tasks")
    tasks = tasks_frame(user)
    overdue = int(tasks["overdue"].sum())
    if overdue:
        st.error(f"{overdue} overdue task(s).")

    if not auth.is_pi():
        view, update = st.tabs(["My tasks", "Update status"])
        with view:
            _table(_filters(tasks))
        with update:
            _status_update(tasks, user)
        return

    projects = visible_projects(user)
    view, add, edit, mine = st.tabs(["All tasks", "New task", "Edit / Delete", "Update my status"])
    with view:
        _table(_filters(tasks))
    with add:
        if projects:
            _form(projects)
        else:
            st.info("Create a project first.")
    with edit:
        if tasks.empty:
            st.info("No tasks yet.")
        else:
            records = {int(r["id"]): r for r in tasks.to_dict("records")}
            task_id = st.selectbox("Task", list(records),
                                   format_func=lambda i: f"{records[i]['code']} · {records[i]['title']}")
            task = {k: (None if pd.isna(v) else v) for k, v in records[task_id].items()}
            _form(projects, task)
            if st.checkbox("I want to delete this task", key=f"confirm_{task_id}"):
                if st.button("Delete task"):
                    db.execute("DELETE FROM tasks WHERE id=?", (task_id,))
                    ui.flash("Task deleted.")
    with mine:
        _status_update(tasks, user)
