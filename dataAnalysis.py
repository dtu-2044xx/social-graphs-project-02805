import networkx as nx
from datamodel.dto import *
from typing import Dict, List, Set, Tuple
from collections import Counter
import matplotlib.pyplot as plt
import powerlaw
import seaborn as sns
import numpy as np
from pydantic import BaseModel

class NodeAnalysis(BaseModel):
    # Tuple with node name (steam id) and count
    totalDegSorted: List[Tuple[int, int]]
    inDegreeSorted: List[Tuple[int, int]]
    outDegreeSorted: List[Tuple[int, int]]
    betCentralitySorted: List[Tuple[int, float]]
    eigenCentralityInSorted: List[Tuple[int, float]]
    eigenCentralityOutSorted: List[Tuple[int, float]]

CommunityMap = Dict[str, List[GameDTO]]

class CommunityData(BaseModel):
    communityMap: CommunityMap
    nodeAnalysis: NodeAnalysis
    steamIDPartitions: List[Set[int]]
    modularityScore: float

    def __init__(self, communityMap: CommunityMap, gcc: nx.Graph, steamIDToGame: Dict[int, GameDTO]):
        na = nodeAnalysis(gcc, steamIDToGame, communityMap)
        steamIDPartitions = [set([game.steam_id for game in games if game.steam_id in list(gcc.nodes())]) for games in communityMap.values()]
        modularityScore = nx.algorithms.community.modularity(gcc, steamIDPartitions)
        super().__init__(
            communityMap=communityMap,
            nodeAnalysis=NodeAnalysis(
                totalDegSorted=na.totalDegSorted,
                inDegreeSorted=na.inDegreeSorted,
                outDegreeSorted=na.outDegreeSorted,
                betCentralitySorted=na.betCentralitySorted,
                eigenCentralityInSorted=na.eigenCentralityInSorted,
                eigenCentralityOutSorted=na.eigenCentralityOutSorted
            ),
            steamIDPartitions=steamIDPartitions,
            modularityScore=modularityScore,
        )

def nodeAnalysis(GCC: nx.Graph, gameDict: Dict[int, GameDTO], communityMap: CommunityMap, printTopX: int = 0) -> NodeAnalysis:
    totalDegSorted = sorted(GCC.degree(), reverse=True, key=lambda x: x[1])
    inDegreeSorted = sorted(GCC.in_degree,reverse=True,key=lambda x: x[1])
    outDegreeSorted = sorted(GCC.out_degree,reverse=True,key=lambda x: x[1])
    betCentrality = nx.betweenness_centrality(GCC, normalized=True)
    betCentralitySorted = sorted(betCentrality.items(), key=lambda x: x[1], reverse=True)
    eigenCentrality = nx.eigenvector_centrality(GCC, max_iter=2000, tol=1e-6)
    eigenCentralityInSorted = sorted(eigenCentrality.items(), key=lambda x: x[1], reverse=True)
    eigenCentralityOut = nx.eigenvector_centrality(GCC.reverse(), max_iter=2000, tol=1e-6)
    eigenCentralityOutSorted = sorted(eigenCentralityOut.items(), key=lambda x: x[1], reverse=True)

    if printTopX > 0:
        print(f"{f"Top {printTopX} for":<11}{"In-degree":<55}{"Node-Bet-central":<65}{"Eigen-in":<70}{"Eigen-out"}")
        for i in range(printTopX):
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

def getTagCommunityMap(games: List[GameDTO], tagsWithGameCount: List[TagWithGameCountDTO], discardAboveThreshold: float) -> CommunityMap:
    totalGames = len(games)
    communityTags: List[str] = []
    if tagsWithGameCount:
        for tag in tagsWithGameCount:
            if tag.game_count / totalGames < discardAboveThreshold:
                communityTags.append(tag.tag_name)
    
    communityMap: CommunityMap = {}

    for game in games:
        sortedTags = sorted(game.tags, key=lambda x: x.vote_count, reverse=True)
        sortedTags = [tag for tag in sortedTags if tag.tag_name in communityTags]
        
        if len(sortedTags) == 0:
            if "No community" in communityMap:
                communityMap["No community"].append(game)
            else:
                communityMap["No community"] = [game]
            continue

        for tag in sortedTags:
            if tag.tag_name in communityTags:
                if tag.tag_name in communityMap:
                    communityMap[tag.tag_name].append(game)
                else:
                    communityMap[tag.tag_name] = [game]
                break

    return communityMap

