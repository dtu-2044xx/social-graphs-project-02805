import networkx as nx
import matplotlib.pyplot as plt
from datamodel.dto import *
from dataAnalysis import *
from typing import List, Set
import pandas as pd
import seaborn as sns
from collections import defaultdict
from pydantic import BaseModel
import plotly.graph_objects as go
import matplotlib.colors as mcol

class GraphDrawOptions(BaseModel):
    nodeSizes: bool
    nodeColors: bool
    nodeLabels: bool
    edges: bool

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

def drawDiGraph(G: nx.DiGraph, options: GraphDrawOptions, sameColorNodes: List[int] | None = None):
    inDegrees = dict(G.in_degree())
    NODE_SIZE_BASE = 100
    NODE_SIZE_SCALING = 100
    nodeSizes = [NODE_SIZE_BASE + (inDegrees.get(node, 0) if options.nodeSizes else 1) * NODE_SIZE_SCALING for node in G.nodes()]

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

    nodes = list(G.nodes())
    cmap = plt.cm.viridis
    norm = plt.Normalize(vmin=0, vmax=len(nodes)-1)
    nodesColors = [
        "salmon" if node in sameColorNodes else cmap(norm(idx))
        for idx, node in enumerate(nodes)
    ]

    nx.draw_networkx_nodes(G, pos, 
        node_size=nodeSizes,
        node_color=nodesColors if options.nodeColors else None, 
        alpha=0.8
    )

    if options.edges:
        nx.draw_networkx_edges(G, pos, width=0.5, alpha=0.4, edge_color='gray', arrows=True, arrowsize=10)

    if options.nodeLabels:
        nx.draw_networkx_labels(G, pos, labels=labels, font_size=10, font_color='black')

    plt.axis('off')
    plt.savefig("./figures/full-graph.pdf", format="pdf", bbox_inches="tight")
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

def communitySankeyFlow(gcc: nx.Graph, communityMap1: CommunityMap, communityMap2: CommunityMap, printConfusionMatrix: bool = False):
    gameToTag1 = {}
    for tagName, gameList in communityMap1.items():
        for game in gameList:
            gameToTag1[game.steam_id] = tagName
    
    gameToTag2 = {}
    for tagName, gameList in communityMap2.items():
        for game in gameList:
            gameToTag2[game.steam_id] = tagName

    comparisonData = []
    for steamID in gcc.nodes():
        comparisonData.append({
            "steam_id": steamID,
            "community1": gameToTag1.get(steamID, "N/A"),
            "community2": gameToTag2.get(steamID, "N/A"),
        })
    dfComparison = pd.DataFrame(comparisonData)

    confusionMatrix = pd.crosstab(
        dfComparison["community1"],
        dfComparison["community2"],
    )
    top10 = confusionMatrix.stack().sort_values(ascending=False).head(25)
    comm1Sizes = dfComparison["community1"].value_counts()
    comm2Sizes = dfComparison["community2"].value_counts()
    result = top10.reset_index()
    result.columns = ["community1", "community2", "overlap"]
    result["size_community1"] = result["community1"].map(comm1Sizes)
    result["size_community2"] = result["community2"].map(comm2Sizes)
    if printConfusionMatrix:
        print(result)

    labels1 = list(confusionMatrix.index)
    labels2 = list(confusionMatrix.columns)
    labels = labels1 + labels2
    sources = []
    targets = []
    values = []
    for comm1 in confusionMatrix.index:
        for comm2 in confusionMatrix.columns:
            val = confusionMatrix.loc[comm1, comm2]
            if val > 0:
                sources.append(labels.index(comm1))
                targets.append(len(labels1) + labels2.index(comm2))
                values.append(val)
    
    fig = go.Figure(data=[go.Sankey(
        node=dict(
            pad=15,
            thickness=20,
            line=dict(color="black", width=0.5),
            label=labels
        ),
        link = dict(
            source=sources,
            target=targets,
            value=values
        )
    )])
    fig.update_layout(
        title_text="Community overlap",
        font_size=12,
        width=1000,
        height=3000,
    )
    fig.show()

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

def drawTagCommunityBackbone(G: nx.DiGraph, communities: CommunityMap, weightThreshold: int):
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
        if weight < weightThreshold
    ]
    backboneG.remove_edges_from(edgesToRemove)
    isolatedNodes = list(nx.isolates(backboneG))
    backboneG.remove_nodes_from(isolatedNodes)

    plt.figure(figsize=[15,15])
    pos = nx.forceatlas2_layout(
        backboneG,
        max_iter=500,
        scaling_ratio=2.0,
        gravity=5,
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
    plt.savefig("./figures/community-backbone.pdf", format="pdf", bbox_inches="tight")
    plt.show()