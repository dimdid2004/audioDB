from fastapi import HTTPException, Request, Cookie
from datetime import datetime, timedelta
from jose import JWTError, jwt

# Конфигурация JWT
SECRET_KEY = "secret_key" 
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# Проверка, аутентифицирован ли пользователь
def is_authenticated(request: Request):
    if not request.session.get("authenticated"):
        return False
    return True

# Функция для создания токена
def create_access_token(data: dict, expires_delta: timedelta = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

# Функция для проверки токена
def verify_token(token: str, credentials_exception):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        return username
    except JWTError:
        raise credentials_exception
    

# Зависимость для проверки токена
def get_current_user(
    request: Request, 
    access_token: str = Cookie(None)
):
    # Проверка наличия токена
    if not access_token:
        request.session["authenticated"] = False
        raise HTTPException(
            status_code=401,
            detail="You must be logged in to access this page."
        )
    
    # Валидация токена
    try:
        username = verify_token(access_token, HTTPException(
            status_code=401,
            detail="Invalid token."
        ))
    except JWTError:
        request.session["authenticated"] = False
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token."
        )
    request.session["authenticated"] = True
    return username