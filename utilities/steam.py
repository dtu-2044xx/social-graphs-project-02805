import requests
import re
from utilities.dto import *
from utilities.sentimentCalc import calculateSentimentOfText
from typing import Tuple, List
from datetime import datetime
from utilities.client import get_all_games


def get_dto_from_steam(steamid) -> GameDTO:
    id = str(steamid)
    pagehtml = requests.get("https://store.steampowered.com/app/"+id+"/?l=english").text
    rawtags = re.findall(r'"tagid"[^}]*',pagehtml)

    tagDTOs = []
    tagtuples = [(re.search(r'name":[^,]*',x).group()[7:-1],re.search(r'count":[^,]*',x).group()[7:]) for x in rawtags]
    for tagTuple in tagtuples:
        tag_dto = TagDTO(tag_name=tagTuple[0], vote_count=int(tagTuple[1]) if tagTuple[1].isdigit() else 0)
        tagDTOs.append(tag_dto)
    try:
        ratingchunk = re.search(r'<span class="review_summary_count">[^%]*%',pagehtml).group()
        totalreviews = re.search(r'>[0-9]+[,[0-9]+]?<',ratingchunk).group()[1:-1]
        positivepercents = re.search(r'[0-9]+[,[0-9]+]?%',ratingchunk).group()[:-1] 
    except:
        try:
            ratingchunk = re.search(r'[\d]*% of the \d[,[\d]+]? user reviews for this game',pagehtml).group()
            totalreviews = re.search(r'[0-9]+[,[0-9]+]? u',ratingchunk).group()[:-2]
            positivepercents = re.search(r'[0-9]+[,[0-9]+]?%',ratingchunk).group()[:-1] 
        except:
            totalreviews = "-1"
            positivepercents = "-1"
    try:
        englishchunkreview = re.search(r'[0-9][^y]*your language',pagehtml).group()
        englishpositivepercents = re.search(r'[0-9]+[,[0-9]+]?%',englishchunkreview).group()[:-1]
        englishtotalreviews = re.search(r'\d[,[\d]+]?',englishchunkreview[3:]).group()
    except:
        englishpositivepercents = "-1"
        englishtotalreviews = "-1"
    

    recommendedhtml = requests.get("https://store.steampowered.com/recommended/morelike/app/"+id+"/?quot&?l=english").text
    recommendations = re.findall(r'<a class="recommendation_btn"[^>]*>',recommendedhtml)[:9]
    more_like_this_ids = [int(re.search(r'app\/[\d]*',recommendation).group()[4:]) for recommendation in recommendations]

    response1 = requests.get("https://store.steampowered.com/appreviews/"+id+"?json=1&num_per_page=100&language=english&cursor=*")
    if response1.status_code == 200:
        reviews = [(x["review"],x["voted_up"]) for x in response1.json()["reviews"]]
    reviewDTOs = []
    for review in reviews:
        sentiment_score=calculateSentimentOfText(review[0])
        if sentiment_score is not None:
            reviewDTO = ReviewSentimentDTO(recommend=review[1], sentiment_score=sentiment_score)
            reviewDTOs.append(reviewDTO)

    response2 = requests.get("https://store.steampowered.com/api/appdetails?appids="+id+"&l=english%20to%20obtain:")
    if response2.status_code == 200:
        details = response2.json()[id]['data']
        title = details.get("name", "Unknown")
        longdesc = details.get("detailed_description", "Unknown")
        longdescSentiment = calculateSentimentOfText(longdesc)
        shortdesc = details.get("short_description", "Unknwon")
        shortdescSentiment = calculateSentimentOfText(shortdesc)
        ageRating = "Unknown"
        if "ratings" in details and details["ratings"] is not None:
            if "steam_germany" in details["ratings"]:
                match details["ratings"]["steam_germany"]["rating"]:
                    case "0":
                        ageRating = "Any age"
                    case "6" | "12":
                        ageRating = "Children"
                    case "16":
                        ageRating = "Teenager"
                    case "18":
                        ageRating = "Mature"
            elif "pegi" in details["ratings"]:
                match details["ratings"]["pegi"]["rating"]:
                    case "3":
                        ageRating = "Any age"
                    case "7" | "12":
                        ageRating = "Children"
                    case "16":
                        ageRating = "Teenager"
                    case "18":
                        ageRating = "Mature"
            elif "esrb" in details["ratings"]:
                match details["ratings"]["esrb"]["rating"]:
                    case "e":
                        ageRating = "Any age"
                    case "e10":
                        ageRating = "Children"
                    case "t":
                        ageRating = "Teenager"
                    case "m":
                        ageRating = "Mature"
        developers = details.get("developers", "Unknown")
        publishers = details.get("publishers", "Unknown")
        releaseYear = 0
        if "release_date" in details:
            if "coming_soon" in details["release_date"] and details["release_date"]["coming_soon"] == True:
                    releaseYear = 1
            elif "date" in details["release_date"] and len(details["release_date"]["date"]) != 0:
                    try:
                        releaseYear = datetime.strptime(details["release_date"]["date"], "%d %b, %Y").year
                    except:
                        releaseYear = 2
            
    return GameDTO(
        steam_id=steamid,
        title=title,
        long_desc_sentiment=longdescSentiment if longdescSentiment is not None else -1.0,
        short_desc_sentiment=shortdescSentiment if shortdescSentiment is not None else -1.0,
        age_rating=ageRating,
        total_revs=int(totalreviews.replace(",", "")),
        total_pos_revs_perc=int(positivepercents.replace(",", "")),
        total_eng_revs=int(englishtotalreviews.replace(",", "")),
        total_pos_eng_revs_perc=int(englishpositivepercents.replace(",", "")),
        review_sentiments=reviewDTOs,
        developers=[DeveloperDTO(dev_name=dev) for dev in developers],
        publishers=[PublisherDTO(pub_name=pub) for pub in publishers],
        tags=tagDTOs,
        more_like_this=more_like_this_ids,
        release_year=releaseYear
    )


def BFS_from_IDs(steamids: List[int], max: int, progressPrint: bool = False, initChecked:List[int] = None) -> Tuple[List[GameDTO], List[int]]:
    checked = set(steamids)
    offset = 0
    if initChecked != None:
        checked = checked.union(initChecked)
        offset = len(initChecked)
    dtos = []
    rejects = []
    while len(steamids) > 0:
        if(len(dtos)+offset>=max):
            return dtos,rejects.extend(steamids)
        if progressPrint and len(dtos) % 10 == 0:
            print(f"{len(dtos)} out of {max} found")
        id = steamids.pop(0)
        try:
            current_game = get_dto_from_steam(id)
            dtos.append(current_game)
            for id in current_game.more_like_this:
                if id not in checked and len(checked)<max:
                    steamids.append(id)
                    checked.add(id)
        except Exception as e:
            print(f"{id} failed due to", e)
            rejects.append(id)
    if progressPrint:
        print(f"{len(dtos)} out of {max} found")
    return (dtos,rejects)

def extendDataSet(number:int):
    games = get_all_games(True)
    if games != None:
        existingIDs = [g.steam_id for g in games]
        continuepoints = set()
        for g in games:
            for mlt in g.more_like_this:
                if mlt not in existingIDs:
                    continuepoints.add(mlt)
        if continuepoints ==[]:
            return None
        return BFS_from_IDs(list(continuepoints),number+len(existingIDs),False,existingIDs)