import streamlit as st

import auth
import database as db
import ui


def show():
    user = auth.current_user()
    st.title("Settings")
    st.subheader("Change password")
    with st.form("password", clear_on_submit=True):
        old = st.text_input("Current password", type="password")
        new = st.text_input("New password", type="password")
        again = st.text_input("Repeat new password", type="password")
        submitted = st.form_submit_button("Change password", type="primary")
    if submitted:
        stored = db.query("SELECT password_hash FROM users WHERE id=?", (user["user_id"],))[0]
        if not db.verify_password(old, stored["password_hash"]):
            st.error("Current password is wrong.")
        elif len(new) < 6:
            st.error("New password must be at least 6 characters.")
        elif new != again:
            st.error("The two new passwords do not match.")
        else:
            db.execute("UPDATE users SET password_hash=? WHERE id=?",
                       (db.hash_password(new), user["user_id"]))
            ui.flash("Password changed.")
    if auth.is_pi():
        st.subheader("Backup")
        st.caption("The database is one local file. Download a copy regularly.")
        st.download_button("Download database backup", db.DB_PATH.read_bytes(), "biohub_backup.db")
