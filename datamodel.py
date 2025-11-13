from sqlalchemy import create_engine, Column, Integer, String, ForeignKey, Float
from sqlalchemy.orm import declarative_base, relationship, sessionmaker

Base = declarative_base()

class GameTag(Base):
    __tablename__ = "game_tags"
    GameID = Column("game_id", Integer, ForeignKey("games.SteamID"), primary_key=True)
    TagID = Column("tag_id", Integer, ForeignKey("tags.TagID"), primary_key=True)
    Count = Column(Integer, nullable=False)

    game = relationship("Game", back_populates="tags")
    tag = relationship("Tag", back_populates="games")

class Game(Base):
    __tablename__ = "games"
    SteamID = Column(Integer, primary_key=True)
    Title = Column(String, nullable=False)
    DescriptionSentiment = Column(Integer, nullable=False)
    TotalRevs = Column(Integer, default=0)
    TotalPosRevs = Column(Integer, default=0)
    
    reviews = relationship("Review", back_populates="game", cascade="all, delete-orphan")

    tags = relationship("GameTag", back_populates="game", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Game(Title='{self.Title}', SteamID={self.SteamID})>"
    
    def to_dict(self):
        return {
            "SteamID": self.SteamID,
            "Title": self.Title,
            "DescriptionSentiment": self.DescriptionSentiment,
            "TotalRevs": self.TotalRevs,
            "TotalPosRevs": self.TotalPosRevs,
            "ReviewSentiments": [review.Sentiment for review in self.reviews],
            "Tags": [{"name": tag.tag.TagName, "count": tag.Count} for tag in self.tags]
        }

class Review(Base):
    __tablename__ = "reviews"

    ReviewID = Column(Integer, primary_key=True, autoincrement=True)
    Sentiment = Column(Float)
    GameID = Column(Integer, ForeignKey("games.SteamID"), nullable=False)

    game = relationship("Game", back_populates="reviews")

    def __repr__(self):
        return f"<Review(Game='{self.game.Title}', Content='{self.Content[:20]}...')>"

class Tag(Base):
    __tablename__ = "tags"

    TagID = Column(Integer, primary_key=True, autoincrement=True)
    TagName = Column(String, nullable=False, unique=True)

    games = relationship("GameTag", back_populates="tag", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Tag(TagName='{self.TagName}')>"
    
def get_session(db_path="data.db"):
    engine = create_engine(f"sqlite:///{db_path}")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    return Session()