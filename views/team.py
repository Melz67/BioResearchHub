import re

import streamlit as st

import auth
import database as db
import ui
from utils.calculations import visible_projects
from utils.exports import team_table

ROLES = ["Research Assistant", "Postdoctoral Researcher", "PhD Student", "MSc Student",
         "Lab Technician", "Co-Investigator", "Principal Investigator", "Other"]


def _form(member=None):
    key = member["id"] if member else "new"
    projects = {p["id"]: f"{p['code']} · {p['name']}"
                for p in visible_projects(auth.current_user(), include_archived=True)}
    account = db.query("SELECT * FROM users WHERE member_id = ?", (member["id"],)) if member else []
    assigned = [r["project_id"] for r in db.query(
        "SELECT project_id FROM project_members WHERE member_id = ?", (member["id"],))] if member else []
    is_pi_account = bool(account) and account[0]["access"] == "PI"

    with st.form(f"member_{key}", clear_on_submit=False):
        full_name = st.text_input("Full name *", member["full_name"] if member else "")
        username = st.text_input("Username *", member["username"] if member else "")
        email = st.text_input("Email (optional)", (member["email"] or "") if member else "")
        roles = ROLES if not member or member["role"] in ROLES else ROLES + [member["role"]]
        role = st.selectbox("Role", roles, roles.index(member["role"]) if member else 0)
        department = st.text_input("Department (optional)",
                                   (member["department"] or "") if member else "")
        chosen = st.multiselect("Projects", list(projects), assigned, format_func=projects.get)
        active = st.checkbox("Account active", bool(member["active"]) if member else True,
                             disabled=is_pi_account)
        notes = st.checkbox("Allowed to add meeting notes",
                            bool(member["can_add_notes"]) if member else False)
        password = st.text_input(
            "New password (leave empty to keep the current one)" if account
            else "Password (optional, needed only if this person will sign in)", type="password")
        if not st.form_submit_button("Save member", type="primary"):
            return

    full_name, username, email = full_name.strip(), username.strip(), email.strip()
    if not full_name or not username:
        st.error("Full name and username are required.")
    elif not re.fullmatch(r"[A-Za-z0-9_.]{3,30}", username):
        st.error("Username: 3-30 English letters, digits, dot or underscore.")
    elif email and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        st.error("The email address is not valid.")
    elif password and len(password) < 6:
        st.error("Password must be at least 6 characters.")
    elif db.query("SELECT 1 FROM team_members WHERE username = ? AND id != ?",
                  (username, member["id"] if member else 0)):
        st.error("This username is already used.")
    else:
        values = (full_name, username, email, role, department.strip(),
                  int(active or is_pi_account), int(notes))
        with db.connect() as con:
            if member:
                member_id = member["id"]
                con.execute("UPDATE team_members SET full_name=?, username=?, email=?, role=?, "
                            "department=?, active=?, can_add_notes=? WHERE id=?",
                            values + (member_id,))
            else:
                member_id = con.execute(
                    "INSERT INTO team_members (full_name, username, email, role, department, "
                    "active, can_add_notes) VALUES (?,?,?,?,?,?,?)", values).lastrowid
            con.execute("DELETE FROM project_members WHERE member_id=?", (member_id,))
            con.executemany("INSERT INTO project_members VALUES (?,?)",
                            [(p, member_id) for p in chosen])
            if password and account:
                con.execute("UPDATE users SET password_hash=? WHERE member_id=?",
                            (db.hash_password(password), member_id))
            elif password:
                con.execute("INSERT INTO users (member_id, password_hash, access) VALUES (?,?,'RA')",
                            (member_id, db.hash_password(password)))
        ui.flash("Member saved.")


def show():
    st.title("Team")
    if not auth.is_pi():
        st.caption("Members of your projects")
        for p in visible_projects(auth.current_user()):
            st.subheader(f"{p['code']} · {p['name']}")
            frame = team_table(p["id"])
            st.dataframe(frame[frame["Account Status"] == "Active"][["Full Name", "Role", "Email"]],
                         hide_index=True, width="stretch")
        return

    view, add, edit = st.tabs(["View", "Add member", "Edit / Deactivate"])
    with view:
        search = st.text_input("Search the team").strip().lower()
        frame = team_table()
        if search:
            frame = frame[frame.apply(
                lambda r: search in " ".join(map(str, r.values)).lower(), axis=1)]
        st.dataframe(frame, hide_index=True, width="stretch")
    with add:
        _form()
    with edit:
        members = {m["id"]: m for m in db.query("SELECT * FROM team_members ORDER BY full_name")}
        chosen = st.selectbox("Member", list(members),
                              format_func=lambda i: members[i]["full_name"])
        _form(members[chosen])
