from nltk.tokenize import word_tokenize
from nltk.corpus import stopwords

happinessdatalines = open("Data_Set_S1.txt","r",encoding="utf-8").readlines()[4:]
mapOfHappiness = dict()
for l in happinessdatalines:
    l2 = l.split()
    mapOfHappiness[l2[0]]=float(l2[2])

def calculateSentimentOfText(textString) -> float | None:
    wordsScored = 0
    happinessSum = 0
    tokens = word_tokenize(textString)
    tokens = [word.lower() for word in tokens]
    words = [word for word in tokens if word.isalpha()]
    stopWords = set(stopwords.words("english"))
    words = [word for word in words if not word in stopWords]

    for word in words:
        happinessScore = mapOfHappiness.get(word, None)
        if happinessScore == None: continue
        wordsScored += 1
        happinessSum += happinessScore
    
    if wordsScored == 0:
        return None
    return happinessSum / wordsScored