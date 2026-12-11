# BioResearchHub 🧬

**Research Project Management System for Bioinformatics Teams**

BioResearchHub is a web-based application designed to help scientific research teams organize projects, manage team members, assign tasks, document meetings, and monitor research progress through a centralized workspace.

## ✨ Features

- **Dashboard:** Overview of projects, tasks, and progress.
- **Project Management:** Create and organize research projects.
- **Task Management:** Assign tasks and track completion.
- **Meeting Management:** Record meeting notes, decisions, and action items.
- **Team Management:** Manage team members and project access.
- **Reports:** Export research management data to Excel and CSV.
- **Settings:** Manage application settings and user passwords.

## 🖥️ Screenshots

Screenshots of the application will be added here.

<!--
![Dashboard](screenshots/dashboard.png)
![Projects](screenshots/projects.png)
![Tasks](screenshots/tasks.png)
![Meetings](screenshots/meetings.png)
![Team](screenshots/team.png)
![Reports](screenshots/reports.png)
![Settings](screenshots/settings.png)
-->

## 🛠️ Technology Stack

- Python
- Streamlit
- SQLite
- Pandas
- Git & GitHub

## 🚀 Installation

### Requirements

- Python 3.11 or newer.

### Run on Windows

1. Clone or download the repository.
2. Run `run.bat`.
3. Wait for dependencies to install.
4. Open `http://localhost:8501` in your browser.

### Manual Installation

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

## 🔐 First Sign-in

| Role                   | Username | Password   |
| ---------------------- | -------- | ---------- |
| Principal Investigator | heba     | heba123    |
| Research Assistant     | mohamed  | mohamed123 |

**Important:** Change the default passwords immediately after the first sign-in. Do not use these demo credentials in a publicly deployed instance.

## 📁 Project Structure

```text
BioResearchHub/
├── .streamlit/
├── data/
├── utils/
├── views/
├── app.py
├── auth.py
├── database.py
├── ui.py
├── requirements.txt
├── run.bat
└── README.md
```



## Screenshots

### Login Page

![BioResearchHub Login](screenshots/login.jpeg)

### Dashboard

![Dashboard](screenshots/dashboard.jpeg)

### Projects

![Projects](screenshots/projects.jpeg)

### Tasks

![Tasks](screenshots/tasks.jpeg)

### Meetings

![Meetings](screenshots/meetings.jpeg)

### Team

![Team](screenshots/team.jpeg)

### Reports

![Reports](screenshots/reports.jpeg)

### Settings

![Settings](screenshots/settings.jpeg)

## 💾 Data Storage

- Data is stored locally in `data/biohub.db`.
- The database is created automatically on first run.
- Back up the database regularly.
- Each computer running the application maintains its own database.

## 🎯 Project Goal

To provide a practical and centralized environment for coordinating scientific research activities, improving team collaboration, and tracking project progress.

## 📌 Project Status

**Minimum Viable Product (MVP) – Under Development**

## 👨‍💻 Author

**Mohamed Ahmed Elzonkorany**

- GitHub: [Melz67](https://github.com/Melz67)
- LinkedIn: [Mohamed El-Zonkorany](https://www.linkedin.com/in/mohamed-elzonkorany-41440627a/)

---

*BioResearchHub – Organizing Research, Connecting Teams, Tracking Progress.*
