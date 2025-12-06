import networkx as nx
from datamodel.analysis import *
from datamodel.dto import *
from typing import Dict
from collections import Counter
import matplotlib.pyplot as plt

def nodeAnalysis(GCC: nx.Graph, gameDict: Dict[int, GameDTO], communityMap: TagCommunityMap, topX: int, printRes: bool = False) -> NodeAnalysis:
    totalDegSorted = sorted(GCC.degree(), reverse=True, key=lambda x: x[1])
    inDegreeSorted = sorted(GCC.in_degree,reverse=True,key=lambda x: x[1])
    outDegreeSorted = sorted(GCC.out_degree,reverse=True,key=lambda x: x[1])
    betCentrality = nx.betweenness_centrality(GCC, normalized=True)
    betCentralitySorted = sorted(betCentrality.items(), key=lambda x: x[1], reverse=True)
    eigenCentrality = nx.eigenvector_centrality(GCC, max_iter=1000, tol=1e-6)
    eigenCentralityInSorted = sorted(eigenCentrality.items(), key=lambda x: x[1], reverse=True)
    eigenCentralityOut = nx.eigenvector_centrality(GCC.reverse(), max_iter=1000, tol=1e-6)
    eigenCentralityOutSorted = sorted(eigenCentralityOut.items(), key=lambda x: x[1], reverse=True)

    if printRes:
        print(f"{f"Top {topX} for":<11}{"In-degree":<55}{"Node-Bet-central":<65}{"Eigen-in":<70}{"Eigen-out"}")
        for i in range(topX):
            steamIDEigenIn = eigenCentralityInSorted[i][0]
            steamIDEigenOut = eigenCentralityOutSorted[i][0]
            steamIDBetCent = betCentralitySorted[i][0]
            for community, gameList in communityMap.items():
                for game in gameList:
                    if game.steam_id == steamIDEigenIn:
                        commEigIn = community
                    if game.steam_id == steamIDEigenOut:
                        commEigOut = community
                    if game.steam_id == steamIDBetCent:
                        commBetCent = community
            print(f"{i+1:<11}{f"{gameDict[inDegreeSorted[i][0]].title} ({inDegreeSorted[i][1]})":<55}{f"{gameDict[betCentralitySorted[i][0]].title} ({commBetCent})":<65}{f"{gameDict[eigenCentralityInSorted[i][0]].title} ({commEigIn})":<70}{f"{gameDict[eigenCentralityOutSorted[i][0]].title} ({commEigOut})"}")
  
    return NodeAnalysis(
        totalDegSorted=totalDegSorted,
        inDegreeSorted=inDegreeSorted,
        outDegreeSorted=outDegreeSorted,
        betCentralitySorted=betCentralitySorted,
        eigenCentralityInSorted=eigenCentralityInSorted,
        eigenCentralityOutSorted=eigenCentralityOutSorted
    )

def getTagCommunityMap(games: List[GameDTO], tagsWithGameCount: List[TagWithGameCountDTO], discardBelowThreshold: float) -> TagCommunityMap:
    totalGames = len(games)
    communityTags: List[str] = []
    if tagsWithGameCount:
        for tag in tagsWithGameCount:
            if tag.game_count / totalGames < discardBelowThreshold:
                communityTags.append(tag.tag_name)
    
    communityMap: TagCommunityMap = {}

    for game in games:
        sortedTags = sorted(game.tags, key=lambda x: x.vote_count, reverse=True)
        for tag in sortedTags:
            if tag.tag_name in communityTags:
                if tag.tag_name in communityMap:
                    communityMap[tag.tag_name].append(game)
                else:
                    communityMap[tag.tag_name] = [game]
                break
    
    return communityMap

