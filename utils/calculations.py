"""Shared data queries. Progress is always computed from tasks, never stored."""
from datetime import date

import pandas as pd

import database as db


def progress(completed, total):
    return round(completed / total * 100) if total else 0


def visible_projects(user, include_archived=False):
    """PI sees every project; others see only the projects they belong to."""
    sql = (
        "SELECT p.*, m.full_name AS pi_name, "
        "(SELECT COUNT(*) FROM tasks t WHERE t.project_id = p.id) AS total_tasks, "
        "(SELECT COUNT(*) FROM tasks t WHERE t.project_id = p.id AND t.status = 'Completed') AS done_tasks "
        "FROM projects p LEFT JOIN team_members m ON m.id = p.pi_id WHERE 1=1")
    params = []
    if not include_archived:
        sql += " AND p.archived = 0"
    if user["access"] != "PI":
        sql += " AND p.id IN (SELECT project_id FROM project_members WHERE member_id = ?)"
        params.append(user["member_id"])
    rows = db.query(sql + " ORDER BY p.code", params)
    for r in rows:
        r["progress"] = progress(r["done_tasks"], r["total_tasks"])
    return rows


def tasks_frame(user):
    """Tasks of non-archived projects. Non-PI users get only their own tasks."""
    sql = (
        "SELECT t.*, p.name AS project, p.code, m.full_name AS assignee FROM tasks t "
        "JOIN projects p ON p.id = t.project_id LEFT JOIN team_members m ON m.id = t.assigned_to "
        "WHERE p.archived = 0")
    params = []
    if user["access"] != "PI":
        sql += (" AND t.assigned_to = ? AND t.project_id IN "
                "(SELECT project_id FROM project_members WHERE member_id = ?)")
        params = [user["member_id"]] * 2
    columns = ["id", "project_id", "assigned_to", "title", "description", "priority", "start_date",
               "due_date", "status", "created_at", "updated_at", "project", "code", "assignee"]
    frame = pd.DataFrame(db.query(sql + " ORDER BY t.due_date, t.id", params), columns=columns)
    frame["assignee"] = frame["assignee"].fillna("Unassigned")
    frame["overdue"] = (frame["status"] != "Completed") & (
        frame["due_date"].fillna("9999-12-31").astype(str) < date.today().isoformat())
    return frame


def project_members(project_id, active_only=True):
    sql = ("SELECT m.* FROM team_members m JOIN project_members pm ON pm.member_id = m.id "
           "WHERE pm.project_id = ?")
    if active_only:
        sql += " AND m.active = 1"
    return db.query(sql + " ORDER BY m.full_name", (project_id,))


def upcoming_meetings(project_ids):
    """Future meeting dates, plus 'next meeting' dates that are still ahead."""
    if not project_ids:
        return []
    marks = ",".join("?" * len(project_ids))
    rows = db.query(
        f"SELECT m.title, m.meeting_date, m.next_date, m.project_id, p.code FROM meetings m "
        f"JOIN projects p ON p.id = m.project_id WHERE m.project_id IN ({marks})", project_ids)
    today = date.today().isoformat()
    found = {}
    for r in rows:
        if r["meeting_date"] >= today:
            found[(r["project_id"], r["meeting_date"])] = (r["code"], r["title"])
        if r["next_date"] and r["next_date"] >= today:
            found.setdefault((r["project_id"], r["next_date"]),
                             (r["code"], f"Follow-up: {r['title']}"))
    return sorted(({"Date": k[1], "Project": v[0], "Meeting": v[1]} for k, v in found.items()),
                  key=lambda x: x["Date"])