def getTagCommunityMap3(games: List[GameDTO], tagsWithGameCount: List[TagWithGameCountDTO], discardAboveThreshold: float) -> CommunityMap:
    totalGames = len(games)
    idMap = dict()
    for game in games:
        idMap[game.steam_id] = game
    
    communityTags: List[str] = []
    if tagsWithGameCount:
        for tag in tagsWithGameCount:
            if tag.game_count / totalGames < discardAboveThreshold:
                communityTags.append(tag.tag_name)
    
    communityMap: CommunityMap = {}
    for game in games:
        sortedTags = sorted(game.tags, key=lambda x: x.vote_count, reverse=True)
        sortedTags = [x for x in sortedTags if x.tag_name in communityTags]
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
    releaseYears = [game.release_year for game in games if game.release_year not in range(0,3)]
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

def getLouvainCommunities(gcc: nx.Graph, games: List[GameDTO]) -> CommunityMap:
    lvcMap: CommunityMap = {}
    lvc: List[Set[int]] = nx.community.louvain_communities(gcc, seed=7)
    for i, gameIDs in enumerate(lvc):
        louvainGameDTOs: List[GameDTO] = []
        for gameID in gameIDs:
            louvainGameDTOs.append(
                next(game for game in games if game.steam_id == gameID)
            )
        lvcMap[f"louvain_{i}"] = list(louvainGameDTOs)
    return lvcMap

def powerlawFitForArrayOfInts(numbers: List[int]):
    fit = powerlaw.Fit(numbers, discrete=True)
    print(f"Alpha (Gamma): {fit.alpha}")

    #plt.figure(figsize=[15,15])
    #sns.histplot(numbers, bins=range(max(numbers)+2), color="skyblue", edgecolor="black")
    #plt.title("In-degree distribution of GCC")
    #plt.xlabel("In-degree")
    #plt.ylabel("Frequency")

    degreeCounts = {}
    for degree in numbers:
        degreeCounts[degree] = degreeCounts.get(degree, 0) + 1

    x = list(degreeCounts.keys())
    y = list(degreeCounts.values())

    #plt.figure(figsize=[15,15])
    #sns.scatterplot(x=x, y=y, s=60, color="skyblue", edgecolor="black")
    #plt.xscale("log")
    #plt.yscale("log")
    #plt.title("Count of In-degrees from GCC")
    #plt.xlabel("In-degree")
    #plt.ylabel("Frequency")

    values, counts = np.unique(numbers, return_counts=True)
    ccdf = np.cumsum(counts[::-1])[::-1] / sum(counts)
    plt.figure(figsize=[15,15])
    plt.loglog(values, ccdf, marker="o", linestyle="none")
    plt.xlabel("In-degree k")
    plt.ylabel("P(K >= k)")
    plt.title("CCDF of in-degree distribution")
    plt.savefig("./figures/ccdf-gcc.pdf", format="pdf", bbox_inches="tight")
    plt.show()

