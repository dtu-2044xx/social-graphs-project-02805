from typing import List, Tuple, Dict
from pydantic import BaseModel
from datamodel.dto import *

class NodeAnalysis(BaseModel):
    # Tuple with graph name (steam id) and count
    totalDegSorted: List[Tuple[int, int]]
    inDegreeSorted: List[Tuple[int, int]]
    outDegreeSorted: List[Tuple[int, int]]
    betCentralitySorted: List[Tuple[int, float]]
    eigenCentralityInSorted: List[Tuple[int, float]]
    eigenCentralityOutSorted: List[Tuple[int, float]]

TagCommunityMap = Dict[str, List[GameDTO]]