"""Grow a stored parent diagram by seeded native cuts."""
from pathlib import Path
import json
import numpy as np
import BuildRandomMap as B
import Graph, Split, FinalizeFaces
from load_native_graph_Dec04 import load
from trial_native_transactions_Dec11 import transactions, guarded
from contact_background_proposals_Dec11 import split_background

def make_map(seed,n,tier,request):
    parent=json.loads(Path(request['_source_graph']).read_text())
    warp=np.random.default_rng(seed).uniform(.68,1.45,2)
    for vertex in parent['vertices']:
        for axis, exponent in zip(('x','y'),warp):
            t=vertex[axis]
            vertex[axis]=t**exponent/(t**exponent+(1-t)**exponent)
    m=load(parent)
    Split.vertices,Split.edges,Split.faces=m.vertices,m.edges,m.faces
    Graph.vertexNum=max(v.num for v in m.vertices)+1
    Graph.faceNum=max(f.num for f in m.faces)+1
    np.random.seed(seed)
    rng=np.random.default_rng(seed)
    B.generation_trace=[dict(split_type="source_native_graph",source_graph=request['_source_graph'])]
    with transactions():
        while sum(f.bounded for f in Split.faces)<n:
            faces=sorted((f for f in Split.faces if f.bounded and f.area>.018),key=lambda f:f.num)
            for attempt in range(80):
                f=faces[int(rng.integers(len(faces)))]
                mode=int(rng.integers(3))
                def proposal(face,path):
                    if mode==0:return B.RandomlySplitVE(face)
                    return split_background(face,path=mode==2,bends=1)
                if guarded(proposal,f,False):break
            else:raise ValueError("No valid parent split")
    FinalizeFaces.FinalizeFaces(Split.vertices,Split.edges,Split.faces)
    m=Graph.Map(Split.vertices,Split.edges,Split.faces,(1,1))
    m.generation_trace=list(B.generation_trace)
    return m
