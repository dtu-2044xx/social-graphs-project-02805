import requests
import re
from datamodel.dto import *
from sentimentCalc import calculateSentimentOfText

def get_dto_from_steam(steamid) -> GameDTO:
    id = str(steamid)
    pagehtml = requests.get("https://store.steampowered.com/app/"+id+"/?l=english").text
    rawtags = re.findall(r'"tagid"[^}]*',pagehtml)

    tagDTOs = []
    tagtuples = [(re.search(r'name":[^,]*',x).group()[7:-1],re.search(r'count":[^,]*',x).group()[8:-1]) for x in rawtags]
    for tagTuple in tagtuples:
        tag_dto = TagDTO(tag_name=tagTuple[0], vote_count=int(tagTuple[1]) if tagTuple[1].isdigit() else 0)
        tagDTOs.append(tag_dto)

    ratingchunk = re.search(r'<span class="review_summary_count">[^%]*%',pagehtml).group()
    totalreviews = re.search(r'>[0-9]+[,[0-9]+]?<',ratingchunk).group()[1:-1]
    positivepercents = re.search(r'[0-9]+[,[0-9]+]?%',ratingchunk).group()[:-1] 

    englishchunkreview = re.search(r'[0-9][^y]*your language',pagehtml).group()
    englishpositivepercents = englishchunkreview[:2]
    englishtotalreviews = re.search(r'\d[,[\d]+]?',englishchunkreview[3:]).group()

    recommendedhtml = requests.get("https://store.steampowered.com/recommended/morelike/app/"+id+"/?quot&?l=english").text
    recommendations = re.findall(r'<a class="recommendation_btn"[^>]*>',recommendedhtml)[:9]
    more_like_this_ids = [int(re.search(r'app\/[\d]*',recommendation).group()[4:]) for recommendation in recommendations]

    response1 = requests.get("https://store.steampowered.com/appreviews/"+id+"?json=1&num_per_page=100&language=english&cursor=*")
    if response1.status_code == 200:
        reviews = [(x["review"],x["voted_up"]) for x in response1.json()["reviews"]]
    reviewDTOs = []
    for review in reviews[:2]: # TODO: remove limit
        reviewDTO = ReviewSentimentDTO(recommend=review[1], sentiment_score=calculateSentimentOfText(review[0]))
        reviewDTOs.append(reviewDTO)

    response2 = requests.get("https://store.steampowered.com/api/appdetails?appids="+id+"&l=english%20to%20obtain:")
    if response2.status_code == 200:
        details = response2.json()[id]['data']
        title = details["name"]
        longdesc = details["detailed_description"]
        shortdesc = details["short_description"]
        pegiRating = details["ratings"]["pegi"]["rating"]
        developers = details["developers"]
        publishers = details["publishers"]

    return GameDTO(
        steam_id=steamid,
        title=title,
        short_desc_sentiment=calculateSentimentOfText(shortdesc),
        long_desc_sentiment=calculateSentimentOfText(longdesc),
        pegi_rating=pegiRating,
        total_revs=int(totalreviews.replace(",", "")),
        total_pos_revs_perc=int(positivepercents.replace(",", "")),
        total_eng_revs=int(englishtotalreviews.replace(",", "")),
        total_pos_eng_revs_perc=int(englishpositivepercents.replace(",", "")),
        review_sentiments=reviewDTOs,
        developers=[DeveloperDTO(dev_name=dev) for dev in developers],
        publishers=[PublisherDTO(pub_name=pub) for pub in publishers],
        tags=tagDTOs,
        more_like_this=more_like_this_ids
    )
