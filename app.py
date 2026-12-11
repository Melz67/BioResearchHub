"""BioResearch Hub. Run with:  streamlit run app.py"""
import sqlite3

import streamlit as st

import auth
import database as db
import ui
from views import dashboard, meetings, projects, reports, settings, tasks, team

st.set_page_config(page_title="BioResearch Hub", page_icon="🧬", layout="wide")

try:
    db.init_db()
    user = auth.current_user()
    if not user:
        st.navigation([st.Page(auth.login_page, title="Sign in")], position="hidden").run()
        st.stop()

    pages = [
        st.Page(dashboard.show, title="Dashboard", icon="📊", url_path="dashboard", default=True),
        st.Page(projects.show, title="Projects", icon="📁", url_path="projects"),
        st.Page(team.show, title="Team", icon="👥", url_path="team"),
        st.Page(tasks.show, title="Tasks", icon="✅", url_path="tasks"),
        st.Page(meetings.show, title="Meetings", icon="📅", url_path="meetings"),
    ]
    if user["access"] == "PI":
        pages.append(st.Page(reports.show, title="Reports", icon="📤", url_path="reports"))
    pages.append(st.Page(settings.show, title="Settings", icon="⚙️", url_path="settings"))
    page = st.navigation(pages)

    with st.sidebar:
        st.markdown(f"**{user['full_name']}**")
        st.caption("Principal Investigator" if user["access"] == "PI" else "Team member")
        if st.button("Sign out"):
            auth.logout()

    ui.show_flash()
    page.run()
except sqlite3.Error as error:
    st.error(f"Database error: {error}. Nothing from this action was saved.")
