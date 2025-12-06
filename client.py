import requests
from datamodel.dto import *
from typing import List
from pydantic import TypeAdapter
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import os
from datamodel.database import *
from sqlalchemy.orm import Session as SQLAlchemySession

API_BASE_URL = "http://127.0.0.1:5000"
DB_FILE = "data.db"
DATABASE_URI = f"sqlite:///{DB_FILE}"

engine = create_engine(DATABASE_URI)
Session = sessionmaker(bind=engine)

GameDTORespValidator = TypeAdapter(APIResponse[GameDTO])
GameDTOListRespValidator = TypeAdapter(APIResponse[List[GameDTO]])
GenericRespValidator = TypeAdapter(APIResponse)
TagWithGameCountDTORespValidator = TypeAdapter(APIResponse[List[TagWithGameCountDTO]])

def add_game(game_dto: GameDTO, local: bool) -> bool:
    if local:
        db = get_db()
        res = add_game_to_db(db, game_dto)
        db.close()
        if res == "Added":
            return True
        else:
            return False
    else:
        response = requests.post(f"{API_BASE_URL}/game", json=game_dto.model_dump())
        responseData = GenericRespValidator.validate_python(response.json())
        
        if responseData.status == "error":
            print(f"Error in adding game: {responseData.error.type} - {responseData.error.msg}")
            return False
        else:
            return True

def get_game(steamid) -> GameDTO | None:
    response = requests.get(f"{API_BASE_URL}/game/{steamid}")
    responseData = GameDTORespValidator.validate_python(response.json())

    if responseData.status == "error":
        print(f"Error in adding game: {responseData.error.type} - {responseData.error.msg}")
        return None
    else:
        return responseData.payload

def get_all_games(local: bool) -> List[GameDTO] | None:
    if local:
        db = get_db()
        gameList = get_all_games_from_db(db)
        db.close()
        return gameList
    else:
        response = requests.get(f"{API_BASE_URL}/game/all")
        responseData = GameDTOListRespValidator.validate_python(response.json())

        if responseData.status == "error":
            print(f"Error in getting all games: {responseData.error.type} - {responseData.error.msg}")
            return None
        else:
            return responseData.payload

def get_all_tags_with_game_count(local: bool) -> List[TagWithGameCountDTO] | None:
    if local:
        db = get_db()
        tagGameList = get_all_tags_with_game_count_from_db(db)
        db.close()
        return tagGameList
    else:
        response = requests.get(f"{API_BASE_URL}/tag/all-with-game-count")
        responseData = TagWithGameCountDTORespValidator.validate_python(response.json())

        if responseData.status == "error":
            print(f"Error in getting all tags with game count: {responseData.error.type} - {responseData.error.msg}")
            return None
        else:
            return responseData.payload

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