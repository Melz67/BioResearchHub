from datetime import date

import pandas as pd
import streamlit as st

import auth
import database as db
import ui
from utils.calculations import project_members, visible_projects
from utils.exports import meetings_table, pretty_date, to_csv, to_excel


def _items(meeting_id):
    return db.query(
        "SELECT i.description, m.full_name FROM meeting_action_items i LEFT JOIN team_members m "
        "ON m.id = i.responsible_id WHERE i.meeting_id = ? ORDER BY i.id", (meeting_id,))


def _form(project_id, meeting=None):
    key = f"{project_id}_{meeting['id'] if meeting else 'new'}"
    attended, saved = [], []
    if meeting:
        attended = [r["member_id"] for r in db.query(
            "SELECT member_id FROM meeting_attendees WHERE meeting_id=?", (meeting["id"],))]
        saved = db.query("SELECT description, responsible_id FROM meeting_action_items "
                         "WHERE meeting_id=? ORDER BY id", (meeting["id"],))
    # active project members, plus anyone already recorded on this meeting
    people = {m["id"]: m["full_name"] for m in project_members(project_id)}
    old = set(attended) | {i["responsible_id"] for i in saved if i["responsible_id"]}
    for row in db.query("SELECT id, full_name FROM team_members"):
        if row["id"] in old:
            people.setdefault(row["id"], row["full_name"])
    # a new form gets a fresh key after saving, so it comes back empty
    version = st.session_state.get("meeting_version", 0)
    with st.form(f"meeting_{key}_{version}"):
        title = st.text_input("Meeting title *", meeting["title"] if meeting else "")
        when = ui.date_field("Meeting date",
                             ui.to_date(meeting["meeting_date"]) if meeting else date.today())
        attendees = st.multiselect("Attendees", list(people), attended, format_func=people.get)
        notes = st.text_area("Meeting notes", (meeting["notes"] or "") if meeting else "")
        decisions = st.text_area("Decisions", (meeting["decisions"] or "") if meeting else "")
        st.write("Action items (leave unused rows empty)")
        rows = []
        for n in range(len(saved) + 5):
            item = saved[n] if n < len(saved) else {"description": "", "responsible_id": None}
            left, right = st.columns([3, 1])
            text = left.text_input(f"Action item {n + 1}", item["description"],
                                   key=f"item_{key}_{version}_{n}")
            person = right.selectbox(
                "Responsible", list(people), format_func=people.get, placeholder="Choose",
                index=list(people).index(item["responsible_id"])
                if item["responsible_id"] in people else None,
                key=f"person_{key}_{version}_{n}")
            rows.append((text.strip(), person))
        next_date = ui.date_field("Next meeting date (optional)",
                                  ui.to_date(meeting["next_date"]) if meeting else None)
        if not st.form_submit_button("Save meeting", type="primary"):
            return

    items = [(text, person) for text, person in rows if text or person]
    if any(not text or not person for text, person in items):
        st.error("Every action item needs both a description and a responsible person.")
        return
    if not title.strip() or not when:
        st.error("Meeting title and date are required.")
        return
    if next_date and next_date <= when:
        st.error("The next meeting date must be after the meeting date.")
        return

    values = (project_id, title.strip(), ui.iso(when), notes.strip(), decisions.strip(),
              ui.iso(next_date), db.now())
    with db.connect() as con:
        if meeting:
            meeting_id = meeting["id"]
            con.execute("UPDATE meetings SET project_id=?, title=?, meeting_date=?, notes=?, "
                        "decisions=?, next_date=?, updated_at=? WHERE id=?", values + (meeting_id,))
            con.execute("DELETE FROM meeting_attendees WHERE meeting_id=?", (meeting_id,))
            con.execute("DELETE FROM meeting_action_items WHERE meeting_id=?", (meeting_id,))
        else:
            meeting_id = con.execute(
                "INSERT INTO meetings (project_id, title, meeting_date, notes, decisions, "
                "next_date, updated_at) VALUES (?,?,?,?,?,?,?)", values).lastrowid
        con.executemany("INSERT INTO meeting_attendees VALUES (?,?)",
                        [(meeting_id, m) for m in attendees])
        con.executemany("INSERT INTO meeting_action_items (meeting_id, description, responsible_id) "
                        "VALUES (?,?,?)", [(meeting_id, t, p) for t, p in items])
    st.session_state.meeting_version = version + 1
    ui.flash("Meeting saved.")


def _history(meetings, user):
    if not meetings:
        st.info("No meetings recorded yet.")
    for m in meetings:
        with st.expander(f"{pretty_date(m['meeting_date'])} · {m['title']}"):
            names = [r["full_name"] for r in db.query(
                "SELECT t.full_name FROM meeting_attendees a JOIN team_members t "
                "ON t.id = a.member_id WHERE a.meeting_id=?", (m["id"],))]
            st.markdown("**Attendees**")
            st.text(", ".join(names) or "-")
            st.markdown("**Notes**")
            st.text(m["notes"] or "-")
            st.markdown("**Decisions**")
            st.text(m["decisions"] or "-")
            st.markdown("**Action items**")
            st.text("\n".join(f"• {i['description']} ({i['full_name'] or 'Unassigned'})"
                              for i in _items(m["id"])) or "-")
            if m["next_date"]:
                st.caption(f"Next meeting: {pretty_date(m['next_date'])}")
            if user["access"] != "PI" and user["can_add_notes"]:
                with st.form(f"note_{m['id']}", clear_on_submit=True):
                    note = st.text_area("Add a note")
                    if st.form_submit_button("Add note") and note.strip():
                        signed = f"[{user['full_name']}, {date.today():%d %b %Y}] {note.strip()}"
                        db.execute(
                            "UPDATE meetings SET notes = CASE WHEN COALESCE(notes,'')='' THEN ? "
                            "ELSE notes || char(10) || ? END, updated_at=? WHERE id=?",
                            (signed, signed, db.now(), m["id"]))
                        ui.flash("Note added.")


def show():
    user = auth.current_user()
    st.title("Meetings")
    projects = {p["id"]: f"{p['code']} · {p['name']}" for p in visible_projects(user)}
    if not projects:
        st.info("No projects available.")
        return
    project_id = st.selectbox("Project", list(projects), format_func=projects.get)
    meetings = db.query("SELECT * FROM meetings WHERE project_id=? ORDER BY meeting_date DESC, id DESC",
                        (project_id,))
    if not auth.is_pi():
        _history(meetings, user)
        return

    view, add, edit = st.tabs(["History", "New meeting", "Edit meeting"])
    with view:
        _history(meetings, user)
        if meetings:
            frame = meetings_table(project_id)
            a, b = st.columns(2)
            a.download_button("Export history (Excel)", to_excel({"Meetings": frame}),
                              "meeting_history.xlsx")
            b.download_button("Export history (CSV)", to_csv(frame), "meeting_history.csv", "text/csv")
    with add:
        _form(project_id)
    with edit:
        if not meetings:
            st.info("No meetings to edit.")
            return
        records = {m["id"]: m for m in meetings}
        chosen = st.selectbox(
            "Meeting", list(records),
            format_func=lambda i: f"{pretty_date(records[i]['meeting_date'])} · {records[i]['title']}")
        _form(project_id, records[chosen])
