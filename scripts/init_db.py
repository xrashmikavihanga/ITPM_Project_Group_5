import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
from app import create_app
from extensions import db
with create_app().app_context():
    db.create_all()
    print("Tables created.")
