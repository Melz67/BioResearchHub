"""Small helpers shared by the pages."""
from datetime import date

import streamlit as st

MIN_DATE, MAX_DATE = date(2000, 1, 1), date(2100, 12, 31)


def flash(message):
    """Show a success message after the page reloads."""
    st.session_state.flash = message
    st.rerun()


def show_flash():
    if "flash" in st.session_state:
        st.success(st.session_state.pop("flash"))


def to_date(value):
    return date.fromisoformat(value) if value else None


def iso(value):
    return value.isoformat() if value else None


def date_field(label, value=None, key=None):
    return st.date_input(label, value=value, min_value=MIN_DATE, max_value=MAX_DATE, key=key)
