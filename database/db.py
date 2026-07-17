# database/db.py
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from database.models import Base

# Путь к файлу базы данных. SQLite создаст файл price_oracle.db в папке data
DATABASE_URL = "sqlite:///./data/price_oracle.db"

# Создаем движок. check_same_thread=False нужен для SQLite
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})

# Создаем фабрику сессий
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def init_db():
    """Создает таблицы в базе данных, если их еще нет"""
    Base.metadata.create_all(bind=engine)
