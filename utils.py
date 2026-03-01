from fastapi import Request
from sqlalchemy.sql import text
from sqlalchemy.orm import Session
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import class_mapper
from fastapi import Request, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.exc import ProgrammingError

# Настройка для использования шаблонов Jinja2
templates = Jinja2Templates(directory="templates")

# Функция для расшифровки роли пользователя
def get_user_role(username: str, encryption_key: str, db: Session):
    query = text("""
        SELECT pgp_sym_decrypt (role::bytea, :key) AS decrypted_role
        FROM auth_information
        WHERE username = :username
    """)
    result = db.execute(query, {"username": username, "key": encryption_key}).fetchone()

    if not result:
        return None

    return result[0]

# Функция для рендеринга таблиц и инфо о пользователе
def render_tables(request: Request, tables, info, role):
    return templates.TemplateResponse("me.html", {
        "request": request,
        "tables": tables,
        "user_info": info,
        "role": role
    })

# Вспомогательная функция для выполнения запросов к базе данных с обработкой ошибок
def execute_query(query_func, detail: str, db: Session):
    try:
        result = query_func(db)
    except ProgrammingError:
        raise HTTPException(status_code=403, detail=f"Insufficient privileges to access {detail}")
    if not result:
        raise HTTPException(status_code=404, detail=f"No {detail} found")
    return result

#Еще несколько вспомогательных функций
def get_column_names(model):
    """
    Получить список имен столбцов из ORM-модели SQLAlchemy.
    """
    return [column.key for column in class_mapper(model).columns]

def generate_table_response_with_error_handling(request, model, db: Session, detail: str):
    instances = execute_query(lambda db: db.query(model).all(), detail, db)
    
    if not instances:
        raise HTTPException(
            status_code=403, detail=f"No {detail} data available or access forbidden."
        )
    
    headers = get_column_names(model)
    
    rows = [[getattr(instance, column) for column in headers] for instance in instances]
    
    return {
        "headers": headers,
        "rows": rows,
        "delete_endpoint": detail.lower() 
    }