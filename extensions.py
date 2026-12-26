from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_wtf import CSRFProtect
db, login_manager, csrf = SQLAlchemy(), LoginManager(), CSRFProtect()
