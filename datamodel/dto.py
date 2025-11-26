from typing import List, Generic, TypeVar, Literal
from pydantic import BaseModel

class TagDTO(BaseModel):
    tag_name: str
    vote_count: int

class DeveloperDTO(BaseModel):
    dev_name: str

class PublisherDTO(BaseModel):
    pub_name: str

class ReviewSentimentDTO(BaseModel):
    sentiment_score: float
    recommend: bool

class GameDTO(BaseModel):
    steam_id: int
    title: str
    short_desc_sentiment: float
    long_desc_sentiment: float
    age_rating: str
    total_revs: int
    total_pos_revs_perc: int
    total_eng_revs: int
    total_pos_eng_revs_perc: int
    release_year: int

    review_sentiments: List[ReviewSentimentDTO]
    developers: List[DeveloperDTO]
    publishers: List[PublisherDTO]
    tags: List[TagDTO]
    more_like_this: List[int]

PayloadType = TypeVar("PayloadType")

class APIError(BaseModel):
    type: str
    msg: str

class APIResponse(BaseModel, Generic[PayloadType]):
    status: Literal["success", "error"]
    payload: PayloadType | None = None
    error: APIError | None = None

class TagWithGameCountDTO(BaseModel):
    tag_name: str
    game_count: int