"""Login, logout and role checks."""
import streamlit as st

import database as db


def current_user():
    """Reload the signed-in user on every run, so deactivation applies immediately."""
    user_id = st.session_state.get("user_id")
    if not user_id:
        return None
    rows = db.query(
        "SELECT u.id AS user_id, u.access, m.id AS member_id, m.full_name, m.can_add_notes "
        "FROM users u JOIN team_members m ON m.id = u.member_id "
        "WHERE u.id = ? AND m.active = 1", (user_id,))
    if not rows:
        st.session_state.clear()
        return None
    return rows[0]


def is_pi():
    return current_user()["access"] == "PI"


def login_page():
    _, middle, _ = st.columns([1, 1.4, 1])
    with middle:
        st.title("🧬 BioResearch Hub")
        st.caption("Research project management")
        with st.form("login"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Sign in", type="primary", width="stretch")
        if submitted:
            rows = db.query(
                "SELECT u.id, u.password_hash FROM users u JOIN team_members m ON m.id = u.member_id "
                "WHERE m.username = ? AND m.active = 1", (username.strip(),))
            if rows and db.verify_password(password, rows[0]["password_hash"]):
                st.session_state.clear()
                st.session_state.user_id = rows[0]["id"]
                st.rerun()
            st.error("Wrong username or password, or the account is inactive.")


def logout():
    st.session_state.clear()
    st.rerun()
