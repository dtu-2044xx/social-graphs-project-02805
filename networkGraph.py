import networkx as nx
import matplotlib.pyplot as plt
from datamodel.dto import *
from typing import List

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

def drawDiGraph(G: nx.DiGraph):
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

    nx.draw_networkx_nodes(G, pos, node_size=nodeSizes, node_color='skyblue', alpha=0.8)

    nx.draw_networkx_edges(G, pos, width=0.5, alpha=0.4, edge_color='gray', arrows=True, arrowsize=10)

    nx.draw_networkx_labels(G, pos, labels=labels, font_size=10, font_color='black')

    plt.title("Steam Games linkage", fontsize=24)
    plt.axis('off')
    plt.show()