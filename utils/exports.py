"""Report tables and Excel / CSV conversion."""
import io

import pandas as pd
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Alignment, Font, PatternFill

import database as db
from utils.calculations import progress


def pretty_date(value):
    if pd.isna(value) or not value:
        return ""
    return pd.to_datetime(value).strftime("%d %b %Y")


def _frame(sql, params, columns, dates=()):
    frame = pd.DataFrame([list(r.values()) for r in db.query(sql, params)], columns=columns)
    for col in dates:
        frame[col] = frame[col].map(pretty_date)
    return frame


def _where(column, project_id):
    return (f" WHERE {column} = ?", (project_id,)) if project_id else ("", ())


def projects_table(project_id=None):
    where, params = _where("p.id", project_id)
    frame = _frame(
        "SELECT p.code, p.name, p.description, p.status, m.full_name, p.start_date, p.end_date, "
        "(SELECT group_concat(t.full_name, ', ') FROM project_members pm JOIN team_members t "
        " ON t.id = pm.member_id WHERE pm.project_id = p.id), "
        "(SELECT COUNT(*) FROM tasks WHERE project_id = p.id), "
        "(SELECT COUNT(*) FROM tasks WHERE project_id = p.id AND status = 'Completed'), "
        "CASE p.archived WHEN 1 THEN 'Yes' ELSE 'No' END "
        "FROM projects p LEFT JOIN team_members m ON m.id = p.pi_id" + where + " ORDER BY p.code",
        params,
        ["Code", "Project Name", "Description", "Status", "Project PI", "Start Date",
         "Expected End Date", "Team", "Total Tasks", "Completed Tasks", "Archived"],
        dates=["Start Date", "Expected End Date"])
    frame.insert(10, "Progress %", [progress(d, t) for d, t in
                                    zip(frame["Completed Tasks"], frame["Total Tasks"])])
    return frame


def tasks_table(project_id=None):
    where, params = _where("p.id", project_id)
    return _frame(
        "SELECT p.code, t.title, t.description, m.full_name, t.priority, t.status, t.start_date, "
        "t.due_date, t.created_at FROM tasks t JOIN projects p ON p.id = t.project_id "
        "LEFT JOIN team_members m ON m.id = t.assigned_to" + where + " ORDER BY p.code, t.due_date",
        params,
        ["Project Code", "Task", "Description", "Assigned To", "Priority", "Status", "Start Date",
         "Due Date", "Created"],
        dates=["Start Date", "Due Date", "Created"])


def team_table(project_id=None):
    where, params = _where("pm.project_id", project_id)
    return _frame(
        "SELECT m.full_name, m.username, m.email, m.role, m.department, "
        "group_concat(p.code, ', '), CASE m.active WHEN 1 THEN 'Active' ELSE 'Inactive' END "
        "FROM team_members m LEFT JOIN project_members pm ON pm.member_id = m.id "
        "LEFT JOIN projects p ON p.id = pm.project_id" + where +
        " GROUP BY m.id ORDER BY m.full_name",
        params,
        ["Full Name", "Username", "Email", "Role", "Department", "Projects", "Account Status"])


def meetings_table(project_id=None):
    where, params = _where("p.id", project_id)
    return _frame(
        "SELECT p.code, mt.title, mt.meeting_date, "
        "(SELECT group_concat(m.full_name, ', ') FROM meeting_attendees a JOIN team_members m "
        " ON m.id = a.member_id WHERE a.meeting_id = mt.id), mt.notes, mt.decisions, "
        "(SELECT group_concat(i.description || ' [' || COALESCE(m.full_name, 'Unassigned') || ']', '; ') "
        " FROM meeting_action_items i LEFT JOIN team_members m ON m.id = i.responsible_id "
        " WHERE i.meeting_id = mt.id), mt.next_date "
        "FROM meetings mt JOIN projects p ON p.id = mt.project_id" + where +
        " ORDER BY mt.meeting_date DESC",
        params,
        ["Project Code", "Meeting Title", "Meeting Date", "Attendees", "Notes", "Decisions",
         "Action Items [Responsible]", "Next Meeting"],
        dates=["Meeting Date", "Next Meeting"])


def _safe(value):
    """Stop user text from being run as a spreadsheet formula."""
    if isinstance(value, str):
        value = ILLEGAL_CHARACTERS_RE.sub("", value)
        if value.startswith(("=", "+", "-", "@")):
            value = "'" + value
    return value


def to_excel(sheets):
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        for name, frame in sheets.items():
            frame.map(_safe).to_excel(writer, sheet_name=name[:31], index=False)
            sheet = writer.sheets[name[:31]]
            sheet.freeze_panes = "A2"
            for column in sheet.columns:
                longest = max(len(str(c.value or "")) for c in column)
                sheet.column_dimensions[column[0].column_letter].width = min(max(longest + 2, 12), 50)
                for cell in column:
                    cell.alignment = Alignment(wrap_text=True, vertical="top")
                column[0].font = Font(bold=True, color="FFFFFF")
                column[0].fill = PatternFill("solid", fgColor="0F766E")
    return buffer.getvalue()


def to_csv(frame):
    # utf-8-sig lets Excel on Windows show Arabic text correctly
    return frame.map(_safe).to_csv(index=False).encode("utf-8-sig")
