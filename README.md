# AutoCare AI
## Setup (Windows PowerShell)
Needs Python 3 and a running MySQL 8 server. In MySQL Workbench (as root), with your own password:

    CREATE DATABASE autocare_ai CHARACTER SET utf8mb4;
    CREATE USER 'autocare'@'localhost' IDENTIFIED BY 'your-password';
    GRANT ALL PRIVILEGES ON autocare_ai.* TO 'autocare'@'localhost';

Then, in the project folder:

    py -m venv venv
    .\venv\Scripts\Activate.ps1
    python -m pip install -r requirements.txt
    Copy-Item .env.example .env
    python -c "import secrets; print(secrets.token_hex(32))"
    notepad .env                     # paste that key and set DB_PASSWORD
    python scripts\init_db.py
    python scripts\seed_data.py
    python scripts\check_db.py
    python app.py                    # http://127.0.0.1:5000

If activation is blocked: `Set-ExecutionPolicy -Scope Process RemoteSigned`. Tests: `python -m pytest`.

## Phases
1. Done: app factory, 10 database models, registration, login, logout, dashboard counts.
2. Vehicles, service history, profile, forgot password, sidebar.
3. Packages, slots, transactional booking, tracking, notifications.
4. Admin interface and Plotly charts.
5. AI engine (rules plus decision tree, synthetic data).
6. Scrum documents and viva outline.

## Upgrading and reminders
    python -m pip install -r requirements.txt
    python scripts\upgrade_db.py       # adds notification columns, keeps data
    python scripts\send_reminders.py   # run daily, or use the button under AI management

"Vehicle ready" is sent by an admin with the button on a completed appointment.
admin@example.com
Demo@12345

