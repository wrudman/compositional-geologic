"""Add single-point neighbors to a validated line construction using native cuts."""
import json
from pathlib import Path
import numpy as np
import BuildRandomMap as B
import Graph, Split, GraphCheck, FinalizeFaces
from taxonomy_geometry_20261112 import MapView,xy
from load_native_graph_Dec04 import load
from trial_native_transactions_Dec11 import transactions,snapshot,restore,validate_active
from line_crossing_quality import assess_crossed_regions

def make_map(seed,n,tier,request,variant=0):
    rng=np.random.default_rng(seed)
    graph=json.loads(Path(request['_source_graph']).read_text())
    m=load(graph)
    Split.vertices,Split.edges,Split.faces=m.vertices,m.edges,m.faces
    Graph.vertexNum=max(v.num for v in m.vertices)+1
    Graph.faceNum=max(f.num for f in m.faces)+1
    v=MapView(m)
    target=v.by[request['_source_inputs']['target_region']]
    by_id={z.num:z for z in m.vertices}
    a,b=[xy(by_id[i]) for i in request['_source_inputs']['source_edge']]
    trace=[dict(split_type='source_native_graph',source_graph=request['_source_graph'])]
    def search(view):
        ns=view.point_ns[target]
        if len(view.fs)==n:
            return view if len(ns)==request['feature_level'] else None
        options=[]
        for face in view.all_ns[target]:
            for start in set(view.bound[target]) & set(view.bound[face]):
                for edge in face.edges:
                    if start in (edge.head,edge.tail):continue
                    for t in (.35,.5,.65):
                        p=Graph.Vector(edge.tail.p.x*(1-t)+edge.head.p.x*t,edge.tail.p.y*(1-t)+edge.head.p.y*t)
                        options.append((face,start,edge,p))
        rng.shuffle(options)
        for face,start,edge,p in options:
            saved=snapshot()
            if Split.SplitFaceVE(face,start,edge,p) and validate_active():
                FinalizeFaces.FinalizeFaces(Split.vertices,Split.edges,Split.faces)
                mv=Graph.Map(Split.vertices,Split.edges,Split.faces,(1,1))
                if GraphCheck.GraphCheck(mv.vertices,mv.edges,mv.faces):
                    u=MapView(mv)
                    crossed=set(u.line(a,b)[0])
                    if len(u.point_ns[target])==len(ns)+1 and len(crossed)==6 and len(crossed & u.point_ns[target])==3 and assess_crossed_regions({z.letter:u.points[z] for z in crossed},a,b,1)['acceptable']:
                        trace.append(dict(split_type='VE',start=xy(start),end=(p.x,p.y)))
                        result=search(u)
                        if result is not None:return result
                        trace.pop()
            restore(saved)
        return None
    with transactions():
        result=search(v)
    if result is None:raise ValueError('no_native_contact_expansion')
    result.m.generation_trace=trace
    return result.m
