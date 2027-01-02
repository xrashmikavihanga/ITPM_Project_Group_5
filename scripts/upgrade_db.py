"""Adds the new notification columns to an existing database without deleting data."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
from sqlalchemy import inspect, text
from app import create_app
from extensions import db
with create_app().app_context():
    db.create_all()
    have = {c["name"] for c in inspect(db.engine).get_columns("notifications")}
    changes = {"appointment_id": ["ADD COLUMN appointment_id INTEGER NULL",
                   "ADD FOREIGN KEY (appointment_id) REFERENCES appointments(id) ON DELETE RESTRICT"],
               "vehicle_id": ["ADD COLUMN vehicle_id INTEGER NULL",
                   "ADD FOREIGN KEY (vehicle_id) REFERENCES vehicles(id) ON DELETE RESTRICT"],
               "event_key": ["ADD COLUMN event_key VARCHAR(120) NULL", "ADD UNIQUE (event_key)"]}
    with db.engine.begin() as connection:
        for column, statements in changes.items():
            if column not in have:
                connection.execute(text("ALTER TABLE notifications " + ", ".join(statements)))
    print("Database is up to date.")
