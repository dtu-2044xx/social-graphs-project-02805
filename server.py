import os
from flask import Flask, request, jsonify, g
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.orm import Session as SQLAlchemySession
from datamodel.database import *
from datamodel.dto import *
from pydantic import ValidationError

DB_FILE = "data.db"
DATABASE_URI = f"sqlite:///{DB_FILE}"

app = Flask(__name__)
engine = create_engine(DATABASE_URI)
Session = sessionmaker(bind=engine)

def init_db():
    if not os.path.exists(DB_FILE):
        print("Database file not found... creating it")
        Base.metadata.create_all(engine)
        print("Database created")

def get_db() -> SQLAlchemySession:
    return g.db_session

@app.before_request
def before_request():
    g.db_session = Session()

@app.teardown_request
def teardown_request(exception=None):
    db_session = g.pop("db_session", None)
    if db_session is not None:
        db_session.close()

@app.route("/game", methods=["POST"])
def add_game():
    try:
        game_dto = GameDTO.model_validate(request.json)
    except ValidationError as e:
        err = APIError(type="Pydantic ValidationError", msg=str(e))
        resp = APIResponse(status="error", error=err)
        return jsonify(resp.model_dump()), 400
    
    db = get_db()
    res = add_game_to_db(db, game_dto)
    if res == "Added":
        resp = APIResponse(status="success")
        return jsonify(resp.model_dump()), 201
    elif res == "Exists":
        resp = APIResponse(status="success")
        return jsonify(resp.model_dump()), 200
    else:
        err = APIError(type="SQLAlchemy IntegrityError", msg=res)
        resp = APIResponse(status="error", error=err)
        return jsonify(resp.model_dump()), 409

@app.route("/game/all", methods=["GET"])
def get_all_games():
    db = get_db()
    all_games_dtos = get_all_games_from_db(db)
    resp = APIResponse[List[GameDTO]](status="success", payload=all_games_dtos)
    return jsonify(resp.model_dump()), 200

@app.route("/tag/all-with-game-count", methods=["GET"])
def get_all_tags_with_game_count():
    db = get_db()
    all_tags_with_game_count = get_all_tags_with_game_count_from_db(db)
    resp = APIResponse[List[TagWithGameCountDTO]](status="success", payload=all_tags_with_game_count)
    return jsonify(resp.model_dump()), 200

if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000, debug=True)