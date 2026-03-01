from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi import Request


# Функция для создания подключения к базе данных
def get_db_session(username: str, password: str):
    DATABASE_URL = f"postgresql://{username}:{password}@localhost:4444/music_service"
    engine = create_engine(DATABASE_URL)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    return SessionLocal

# Зависимость для использования сессии доступа к БД
def get_db(request: Request):
    SessionLocal = get_db_session(
        request.session["username"], 
        request.session["password"]
    )
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

