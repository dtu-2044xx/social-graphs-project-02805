import os
from flask import Flask, request, jsonify, g
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, joinedload
from sqlalchemy.orm import Session as SQLAlchemySession
from datamodel.database import *
from datamodel.dto import *
from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError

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
        return jsonify({"error": "Invalid input data", "details": e.errors()}), 400
    
    db = get_db()

    new_game = Game(
        steam_id=game_dto.steam_id,
        title=game_dto.title,
        short_desc_sentiment=game_dto.short_desc_sentiment,
        long_desc_sentiment=game_dto.long_desc_sentiment,
        pegi_rating=game_dto.pegi_rating,
        total_revs=game_dto.total_revs,
        total_pos_revs_perc=game_dto.total_pos_revs_perc,
        total_eng_revs=game_dto.total_eng_revs,
        total_pos_eng_revs_perc=game_dto.total_pos_revs_perc,
        more_like_this=game_dto.more_like_this
    )

    db.add(new_game)

    def get_or_create(model, name_attr, name_value):
        instance = db.query(model).filter(getattr(model, name_attr) == name_value).first()
        if instance:
            return instance
        else:
            instance = model(**{name_attr: name_value})
            db.add(instance)
            return instance
    
    for tag_dto in game_dto.tags:
        tag_obj = get_or_create(Tag, "tag_name", tag_dto.tag_name)
        new_game_tag = GameTag(game=new_game, vote_count=tag_dto.vote_count, tag=tag_obj)
        db.add(new_game_tag)

    for dev_dto in game_dto.developers:
        dev_obj = get_or_create(Developer, "dev_name", dev_dto.dev_name)
        new_game.developers.append(dev_obj)

    for pub_dto in game_dto.publishers:
        pub_obj = get_or_create(Publisher, "pub_name", pub_dto.pub_name)
        new_game.publishers.append(pub_obj)

    for review_dto in game_dto.review_sentiments:
        review_obj = ReviewSentiment(sentiment_score=review_dto.sentiment_score, recommend=review_dto.recommend)
        new_game.review_sentiments.append(review_obj)

    try:
        db.commit()
    except IntegrityError as e:
        db.rollback()
        return jsonify({
            "error": "Error in inserting game",
            "details": e.errors()
        }), 409
    
    return jsonify({"success": True, "steam_id": new_game.steam_id}), 201

@app.route("/game/<int:steamid>", methods=["GET"])
def get_game(steamid):
    db = get_db()

    game: Game = db.query(Game).options(
        joinedload(Game.tags).joinedload(GameTag.tag),
        joinedload(Game.developers),
        joinedload(Game.publishers),
        joinedload(Game.review_sentiments),
    ).filter(Game.steam_id==steamid).first()

    if game:
        game_dto = game.to_dto()
        return jsonify(game_dto.model_dump())
    else:
        return jsonify({"error": "Game not found"}), 404

@app.route("/game/all", methods=["GET"])
def get_all_games():
    db = get_db()
    all_games = db.query(Game).all()
    all_games_dtos = [game.to_dto().model_dump() for game in all_games]
    return jsonify(all_games_dtos)

if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000, debug=True)