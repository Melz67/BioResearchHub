"""SQLite access, schema and first-run sample data."""
import hashlib
import hmac
import os
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path

DB_PATH = Path(__file__).parent / "data" / "biohub.db"

PROJECT_STATUSES = ["Planning", "Active", "On Hold", "Completed"]
PRIORITIES = ["Low", "Medium", "High", "Urgent"]
TASK_STATUSES = ["To Do", "In Progress", "Under Review", "Completed"]

SCHEMA = """
CREATE TABLE IF NOT EXISTS team_members (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    username TEXT NOT NULL UNIQUE COLLATE NOCASE,
    email TEXT,
    role TEXT NOT NULL,
    department TEXT,
    active INTEGER NOT NULL DEFAULT 1,
    can_add_notes INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    member_id INTEGER NOT NULL UNIQUE REFERENCES team_members(id) ON DELETE CASCADE,
    password_hash TEXT NOT NULL,
    access TEXT NOT NULL CHECK (access IN ('PI', 'RA'))
);
CREATE TABLE IF NOT EXISTS projects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    code TEXT NOT NULL UNIQUE COLLATE NOCASE,
    description TEXT,
    start_date TEXT,
    end_date TEXT,
    status TEXT NOT NULL DEFAULT 'Planning',
    pi_id INTEGER REFERENCES team_members(id),
    archived INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS project_members (
    project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    member_id INTEGER NOT NULL REFERENCES team_members(id) ON DELETE CASCADE,
    PRIMARY KEY (project_id, member_id)
);
CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    assigned_to INTEGER REFERENCES team_members(id),
    title TEXT NOT NULL,
    description TEXT,
    priority TEXT NOT NULL,
    start_date TEXT,
    due_date TEXT,
    status TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS meetings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    title TEXT NOT NULL,
    meeting_date TEXT NOT NULL,
    notes TEXT,
    decisions TEXT,
    next_date TEXT,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS meeting_attendees (
    meeting_id INTEGER NOT NULL REFERENCES meetings(id) ON DELETE CASCADE,
    member_id INTEGER NOT NULL REFERENCES team_members(id) ON DELETE CASCADE,
    PRIMARY KEY (meeting_id, member_id)
);
CREATE TABLE IF NOT EXISTS meeting_action_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    meeting_id INTEGER NOT NULL REFERENCES meetings(id) ON DELETE CASCADE,
    description TEXT NOT NULL,
    responsible_id INTEGER REFERENCES team_members(id)
);
"""


@contextmanager
def connect():
    """One transaction: commit on success, roll back on any error."""
    con = sqlite3.connect(DB_PATH, timeout=10)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    try:
        with con:
            yield con
    finally:
        con.close()


def query(sql, params=()):
    with connect() as con:
        return [dict(r) for r in con.execute(sql, params).fetchall()]


def execute(sql, params=()):
    with connect() as con:
        return con.execute(sql, params).lastrowid


def now():
    return datetime.now().isoformat(sep=" ", timespec="seconds")


def hash_password(password, salt=None):
    salt = salt or os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 200_000)
    return f"{salt.hex()}${digest.hex()}"


def verify_password(password, stored):
    salt = bytes.fromhex(stored.split("$")[0])
    return hmac.compare_digest(hash_password(password, salt), stored)


def init_db():
    """Create tables, and insert sample records only when the database is empty."""
    DB_PATH.parent.mkdir(exist_ok=True)
    with connect() as con:
        con.executescript(SCHEMA)
        con.execute("BEGIN IMMEDIATE")
        if con.execute("SELECT COUNT(*) FROM team_members").fetchone()[0]:
            return
        ids = []
        for name, username, role, password, access in [
            ("Dr. Heba", "heba", "Principal Investigator", "heba123", "PI"),
            ("Mohamed", "mohamed", "Research Assistant", "mohamed123", "RA"),
        ]:
            member_id = con.execute(
                "INSERT INTO team_members (full_name, username, role, can_add_notes) VALUES (?,?,?,1)",
                (name, username, role)).lastrowid
            con.execute("INSERT INTO users (member_id, password_hash, access) VALUES (?,?,?)",
                        (member_id, hash_password(password), access))
            ids.append(member_id)
        names = [
            "Rice Soil Metagenomics & Synthetic Microbial Community (SynCom)",
            "ASRT Molecular Biology & Genetic Engineering Research Project",
            "Metagenomic-Guided Microbial Biofertilizer for Rice-Straw-Amended Soils",
        ]
        for number, name in enumerate(names, 1):
            project_id = con.execute(
                "INSERT INTO projects (name, code, description, start_date, status, pi_id) "
                "VALUES (?,?,?,?,?,?)",
                (name, f"PRJ-{number:03d}", "Add the project description here.",
                 date.today().isoformat(), "Active", ids[0])).lastrowid
            con.executemany("INSERT INTO project_members VALUES (?,?)",
                            [(project_id, m) for m in ids])
