from utilities.dto import *
from typing import List
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import os
from utilities.database import *
from sqlalchemy.orm import Session as SQLAlchemySession

DB_FILE = "data.db"
DATABASE_URI = f"sqlite:///{DB_FILE}"

engine = create_engine(DATABASE_URI)
Session = sessionmaker(bind=engine)

def add_game(game_dto: GameDTO) -> bool:
    db = get_db()
    res = add_game_to_db(db, game_dto)
    db.close()
    if res == "Added":
        return True
    else:
        return False

def get_all_games() -> List[GameDTO] | None:
    db = get_db()
    gameList = get_all_games_from_db(db)
    db.close()
    return gameList

def get_all_tags_with_game_count() -> List[TagWithGameCountDTO] | None:
    db = get_db()
    tagGameList = get_all_tags_with_game_count_from_db(db)
    db.close()
    return tagGameList

def init_db(reset: bool):
    if not os.path.exists(DB_FILE):
        print("Database file not found... creating it")
        Base.metadata.create_all(engine)
        print("Database created")
    elif reset:
        print("Resetting database")
        Base.metadata.drop_all(engine)
        Base.metadata.create_all(engine)
        print("Database reset")

def get_db() -> SQLAlchemySession:
    return Session()