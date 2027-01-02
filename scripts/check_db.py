import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
from sqlalchemy import inspect, text
from app import create_app
from extensions import db
try:
    with create_app().app_context():
        version = db.session.execute(text("SELECT VERSION()")).scalar()
        tables = inspect(db.engine).get_table_names()
    print(f"Connected. Server {version}. {len(tables)} tables: {', '.join(tables)}")
except Exception as error:
    sys.exit(f"Connection failed: {error}")
