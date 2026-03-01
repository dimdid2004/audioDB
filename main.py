from fastapi import FastAPI, Depends, HTTPException, status, Request, Form,  Cookie
from fastapi.responses import RedirectResponse, HTMLResponse
from sqlalchemy.orm import Session
from sqlalchemy.exc import ProgrammingError
from starlette.middleware.sessions import SessionMiddleware
from orm_models import User, Album, Song, Review, Playlist, Performer,BelongsToAlbum, BelongsToPlaylist, Listening, Producer
from orm_models import PerformerReviewsOverview, PerformerSongStats, UserListeningHistory, UserReviewsOverview
from sqlalchemy import create_engine

from database import get_db
from auth import get_current_user, is_authenticated, create_access_token
from utils import templates, get_user_role, render_tables, execute_query, generate_table_response_with_error_handling

from datetime import datetime

app = FastAPI()

# middleware для работы с сессиями
app.add_middleware(SessionMiddleware, secret_key="secret_key")

@app.get("/")
def index(request: Request):
    if not is_authenticated(request):
        return RedirectResponse(url="/login/")
    return RedirectResponse(url="/me")

#Глобальный обработчик ошибок аутентификации
@app.exception_handler(HTTPException)
def custom_http_exception_handler(request: Request, exc: HTTPException):
    if exc.status_code in [401, 403]:
        error_message = (
            "You are not authorized to access this page."
            if exc.status_code == 401
            else "Access is forbidden for the current user."
        )
        return templates.TemplateResponse(
            "error.html",
            {"request": request, "error": error_message, "status_code": exc.status_code},
            status_code=exc.status_code,
        )
    return HTMLResponse(content=str(exc.detail), status_code=exc.status_code)

# Маршрут для "логина"
@app.get("/login/", response_class=HTMLResponse)
def login_form(request: Request, error: bool = False):
    return templates.TemplateResponse("connect.html", {"request": request, "error": error})

# Маршрут для "разлогина"
@app.get("/logout/")
def logout(request: Request):
    request.session.clear()
    response = RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)
    response.delete_cookie(key="access_token")  
    return response

# Маршрут для подключения к базе данных
@app.post("/connect/")
def connect_to_db(request: Request, username: str = Form(...), password: str = Form(...)):
    try:
        engine = create_engine(f"postgresql://{username}:{password}@localhost:4444/music_service")
        connection = engine.connect()
        connection.close()
    except Exception:
        return RedirectResponse(url="/login?error=true", status_code=status.HTTP_302_FOUND)
    
    # Создание пользовательской сессии
    request.session["username"] = username
    request.session["password"] = password

     # Генерация JWT-токена
    access_token = create_access_token(data={"sub": username})
    
    # Создание ответа с установкой cookie
    response = RedirectResponse(url="/me", status_code=status.HTTP_302_FOUND)
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,  # Доступен только на сервере
        secure=False,   # Установите True для HTTPS
        samesite="Lax"  # Защита от CSRF
    )
    return response


