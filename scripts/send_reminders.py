"""Run daily (for example from Windows Task Scheduler)."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
from app import create_app
from services.notification_service import send_reminders
with create_app().app_context():
    print(f"{send_reminders()} reminders created.")