def getTagCommunityMap3(games: List[GameDTO], tagsWithGameCount: List[TagWithGameCountDTO], discardBelowThreshold: float) -> TagCommunityMap:
    totalGames = len(games)
    idMap = dict()
    for game in games:
        idMap[game.steam_id] = game
    
    communityTags: List[str] = []
    if tagsWithGameCount:
        for tag in tagsWithGameCount:
            if tag.game_count / totalGames < discardBelowThreshold:
                communityTags.append(tag.tag_name)
    
    communityMap: TagCommunityMap = {}
    for game in games:
        sortedTags = sorted(game.tags, key=lambda x: x.vote_count, reverse=True)
        sortedTags = [x for x in game.tags if x.tag_name in communityTags]
        tagOccurenceMap = dict()
        mltk = [idMap[x] for x in game.more_like_this if x in idMap.keys()]
        for tag in sortedTags:
            tagOccurenceMap[tag.tag_name] = 0
            if tag.tag_name in communityTags:
                for neighbour in mltk:
                    if tag.tag_name in [t.tag_name for t in neighbour.tags]:
                        tagOccurenceMap[tag.tag_name] +=1000000
        if len(sortedTags) == 0:
            toptag = "Slop"
        else:
            toptag = sorted(sortedTags,key= lambda x: tagOccurenceMap[x.tag_name]+x.vote_count/100,reverse=True)[0].tag_name
        if toptag in communityMap.keys():
            communityMap[toptag].append(game)
        else:
            communityMap[toptag] = [game]
    return communityMap

def gameAverageReviewSentiment(game:GameDTO):
    sentiments = [x.sentiment_score for x in game.review_sentiments]
    return sum(sentiments)/len(sentiments)
def toSentimentsBoxPlotData(games:List[GameDTO]):
    games2 = [game for game in games if len(game.review_sentiments) >0]
    titles = [game.title for game in games2]
    sentiments = [[review.sentiment_score for review in game.review_sentiments] for game in games2]
    return titles, sentiments
def gamesAverageReviewSentiment(games:List[GameDTO]):
    try:
        games2 = [game for game in games if len(game.review_sentiments) >0]
        total = sum([gameAverageReviewSentiment(game) for game in games2])
        a = len(games2)
        return total/a
    except:
        return -1
def toPartition(communities):
    return [set([game.steam_id for game in x]) for x in communities]
def gamesAverageShortDescriptionSentiment(games: List[GameDTO]):
    sentiments = [game.short_desc_sentiment for game in games if game.short_desc_sentiment > 0]
    if len(sentiments) == 0:
        return -1
    return sum(sentiments)/len(sentiments)
def gamesAverageLongDescriptionSentiment(games: List[GameDTO]):
    sentiments = [game.long_desc_sentiment for game in games if game.long_desc_sentiment > 0]
    if len(sentiments) == 0:
        return -1
    return sum(sentiments)/len(sentiments)
def gamesAveragePositivePercentage(games: List[GameDTO]):
    total = 0
    passed = 0
    for g in games:
        try:
            if g.total_pos_eng_revs_perc >=0:
                total += g.total_pos_eng_revs_perc
                passed +=1
        except:
            print()
    if passed==0:
        return -1
    return total/passed

def drawReleaseYearBarChart(games: List[GameDTO]):
    releaseYears = [game.release_year for game in games if game.release_year != 0]
    yearCounts = Counter(releaseYears)
    sortedYears = sorted(yearCounts.items())
    years, counts = zip(*sortedYears)

    plt.figure(figsize=[20,10])
    plt.bar(years, counts)
    plt.xticks(years)
    plt.xlabel("Release year")
    plt.ylabel("Amount of games")
    plt.show()

def generateCommunityInDegreeMatrix(communityMap:Dict[str,GameDTO]):
    reversecommunitymap2 = dict()
    for community in communityMap.keys():
        for game in communityMap[community]:
            reversecommunitymap2[game.steam_id]=community
    communitymatrix = dict()
    for community in communityMap.keys():
        for game in communityMap[community]:
            for mlt in game.more_like_this:
                if mlt not in reversecommunitymap2.keys():
                    continue
                pointedcommunity = reversecommunitymap2[mlt]
                if pointedcommunity not in communitymatrix.keys():
                    communitymatrix[pointedcommunity] = dict()
                if community not in communitymatrix[pointedcommunity].keys():
                    communitymatrix[pointedcommunity][community] =1
                else:
                    communitymatrix[pointedcommunity][community] += 1
    return communitymatrix