def gammaForCommunities(gcc: nx.Graph, communityMap: CommunityMap, steamIDToGame: dict[int, GameDTO], plotHist: bool = False) -> Dict[str, float]:
    alphaGammas: Dict[str, float] = {}
    for tagComm, gameList in communityMap.items():
        GComm = gcc.subgraph([game.steam_id for game in gameList])
        nodeAna = nodeAnalysis(GComm, steamIDToGame, communityMap, 0)
        inDegrees = [inDegree for _, inDegree in nodeAna.inDegreeSorted]
        if len(np.unique(inDegrees)) >= 3:
            fit = powerlaw.Fit(inDegrees, discrete=True, verbose=False)
            alphaGammas[tagComm] = fit.alpha
    
    if plotHist:
        plt.figure(figsize=[15,15])
        plt.hist(alphaGammas.values(), bins=range(0,15), rwidth=0.9)
        plt.xticks(range(0,15))
        plt.xlabel("\u03B3") # Unicode for little gamma
        plt.ylabel("Frequency across community subgraphs")
        plt.savefig("./figures/gamma-distribution.pdf", format="pdf", bbox_inches="tight")
        plt.show()  
    
    return alphaGammas

def gammaValuesAndSizeRelationPlot(gammaData: Dict[str, float], community: CommunityMap, printGammaPerComm: bool = False):
    x = []
    y = []
    for comm, gamma in dict(sorted(gammaData.items(), key=lambda x: x[1])).items():
        x.append(len(community.communityMap[comm]))
        y.append(gamma)
        if printGammaPerComm:
            print(f"{comm} of size {len(community.communityMap[comm])} has gamma = {gamma}")
    plt.figure()
    plt.scatter(x,y)
    plt.xlabel("Community size")
    plt.ylabel("Alpha (Gamma) value")
    plt.show()

def getThresholdForHighestModularity(gcc: nx.Graph, games: List[GameDTO], tagsWithGameCount: List[TagWithGameCountDTO], communityApproach: int, showPlot: bool, plotTitle: str = None) -> float:
    thresholds = np.arange(0.000, 1.000, 0.01)
    if communityApproach == 1:
        modularities = [nx.community.modularity(gcc,toPartition(list(getTagCommunityMap(games,tagsWithGameCount,x).values()))) for x in thresholds]
    else:
        modularities = [nx.community.modularity(gcc,toPartition(list(getTagCommunityMap3(games,tagsWithGameCount,x).values()))) for x in thresholds]
    thresholdForHighestModularity = thresholds[modularities.index(max(modularities))]
    if showPlot:
        plt.title(plotTitle)
        plt.xlabel("Threshold")
        plt.ylabel("Modularity")
        plt.plot(thresholds,modularities)
        plt.show()
    return thresholdForHighestModularity

def plotReviewSentimentOverPosPerc(games: List[GameDTO]):
    score = []
    reviewsentiment = []
    for g in games:
        if len(g.review_sentiments) == 0 or g.total_pos_eng_revs_perc == -1:
            continue
        score.append(g.total_pos_eng_revs_perc)
        avg = 0
        for review in g.review_sentiments:
            avg+= review.sentiment_score
        avg = avg/len(g.review_sentiments)
        reviewsentiment.append(avg)
    plt.xlabel("Positive review percent")
    plt.ylabel("Avg review sentiment")
    plt.title("Review sentiment over game english review score")
    plt.scatter(score,reviewsentiment)
    plt.savefig("./figures/sentiment-scatter.pdf", format="pdf", bbox_inches="tight")
    plt.show()

def plotSentimentOverComm(communityMap: CommunityMap, mode: int, plotTitle: str):
    coms = list(communityMap.keys())
    if mode == 0:
        sentiment = [gamesAverageShortDescriptionSentiment(communityMap[community]) for community in coms ]

    elif mode == 1:
        sentiment = [gamesAverageLongDescriptionSentiment(communityMap[community]) for community in coms ]
    else:
        sentiment = [gamesAverageReviewSentiment(communityMap[community]) for community in coms ]
    plt.figure(figsize=[40,15],dpi=100)
    plt.title(plotTitle)
    plt.ylim(4, 7.5)
    plt.ylabel("Sentiment")
    plt.xticks(rotation=90)
    plt.bar([x for y, x in sorted(zip(sentiment, coms)) if y>0],[y for y in sorted(sentiment) if y>0])
    plt.show()