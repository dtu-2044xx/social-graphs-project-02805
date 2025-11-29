import networkx as nx
import matplotlib.pyplot as plt
from datamodel.dto import *
from datamodel.analysis import *
from typing import List, Set
import pandas as pd
import seaborn as sns
from collections import defaultdict

def createDiGraph(games: List[GameDTO]) -> nx.DiGraph:
    G = nx.DiGraph()
    for game in games:
        G.add_node(game.steam_id, title=game.title)

    for game in games:
        source = game.steam_id
        for target in game.more_like_this:
            if G.has_node(target):
                G.add_edge(source, target)
    
    return G

def drawDiGraph(G: nx.DiGraph, partitionSets: List[Set[int]] | None = None):
    inDegrees = dict(G.in_degree())
    NODE_SIZE_BASE = 100
    NODE_SIZE_SCALING = 200
    nodeSizes = [NODE_SIZE_BASE + inDegrees.get(node, 0) * NODE_SIZE_SCALING for node in G.nodes()]

    labels = {node: data["title"] for node, data in G.nodes(data=True)}

    plt.figure(figsize=[50,50])
    pos = nx.forceatlas2_layout(
        G,
        max_iter=500,
        scaling_ratio=2.0,
        gravity=1.0,
        strong_gravity=True,
        seed=7
    )

    if partitionSets:
        nodeToPartIdx = {}
        for i, part in enumerate(partitionSets):
            for node in part:
                nodeToPartIdx[node] = i
    cmap = plt.cm.get_cmap("viridis", len(partitionSets))

    nx.draw_networkx_nodes(G, pos, node_size=nodeSizes, node_color=[nodeToPartIdx[node] for node in G.nodes()], alpha=0.8, cmap=cmap)

    nx.draw_networkx_edges(G, pos, width=0.5, alpha=0.4, edge_color='gray', arrows=True, arrowsize=10)

    nx.draw_networkx_labels(G, pos, labels=labels, font_size=10, font_color='black')

    plt.title("Steam Games linkage", fontsize=24)
    plt.axis('off')
    plt.show()

def drawBackbone(G: nx.Graph | nx.DiGraph):
    lG = G
    if isinstance(G, nx.DiGraph):
        lG = G.to_undirected()

    
    edgeBC = nx.edge_betweenness_centrality(lG)
    minBC = min(edgeBC.values())
    maxBC = max(edgeBC.values())

    scaledWeights = {}
    if maxBC == minBC:
        for edge, bc in edgeBC.items():
            scaledWeights[edge] = 50
    else:
        for edge, bc in edgeBC.items():
            scaledValue = 1 + ((bc - minBC) / (maxBC - minBC)) * 99
            scaledWeights[edge] = scaledValue

    backboneG = lG.copy()
    nx.set_edge_attributes(backboneG, scaledWeights, "weight")
    threshold = 30
    backboneGF = nx.Graph()

    for u, v, data in backboneG.edges(data=True):
        if data["weight"] >= threshold:
            backboneGF.add_edge(u,v)

    pos = nx.forceatlas2_layout(
        backboneGF,
        max_iter=500,
        scaling_ratio=2.0,
        gravity=1.0,
        strong_gravity=True,
        seed=7
    )

    degress = dict(lG.degree())
    nodeSizes = [degress[n] * 5 for n in backboneGF.nodes()]
    labels = {node: backboneG.nodes[node]["title"] for node in backboneGF.nodes()}

    plt.figure(figsize=(15,15), dpi=200)
    nx.draw_networkx_nodes(
        backboneGF,
        pos,
        node_size=nodeSizes,
    )
    nx.draw_networkx_edges(
        backboneGF,
        pos,
        alpha=0.8
    )
    nx.draw_networkx_labels(
        backboneGF,
        pos,
        font_size=5,
        labels=labels
    )

    plt.axis("off")
    plt.title("Backbone network of Steam games\nNode size increases with degree")
    plt.show()

    print("Amount of nodes:", backboneGF.number_of_nodes())
    print("Amount of edges:", backboneGF.number_of_edges())

def drawLouvainHeatmap(GCC: nx.Graph, communityMap: TagCommunityMap, lvc):
    gameToLouvain = {}
    for i, communitySet in enumerate(lvc):
        communityName = f"Louvain_{i}"
        for steamID in communitySet:
            gameToLouvain[steamID] = communityName

    gameToTag = {}
    for tagName, gameList in communityMap.items():
        for game in gameList:
            gameToTag[game.steam_id] = tagName

    comparisonData = []
    for steamID in GCC.nodes():
        comparisonData.append({
            "steam_id": steamID,
            "louvain_community": gameToLouvain.get(steamID, "N/A"),
            "tag_community": gameToTag.get(steamID, "N/A")
        })
    dfComparison = pd.DataFrame(comparisonData)

    confusionMatrix = pd.crosstab(
        dfComparison["louvain_community"],
        dfComparison["tag_community"],
    )

    plt.figure(figsize=[50,50], dpi=300)
    sns.heatmap(confusionMatrix, annot=True, cmap="viridis", fmt="g")
    plt.show()

