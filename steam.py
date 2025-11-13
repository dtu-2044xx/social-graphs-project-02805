import requests
import re
id = str(2592160)
pagehtml = requests.get("https://store.steampowered.com/app/"+id+"/?l=english").text
rawtags = re.findall(r'"tagid"[^}]*',pagehtml)

tagtuples = [(re.search(r'name":[^,]*',x).group()[7:-1],re.search(r'count":[^,]*',x).group()[8:-1]) for x in rawtags]

ratingchunk = re.search(r'<span class="review_summary_count">[^%]*%',pagehtml).group()
totalreviews = re.search(r'>[0-9]+[,[0-9]+]?<',ratingchunk).group()[1:-1]
positivepercents = re.search(r'[0-9]+[,[0-9]+]?%',ratingchunk).group()[:-1] 
print(totalreviews)
print(positivepercents)

englishchunkreview = re.search(r'[0-9][^y]*your language',pagehtml).group()
englishpositivepercents = englishchunkreview[:2]
englishtotalreviews = re.search(r'\d[,[\d]+]?',englishchunkreview[3:]).group()
print(englishtotalreviews)
print(englishpositivepercents)


recommendedhtml = requests.get("https://store.steampowered.com/recommended/morelike/app/"+id+"/?quot&?l=english").text
recommendations = re.findall(r'<a class="recommendation_btn"[^>]*>',recommendedhtml)[:9]
nextids = [re.search(r'app\/[\d]*',recommendation).group()[4:] for recommendation in recommendations]
print(nextids)

response1 = requests.get("https://store.steampowered.com/appreviews/"+id+"?json=1&num_per_page=100&language=english&cursor=*")
if response1.status_code == 200:
    reviews = [(x["review"],x["voted_up"]) for x in response1.json()["reviews"]]
    #print(reviews)

response2 = requests.get("https://store.steampowered.com/api/appdetails?appids="+id+"&l=english%20to%20obtain:")
if response2.status_code == 200:
    details = response2.json()[id]['data']
    title = details["name"]
    longdesc = details["detailed_description"]
    shortdesc = details["short_description"]
    print(title)
    print(shortdesc)
