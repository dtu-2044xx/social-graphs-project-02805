import os
import sqlite3
from flask import Flask, request, jsonify, g
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, joinedload
from sqlalchemy.orm import Session as SQLAlchemySession
from datamodel import *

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
    data = request.json
    if not data or "SteamID" not in data:
        return jsonify({"error": "Invalid data"}), 400
    
    db = get_db()
    gameExists = db.query(Game).filter_by(SteamID=data['SteamID']).first()
    if not gameExists:

        game = Game(
            SteamID=data["SteamID"],
            Title=data["Title"],
            DescriptionSentiment=data["DescriptionSentiment"],
            TotalRevs=data["TotalRevs"],
            TotalPosRevs=data["TotalPosRevs"]
        )

        if "Tags" in data:
            game.tags.clear()
            for tagName, tagVote in data["Tags"]:
                tag = db.query(Tag).filter_by(TagName=tagName).first()
                if not tag:
                    tag = Tag(TagName=tagName)
                gameTag = GameTag(Count=tagVote)
                gameTag.tag = tag
                game.tags.append(gameTag)
        
        if "ReviewSentiments" in data:
            game.reviews.clear()
            for sentiment in data["ReviewSentiments"]:
                reviewSentiment = Review(Sentiment=sentiment)
                game.reviews.append(reviewSentiment)
        
        db.add(game)
        db.commit()

        return jsonify({"success": True, "steamID": game.SteamID}), 201
    return jsonify({"erro": "Game already exists"}), 400

@app.route("/game/<int:steamid>", methods=["GET"])
def get_game(steamid):
    db = get_db()
    game = db.query(Game).options(joinedload(Game.tags)).filter_by(SteamID=steamid).first()
    if game:
        return jsonify(game.to_dict())
    else:
        return jsonify({"error": "Game not found"}), 404

if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000, debug=True)