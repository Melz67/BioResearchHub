# BioResearch Hub (MVP)

Local research project management: projects, team, tasks, meetings, dashboard, Excel/CSV export.

## Run on Windows

1. Install Python 3.11 or newer from https://www.python.org/downloads/ and tick **Add python.exe to PATH**.
2. Extract the zip, for example to `E:\BioResearchHub`.
3. Double-click **run.bat**. The first run needs internet and takes a few minutes.
4. The browser opens at http://localhost:8501. Keep the black window open while you work. Close it to stop.

Manual alternative (PowerShell, inside the project folder):

```powershell
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m streamlit run app.py
```

## First sign-in

| Role | Username | Password |
|---|---|---|
| PI | heba | heba123 |
| Research Assistant | mohamed | mohamed123 |

Change both passwords in **Settings**.

## How to

| Task | Where |
|---|---|
| Add a project | Projects → Add project |
| Add a user | Team → Add member (set a password so they can sign in) |
| Give a member access to a project | Team → Edit → Projects |
| Allow someone to add meeting notes | Team → Edit → Allowed to add meeting notes |
| Assign a task | Tasks → New task |
| Record a meeting | Meetings → New meeting |
| Export | Reports |

## Notes

- Data is stored in `data/biohub.db`, created automatically with the three sample projects on first run.
  Copy this file to back up. Delete it to start again (all data is lost).
- Progress = completed tasks / total tasks. It cannot be edited by hand.
- Archived projects are hidden from the dashboard and task lists, but stay in exports.
- The app is reachable only from this computer. Each computer running it has its own separate database.

## Files

| Path | Purpose |
|---|---|
| app.py | Entry point and navigation |
| database.py | Tables, sample data, password hashing |
| auth.py | Login and roles |
| ui.py | Shared interface helpers |
| views/ | One file per screen (named `views` so Streamlit does not auto-list them) |
| utils/ | Calculations and exports |

## Database relationships

- team_members 1-1 users (login account)
- projects many-many team_members through project_members
- projects 1-many tasks, projects 1-many meetings
- meetings many-many team_members through meeting_attendees
- meetings 1-many meeting_action_items
