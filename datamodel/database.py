from sqlalchemy import Column, Integer, String, ForeignKey, Float, Table, Boolean, TypeDecorator, Text
from sqlalchemy.orm import declarative_base, relationship
from datamodel.dto import *
import json

Base = declarative_base()

class JsonEncodedList(TypeDecorator):
    impl = Text
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        else:
            return json.dumps(value)
    
    def process_result_value(self, value, dialect):
        if value is None:
            return None
        else:
            return json.loads(value)

game_developers_table = Table(
    "game_developers", Base.metadata,
    Column("game_id", Integer, ForeignKey("games.steam_id"), primary_key=True),
    Column("developer_id", Integer, ForeignKey("developers.dev_id"), primary_key=True),
)

game_publishers_table = Table(
    "game_publishers", Base.metadata,
    Column("game_id", Integer, ForeignKey("games.steam_id"), primary_key=True),
    Column("publisher_id", Integer, ForeignKey("publishers.pub_id"), primary_key=True),
)

class GameTag(Base):
    __tablename__ = "game_tags"
    
    game_id = Column(Integer, ForeignKey("games.steam_id"), primary_key=True)
    tag_id = Column(Integer, ForeignKey("tags.tag_id"), primary_key=True)
    vote_count = Column(Integer, nullable=False)

    game = relationship("Game", back_populates="tags")
    tag = relationship("Tag", back_populates="games")

class Game(Base):
    __tablename__ = "games"

    steam_id = Column(Integer, primary_key=True, autoincrement=False)
    title = Column(String, nullable=False)
    short_desc_sentiment = Column(Float, nullable=False)
    long_desc_sentiment = Column(Float, nullable=False)
    age_rating = Column(String, nullable=False)
    total_revs = Column(Integer, nullable=False)
    total_pos_revs_perc = Column(Integer, nullable=False)
    total_eng_revs = Column(Integer, nullable=False)
    total_pos_eng_revs_perc = Column(Integer, nullable=False)
    more_like_this = Column(JsonEncodedList)
    release_year = Column(Integer, nullable=False)
    
    review_sentiments = relationship("ReviewSentiment", back_populates="game", cascade="all, delete-orphan")
    developers = relationship("Developer", secondary=game_developers_table, back_populates="games")
    publishers = relationship("Publisher", secondary=game_publishers_table, back_populates="games")
    tags = relationship("GameTag", back_populates="game", cascade="all, delete-orphan")

    def to_dto(self) -> GameDTO:
        return GameDTO(
            steam_id=self.steam_id,
            title=self.title,
            short_desc_sentiment=self.short_desc_sentiment,
            long_desc_sentiment=self.long_desc_sentiment,
            age_rating=self.age_rating,
            total_revs=self.total_revs,
            total_pos_revs_perc=self.total_pos_revs_perc,
            total_eng_revs=self.total_eng_revs,
            total_pos_eng_revs_perc=self.total_pos_eng_revs_perc,
            release_year=self.release_year,

            review_sentiments=[
                ReviewSentimentDTO(sentiment_score=rs.sentiment_score, recommend=rs.recommend)
                for rs in self.review_sentiments
            ],
            developers=[
                DeveloperDTO(dev_name=dev.dev_name)
                for dev in self.developers
            ],
            publishers=[
                PublisherDTO(pub_name=pub.pub_name)
                for pub in self.publishers
            ],
            tags=[
                TagDTO(tag_name=gt.tag.tag_name, vote_count=gt.vote_count)
                for gt in self.tags
            ],
            more_like_this=self.more_like_this
        )

class ReviewSentiment(Base):
    __tablename__ = "review_sentiments"

    review_id = Column(Integer, primary_key=True, autoincrement=True)
    sentiment_score = Column(Float, nullable=False)
    recommend = Column(Boolean, nullable=False)
    game_id = Column(Integer, ForeignKey("games.steam_id"), nullable=False)

    game = relationship("Game", back_populates="review_sentiments")

class Tag(Base):
    __tablename__ = "tags"

    tag_id = Column(Integer, primary_key=True, autoincrement=True)
    tag_name = Column(String, nullable=False, unique=True)

    games = relationship("GameTag", back_populates="tag")

class Developer(Base):
    __tablename__ = "developers"

    dev_id = Column(Integer, primary_key=True, autoincrement=True)
    dev_name = Column(String, nullable=False, unique=True)

    games = relationship("Game", secondary=game_developers_table, back_populates="developers")

class Publisher(Base):
    __tablename__ = "publishers"

    pub_id = Column(Integer, primary_key=True, autoincrement=True)
    pub_name = Column(String, nullable=False, unique=True)

    games = relationship("Game", secondary=game_publishers_table, back_populates="publishers")