# личный кабинет пользователя
@app.get("/me")
def get_user_info(request: Request, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    username = request.session["username"]
    role = get_user_role(request.session["username"], "secret_encryption_key", db)
    
    tables = []
    user_info = {}
    # Получение данных для пользователя (история прослушиваний и рецензии)
    if role == "user_role":
        user = db.query(User).filter_by(nickname=username).first()
        user_info = {
            "nickname": user.nickname,
            "email": user.email,
            "about": user.about
        }

         # История прослушиваний для пользователя
        listening_history = db.query(UserListeningHistory).filter_by(user_nickname=username).all()
        # Обзор рецензий для пользователя
        user_reviews = db.query(UserReviewsOverview).filter_by(user_nickname=username).all()

        tables.append({
            "title": "User Listening History",
            "headers": ["Song Title", "Performer", "Album", "Release Date", "Genre", "Times Listened"],
            "rows": [(lh.song_title, lh.performer_nickname, lh.album_title, lh.release_date, lh.genre, lh.times_listened) for lh in listening_history]
        })

        tables.append({
            "title": "User Reviews Overview",
            "headers": ["Song Title", "Performer", "Review Date", "Rating", "Review Text"],
            "rows": [(ur.song_title, ur.performer_nickname, ur.review_date, ur.rating, ur.review_text) for ur in user_reviews]
        })
    elif role == "performer_role":
        performer = db.query(Performer).filter_by(nickname=username).first()
        user_info = {
            "nickname": performer.nickname,
            "registration_date": performer.registration_date,
            "about": performer.about
        }

        # Статистика песен для исполнителя
        performer_song_stats = db.query(PerformerSongStats).filter(
            PerformerSongStats.performer_nickname == username
        ).all()

        # Обзор рецензий для исполнителя
        performer_reviews = db.query(PerformerReviewsOverview).filter(
            PerformerReviewsOverview.performer_nickname == username
        ).all()

        tables.append({
            "title": "Performer Song Stats",
            "headers": ["Song Title", "Album", "Release Date", "Genre", "Total Listenings"],
            "rows": [(pss.song_title, pss.album_title, pss.release_date, pss.genre, pss.total_listenings) for pss in performer_song_stats]
        })

        tables.append({
            "title": "Performer Reviews Overview",
            "headers": ["Song Title", "Total Reviews", "Average Rating", "All Reviews"],
            "rows": [(pr.song_title, pr.total_reviews, pr.average_rating, pr.all_reviews) for pr in performer_reviews]
        })
    # Получение данных для админа (по 5 записей из каждой таблицы)
    elif role == "admin_role":
        users = db.query(User).limit(5).all()
        performers = db.query(Performer).limit(5).all()
        albums = db.query(Album).limit(5).all()
        songs = db.query(Song).limit(5).all()
        reviews = db.query(Review).limit(5).all()
        playlists = db.query(Playlist).limit(5).all()
        producers = db.query(Producer).limit(5).all()

        tables.append({
            "title": "Users",
            "headers": ["Nickname", "Email", "About"],
            "rows": [(user.nickname, user.email, user.about) for user in users]
        })

        tables.append({
            "title": "Performers",
            "headers": ["Nickname", "Registration Date", "About", "Contact Info"],
            "rows": [(performer.nickname, performer.registration_date, performer.about, performer.contact_info) for performer in performers]
        })

        tables.append({
            "title": "Albums",
            "headers": ["Title", "Release Date", "Performer"],
            "rows": [(album.title, album.release_date, album.performer_nickname) for album in albums]
        })

        tables.append({
            "title": "Songs",
            "headers": ["Title", "Release Date", "Genre", "Producer"],
            "rows": [(song.title, song.release_date, song.genre, song.producer_nickname) for song in songs]
        })

        tables.append({
            "title": "Reviews",
            "headers": ["Song ID", "User Nickname", "Rating", "Review Text", "Review Date"],
            "rows": [(review.song_id, review.user_nickname, review.rating, review.review_text, review.review_date)
                    for review in reviews]
        })

        tables.append({
            "title": "Playlists",
            "headers": ["Title", "Creation Date", "User Nickname"],
            "rows": [(playlist.title, playlist.creation_date, playlist.user_nickname) for playlist in playlists]
        })

        tables.append({
            "title": "Producers",
            "headers": ["Nickname", "Registration Date", "About", "Contact Info"],
            "rows": [(producer.nickname, producer.registration_date, producer.about, producer.contact_info) for producer in producers]
        })
    else:
        return {"message": "Unknown role"}

    return render_tables(request, tables, user_info, role)

@app.post("/user/about/update")
def update_about_user(
    about: str = Form(...),
    current_user: str = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter_by(nickname=current_user).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    user.about = about
    db.commit()
    return RedirectResponse(url="/me", status_code=303)

@app.post("/performer/about/update")
def update_about_performer(
    about: str = Form(...),
    current_user: str = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    performer = db.query(Performer).filter_by(nickname=current_user).first()
    if not performer:
        raise HTTPException(status_code=404, detail="User not found")
    
    performer.about = about
    db.commit()
    return RedirectResponse(url="/me", status_code=303)

@app.get("/reviews/new")
def new_review_form(request: Request, db: Session = Depends(get_db)):
    songs = db.query(Song).all()
    return templates.TemplateResponse("new_review.html", {"request": request, "songs": songs})

@app.post("/reviews/new")
def create_review(
    request: Request,
    current_user: str = Depends(get_current_user),
    db: Session = Depends(get_db),
    song_id: int = Form(...),
    rating: int = Form(...),
    review_text: str = Form(...),
):
    new_review = Review(
        song_id=song_id,
        user_nickname=current_user, 
        rating=rating,
        review_text=review_text,
        review_date=datetime.now().date()  
    )
    db.add(new_review)
    db.commit()
    return RedirectResponse(url="/me", status_code=303)


@app.get("/songs/new")
def new_song_form(request: Request, db: Session = Depends(get_db)):
    producers = db.query(Producer).all()
    return templates.TemplateResponse("new_song.html", {"request": request, "producers": producers})

@app.post("/songs/new")
def create_song(
    request: Request,
    current_user: str = Depends(get_current_user),
    db: Session = Depends(get_db),
    title: str = Form(...),
    duration: str = Form(...),
    genre: str = Form(...),
    producer_nickname: str = Form(...),
):
    new_song = Song(
        title=title,
        release_date=datetime.now().date(),
        duration=duration,
        genre=genre,
        performer_nickname=current_user,
        producer_nickname=producer_nickname,
    )
    db.add(new_song)
    db.commit()
    return RedirectResponse(url="/me", status_code=303)


@app.get("/users/new")
def new_user_form(request: Request):
    return templates.TemplateResponse("new_user.html", {"request": request})

@app.post("/users/new")
def create_user(
    request: Request,
    db: Session = Depends(get_db),
    nickname: str = Form(...),
    email: str = Form(...),
    about: str = Form(...),
    registration_date: str = Form(...)
):
    new_user = User(
        nickname=nickname,
        email=email,
        about=about,
        registration_date=datetime.strptime(registration_date, "%Y-%m-%d").date()
    )
    db.add(new_user)
    db.commit()
    return RedirectResponse(url="/me", status_code=303)


@app.get("/performers/new")
def new_performer_form(request: Request):
    return templates.TemplateResponse("new_performer.html", {"request": request})

@app.post("/performers/new")
def create_performer(
    request: Request,
    db: Session = Depends(get_db),
    nickname: str = Form(...),
    registration_date: str = Form(...),
    about: str = Form(...),
    contact_info: str = Form(...)
):
    new_performer = Performer(
        nickname=nickname,
        registration_date=registration_date,
        about=about,
        contact_info=contact_info
    )
    db.add(new_performer)
    db.commit()
    return RedirectResponse(url="/me", status_code=303)




@app.get("/performers/")
def get_model_data(request: Request, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    table_data = generate_table_response_with_error_handling( request, Performer, db, "performers")
    return templates.TemplateResponse(
        "data_table.html",
        {"request": request, "table": table_data},
    )


@app.get("/users/")
def get_model_data(request: Request, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    table_data = generate_table_response_with_error_handling(request, User, db, "users")
    return templates.TemplateResponse(
        "data_table.html",
        {"request": request, "table": table_data},
    )

@app.get("/albums/")
def get_model_data(request: Request, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    table_data = generate_table_response_with_error_handling(request, Album, db, "albums")
    return templates.TemplateResponse(
        "data_table.html",
        {"request": request, "table": table_data},
    )

@app.get("/songs/")
def get_model_data(request: Request, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    table_data = generate_table_response_with_error_handling(request, Song, db, "songs")
    return templates.TemplateResponse(
        "data_table.html",
        {"request": request, "table": table_data},
    )

@app.get("/reviews/")
def get_model_data(request: Request, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    table_data = generate_table_response_with_error_handling(request, Review, db, "reviews")
    return templates.TemplateResponse(
        "data_table.html",
        {"request": request, "table": table_data},
    )

@app.get("/playlists/")
def get_model_data(request: Request, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    table_data = generate_table_response_with_error_handling(request, Playlist, db, "playlists")
    return templates.TemplateResponse(
        "data_table.html",
        {"request": request, "table": table_data},
    )

@app.get("/producers/")
def get_model_data(request: Request, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    table_data = generate_table_response_with_error_handling(request, Producer, db, "producers")
    return templates.TemplateResponse(
        "data_table.html",
        {"request": request, "table": table_data},
    )

@app.post("/performers/delete")
def delete_performer(
    id: str = Form(...),
    db: Session = Depends(get_db)
):
    try:
        performer = db.query(Performer).filter_by(nickname=id).first()
        if not performer:
            raise HTTPException(status_code=404, detail="Performer not found")
        db.delete(performer)
        db.commit()
        return RedirectResponse(url="/performers", status_code=303)
    except ProgrammingError:
        raise HTTPException(
            status_code=403,
            detail="You do not have the necessary permissions to delete this performer."
        )

@app.post("/users/delete")
def delete_user(
    id: str = Form(...),
    db: Session = Depends(get_db)
):
    try:
        user = db.query(User).filter_by(nickname=id).first()
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        db.delete(user)
        db.commit()
        return RedirectResponse(url="/users", status_code=303)
    except ProgrammingError:
        raise HTTPException(
            status_code=403,
            detail="You do not have the necessary permissions to delete this user."
        )

@app.post("/albums/delete")
def delete_album(
    id: int = Form(...),
    db: Session = Depends(get_db)
):
    try:
        album = db.query(Album).filter_by(album_id=id).first()
        if not album:
            raise HTTPException(status_code=404, detail="Album not found")
        db.delete(album)
        db.commit()
        return RedirectResponse(url="/albums", status_code=303)
    except ProgrammingError:
        raise HTTPException(
            status_code=403,
            detail="You do not have the necessary permissions to delete this album."
        )
    
@app.post("/playlists/delete")
def delete_album(
    id: int = Form(...),
    db: Session = Depends(get_db)
):
    try:
        album = db.query(Playlist).filter_by(playlist_id=id).first()
        if not album:
            raise HTTPException(status_code=404, detail="Album not found")
        db.delete(album)
        db.commit()
        return RedirectResponse(url="/playlist", status_code=303)
    except ProgrammingError:
        raise HTTPException(
            status_code=403,
            detail="You do not have the necessary permissions to delete this album."
        )

@app.post("/songs/delete")
def delete_song(
    id: int = Form(...),
    db: Session = Depends(get_db)
):
    try:
        song = db.query(Song).filter_by(song_id=id).first()
        if not song:
            raise HTTPException(status_code=404, detail="Song not found")
        db.delete(song)
        db.commit()
        return RedirectResponse(url="/songs", status_code=303)
    except ProgrammingError:
        raise HTTPException(
            status_code=403,
            detail="You do not have the necessary permissions to delete this song."
        )

@app.post("/reviews/delete")
def delete_review(
    id: int = Form(...),
    db: Session = Depends(get_db)
):
    try:
        review = db.query(Review).filter_by(review_id=id).first()
        if not review:
            raise HTTPException(status_code=404, detail="Review not found")
        db.delete(review)
        db.commit()
        return RedirectResponse(url="/reviews", status_code=303)
    except ProgrammingError:
        raise HTTPException(
            status_code=403,
            detail="You do not have the necessary permissions to delete this review."
        )

@app.post("/producers/delete")
def delete_producer(
    id: str = Form(...),
    db: Session = Depends(get_db)
):
    try:
        producer = db.query(Producer).filter_by(nickname=id).first()
        if not producer:
            raise HTTPException(status_code=404, detail="Producer not found")
        db.delete(producer)
        db.commit()
        return RedirectResponse(url="/producers", status_code=303)
    except ProgrammingError:
        raise HTTPException(
            status_code=403,
            detail="You do not have the necessary permissions to delete this producer."
        )

# Маршруты представлений ->
@app.get("/performer_song_stats/")
def get_performer_song_stats(request: Request, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return execute_query(lambda db: db.query(PerformerSongStats).all(), "performer_song_stats", db)

@app.get("/performer_reviews_overview/")
def get_performer_reviews_overview(request: Request, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return execute_query(lambda db: db.query(PerformerReviewsOverview).all(), "performer_reviews_overview", db)

@app.get("/user_listening_history/")
def get_user_listening_history(request: Request, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return execute_query(lambda db: db.query(UserListeningHistory).all(), "user_listening_history", db)

@app.get("/user_reviews_overview/")
def get_user_reviews_overview(request: Request, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return execute_query(lambda db: db.query(UserReviewsOverview).all(), "user_reviews_overview", db)