import networkx as nx
from datamodel.analysis import *
from datamodel.dto import *

def nodeAnalysis(GCC: nx.Graph, printTop10: bool = False) -> NodeAnalysis:
    totalDegSorted = sorted(GCC.degree(), reverse=True, key=lambda x: x[1])
    inDegreeSorted = sorted(GCC.in_degree,reverse=True,key=lambda x: x[1])
    outDegreeSorted = sorted(GCC.out_degree,reverse=True,key=lambda x: x[1])
    betCentrality = nx.betweenness_centrality(GCC, normalized=True)
    betCentralitySorted = sorted(betCentrality.items(), key=lambda x: x[1], reverse=True)
    eigenCentrality = nx.eigenvector_centrality(GCC, max_iter=1000, tol=1e-6)
    eigenCentralityInSorted = sorted(eigenCentrality.items(), key=lambda x: x[1], reverse=True)
    eigenCentralityOut = nx.eigenvector_centrality(GCC.reverse(), max_iter=1000, tol=1e-6)
    eigenCentralityOutSorted = sorted(eigenCentralityOut.items(), key=lambda x: x[1], reverse=True)

    if printTop10:
        print(f"{"Top 10 for":<11}{"Total-degree":<55}{"In-degree":<55}{"Out-degree":<55}{"Node-Bet-central":<55}{"Eigen-in":<55}{"Eigen-out":<55}")
        for i in range(10):
            print(f"{i+1:<11}{f"{GCC.nodes[totalDegSorted[i][0]].get("title")} ({totalDegSorted[i][1]})":<55}{f"{GCC.nodes[inDegreeSorted[i][0]].get("title")} ({inDegreeSorted[i][1]})":<55}{f"{GCC.nodes[outDegreeSorted[i][0]].get("title")} ({outDegreeSorted[i][1]})":<55}{GCC.nodes[betCentralitySorted[i][0]].get("title"):<55}{GCC.nodes[eigenCentralityInSorted[i][0]].get("title"):<55}{GCC.nodes[eigenCentralityOutSorted[i][0]].get("title")}")
  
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

