from sqlalchemy import Column, Integer, String, ForeignKey, Text, Date, Float
from sqlalchemy.orm import relationship
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class Performer(Base):
    __tablename__ = 'performers'

    nickname = Column(String, primary_key=True)
    registration_date = Column(Date)
    about = Column(Text)
    contact_info = Column(Text)

class User(Base):
    __tablename__ = 'users'

    nickname = Column(String, primary_key=True)
    registration_date = Column(Date)
    email = Column(String, unique=True)
    about = Column(Text)

class Album(Base):
    __tablename__ = 'albums'

    album_id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String)
    release_date = Column(Date)
    performer_nickname = Column(String, ForeignKey('performers.nickname'))

class Song(Base):
    __tablename__ = 'songs'

    song_id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String)
    release_date = Column(Date)
    duration = Column(String)
    genre = Column(String)
    performer_nickname = Column(String, ForeignKey('performers.nickname'))
    producer_nickname = Column(String, ForeignKey('producers.nickname'))

class Review(Base):
    __tablename__ = 'reviews'

    review_id = Column(Integer, primary_key=True, autoincrement=True)
    song_id = Column(Integer, ForeignKey('songs.song_id'))
    user_nickname = Column(String, ForeignKey('users.nickname'))
    rating = Column(Integer)
    review_text = Column(Text)
    review_date = Column(Date)

class Playlist(Base):
    __tablename__ = 'playlists'

    playlist_id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String)
    creation_date = Column(Date)
    user_nickname = Column(String, ForeignKey('users.nickname'))

class BelongsToAlbum(Base):
    __tablename__ = 'belongs_to_album'

    album_id = Column(Integer, ForeignKey('albums.album_id'), primary_key=True)
    song_id = Column(Integer, ForeignKey('songs.song_id'), primary_key=True)

class BelongsToPlaylist(Base):
    __tablename__ = 'belongs_to_playlist'

    playlist_id = Column(Integer, ForeignKey('playlists.playlist_id'), primary_key=True)
    song_id = Column(Integer, ForeignKey('songs.song_id'), primary_key=True)

class Listening(Base):
    __tablename__ = 'listenings'

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_nickname = Column(String, ForeignKey('users.nickname'))
    song_id = Column(Integer, ForeignKey('songs.song_id'))
    listening_date = Column(Date)

class Producer(Base):
    __tablename__ = 'producers'

    nickname = Column(String, primary_key=True)
    registration_date = Column(Date)
    about = Column(Text)
    contact_info = Column(Text)

class PerformerSongStats(Base):
    __tablename__ = 'performer_song_stats'

    performer_nickname = Column(String, primary_key=True) 
    song_title = Column(String, primary_key=True)
    album_title = Column(String)
    release_date = Column(Date)
    genre = Column(String)
    total_listenings = Column(Integer)

class PerformerReviewsOverview(Base):
    __tablename__ = 'performer_reviews_overview'

    performer_nickname = Column(String, primary_key=True) 
    song_title = Column(String, primary_key=True)
    total_reviews = Column(Integer)
    average_rating = Column(Float)
    all_reviews = Column(Text)

class UserListeningHistory(Base):
    __tablename__ = 'user_listening_history'

    user_nickname = Column(String, primary_key=True)  
    song_title = Column(String, primary_key=True)
    performer_nickname = Column(String)
    album_title = Column(String)
    release_date = Column(Date)
    genre = Column(String)
    times_listened = Column(Integer)

class UserReviewsOverview(Base):
    __tablename__ = 'user_reviews_overview'

    user_nickname = Column(String, primary_key=True) 
    song_title = Column(String, primary_key=True)
    performer_nickname = Column(String)
    review_date = Column(Date)
    rating = Column(Integer)
    review_text = Column(Text)