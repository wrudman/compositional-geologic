"""Trim one point neighbor with a seeded vertex-to-edge split."""
import json
from pathlib import Path
import numpy as np
import BuildRandomMap as B
import Graph,Split,FinalizeFaces
from load_native_graph_Dec04 import load
from trial_native_transactions_Dec11 import transactions

def make_map(seed,n,tier,request):
    np.random.seed(seed)
    graph=json.loads(Path(request['_source_graph']).read_text())
    m=load(graph)
    Split.vertices,Split.edges,Split.faces=m.vertices,m.edges,m.faces
    Graph.vertexNum=max(v.num for v in m.vertices)+1
    Graph.faceNum=max(f.num for f in m.faces)+1
    face=next(f for f in m.faces if f.bounded and f.letter==request['_cut_owner'])
    vertex=next(v for v in face.vertices if v.num==request['_cut_vertex'])
    edge=next(e for e in face.edges if [e.tail.num,e.head.num]==request['_cut_edge'])
    t=np.random.default_rng(seed).uniform(.18,.82)
    a,b=edge.tail.p,edge.head.p
    pt=Graph.Vector((1-t)*a.x+t*b.x,(1-t)*a.y+t*b.y)
    with transactions():
        if not Split.SplitFaceVE(face,vertex,edge,pt):raise ValueError("Rejected point-neighbor trim")
    FinalizeFaces.FinalizeFaces(Split.vertices,Split.edges,Split.faces)
    result=Graph.Map(Split.vertices,Split.edges,Split.faces,(1,1))
    result.generation_trace=[dict(split_type="VE",vertex=vertex.num,fraction=t)]
    return result
