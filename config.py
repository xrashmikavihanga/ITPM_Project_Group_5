import os
from dotenv import load_dotenv
load_dotenv()
from sqlalchemy.engine import URL

def database_url():
    if os.getenv("DATABASE_URL"):
        return os.getenv("DATABASE_URL")
    if not os.getenv("DB_USER") or not os.getenv("DB_NAME"):
        return None
    return URL.create("mysql+pymysql", username=os.getenv("DB_USER"), password=os.getenv("DB_PASSWORD"),
                      host=os.getenv("DB_HOST", "127.0.0.1"), port=int(os.getenv("DB_PORT", "3306")),
                      database=os.getenv("DB_NAME"), query={"charset": "utf8mb4"})

class Config:
    SECRET_KEY = os.getenv("SECRET_KEY")
    SQLALCHEMY_DATABASE_URI = database_url()
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}
    PERMANENT_SESSION_LIFETIME = 3600
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.getenv("COOKIE_SECURE") == "1"