def drawTagCommunityBackbone(G: nx.DiGraph, lvc):
    lG = nx.Graph()
    gameToLouvain = {}
    for i, comm in enumerate(lvc):
        lG.add_node(i, size=len(comm))
        for steamID in comm:
            gameToLouvain[steamID] = i
    
    interCommEdges = defaultdict(int)
    for u, v in G.edges():
        uComm = gameToLouvain.get(u)
        vComm = gameToLouvain.get(v)

        if uComm is not None and vComm is not None and uComm != vComm:
            edgePair = tuple(sorted((uComm, vComm)))
            interCommEdges[edgePair] += 1
    
    for (comm1, comm2), weight in interCommEdges.items():
        lG.add_edge(comm1, comm2, weight=weight)
    
    plt.figure(figsize=[15,15])
    pos = nx.forceatlas2_layout(
        lG,
        max_iter=500,
        scaling_ratio=2.0,
        gravity=1.0,
        strong_gravity=True,
        seed=7
    )
    nodeSizes = [lG.nodes[node]["size"]*100 for node in lG.nodes()]
    edgeWeights = [lG.edges[edge]["weight"] for edge in lG.edges()]
    edgeWeightsScaled = [w * 0.1 for w in edgeWeights]
    commCount = lG.number_of_nodes()
    cmap = plt.colormaps["tab20"]
    nodeColors = [cmap(i) for i in range(commCount)]
    nodeLabels = {node: f"Louvain_{node}" for node in lG.nodes()}

    nx.draw_networkx_nodes(lG, pos, node_size=nodeSizes, node_color=nodeColors, alpha=0.9)
    nx.draw_networkx_edges(lG, pos, width=edgeWeightsScaled, alpha=0.5, edge_color="gray")
    nx.draw_networkx_labels(lG, pos, labels=nodeLabels, font_size=10, font_color="black")

    plt.axis("off")
    plt.show()

def drawTagCommunityBackbone(G: nx.DiGraph, communities: TagCommunityMap):
    lG = nx.Graph()
    gameToCommunity = {}
    for i, comm in communities.items():
        lG.add_node(i, size=len(comm))
        for game in comm:
            gameToCommunity[game.steam_id] = i
    
    interCommEdges = defaultdict(int)
    for u, v in G.edges():
        uComm = gameToCommunity.get(u)
        vComm = gameToCommunity.get(v)

        if uComm is not None and vComm is not None and uComm != vComm:
            edgePair = tuple(sorted((uComm, vComm)))
            interCommEdges[edgePair] += 1

    for (comm1, comm2), weight in interCommEdges.items():
        lG.add_edge(comm1, comm2, weight=weight)
    
    backboneG = lG.copy()
    edgesToRemove = [
        (u, v) for u, v, weight in backboneG.edges(data="weight")
        if weight < 15
    ]
    backboneG.remove_edges_from(edgesToRemove)
    isolatedNodes = list(nx.isolates(backboneG))
    backboneG.remove_nodes_from(isolatedNodes)

    plt.figure(figsize=[15,15])
    pos = nx.forceatlas2_layout(
        backboneG,
        max_iter=500,
        scaling_ratio=2.0,
        gravity=1.0,
        strong_gravity=True,
        seed=7
    )
    
    commDegress = dict(backboneG.degree(weight="weight"))
    nodeSizes = [commDegress.get(node, 0) * 10 for node in backboneG.nodes()]
    commSizes = [backboneG.nodes[node]["size"] for node in backboneG.nodes()]
    edgeWeights = [backboneG.edges[edge]["weight"] for edge in backboneG.edges()]
    edgeWeightsScaled = [w * 0.2 for w in edgeWeights]
    nodeLabels = {node:f"{node}" for node in backboneG.nodes()}

    drawnNodes = nx.draw_networkx_nodes(backboneG, pos, node_size=nodeSizes, node_color=commSizes, cmap=plt.cm.tab20, alpha=0.9)
    nx.draw_networkx_edges(backboneG, pos, width=edgeWeightsScaled, alpha=0.5, edge_color="gray")
    nx.draw_networkx_labels(backboneG, pos, labels=nodeLabels, font_size=7, font_color="black")

    cbar = plt.colorbar(drawnNodes)
    cbar.set_label("Number of games in community")

    plt.axis("off")
    plt.show()