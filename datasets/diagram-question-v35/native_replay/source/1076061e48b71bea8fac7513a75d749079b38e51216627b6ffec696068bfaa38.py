"""Rotate a certified extremal union and split background faces at fixed workload."""
import json,math
from pathlib import Path
import numpy as np
import Graph,Split,GraphCheck,FinalizeFaces
from load_native_graph_Dec04 import load
from trial_native_transactions_Dec11 import transactions,snapshot,restore,guarded
from contact_background_proposals_Dec11 import split_background

def make_map(seed,n,tier,request,variant=0):
    rng=np.random.default_rng(seed)
    np.random.seed(seed)
    graph=json.loads(Path(request['_source_graph']).read_text())
    order=['rightmost','topmost','leftmost','bottommost']
    rotations=(order.index(json.loads(request['_target_category'])[1])-order.index(request['_source_inputs']['extremum']))%4
    for vertex in graph['vertices']:
        for i in range(rotations):vertex['x'],vertex['y']=1-vertex['y'],vertex['x']
    m=load(graph)
    Split.vertices,Split.edges,Split.faces=m.vertices,m.edges,m.faces
    Graph.vertexNum=max(v.num for v in m.vertices)+1
    Graph.faceNum=max(f.num for f in m.faces)+1
    targets=[f for f in m.faces if f.letter in request['_source_inputs']['source_regions']]
    trace=[dict(split_type='source_native_graph',source_graph=request['_source_graph'],quarter_turns=rotations)]
    def iv():return sum(1e-8<v.p.x<1-1e-8 and 1e-8<v.p.y<1-1e-8 for v in Split.vertices)
    with transactions():
        while (remaining:=n-len([f for f in Split.faces if f.bounded]))>0:
            choices=sorted([f for f in Split.faces if f.bounded and f not in targets],key=lambda f:-f.area)
            for attempt in range(100):
                face=choices[int(rng.integers(min(5,len(choices))))]
                saved=snapshot()
                count=max(0,min(5,round((2.5*n-iv())/remaining)-int(rng.integers(0,3)))) if tier=='complex' else 0
                if guarded(lambda f,path=False:split_background(f,path=bool(count),bends=count),face,bool(count)) and (tier!='complex' or (iv()<=2.5*n+1 and (remaining>1 or iv()>=2.5*n-1))):
                    trace.append(dict(split_type='background_split',bends=count))
                    break
                restore(saved)
            else:raise ValueError('no_eligible_background_split')
        FinalizeFaces.FinalizeFaces(Split.vertices,Split.edges,Split.faces)
    m=Graph.Map(Split.vertices,Split.edges,Split.faces,(1,1))
    if not GraphCheck.GraphCheck(m.vertices,m.edges,m.faces):raise ValueError('native_graph_check')
    m.generation_trace=trace
    m.source_union=targets
    return m
