import requests
from datamodel.dto import *
from typing import List
from pydantic import TypeAdapter

API_BASE_URL = "http://127.0.0.1:5000"

GameDTORespValidator = TypeAdapter(APIResponse[GameDTO])
GameDTOListRespValidator = TypeAdapter(APIResponse[List[GameDTO]])
GenericRespValidator = TypeAdapter(APIResponse)
TagWithGameCountDTORespValidator = TypeAdapter(APIResponse[List[TagWithGameCountDTO]])

def add_game(game_dto: GameDTO) -> bool:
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

def get_all_games() -> List[GameDTO] | None:
    response = requests.get(f"{API_BASE_URL}/game/all")
    responseData = GameDTOListRespValidator.validate_python(response.json())

    if responseData.status == "error":
        print(f"Error in getting all games: {responseData.error.type} - {responseData.error.msg}")
        return None
    else:
        return responseData.payload

def get_all_tags_with_game_count() -> List[TagWithGameCountDTO] | None:
    response = requests.get(f"{API_BASE_URL}/tag/all-with-game-count")
    responseData = TagWithGameCountDTORespValidator.validate_python(response.json())

    if responseData.status == "error":
        print(f"Error in getting all tags with game count: {responseData.error.type} - {responseData.error.msg}")
        return None
    else:
        return responseData.payload