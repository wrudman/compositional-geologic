"""Split crossed neighbors so both daughters still meet the target and the line."""
import json
from pathlib import Path
import numpy as np
import Graph
import Split
import GraphCheck
import FinalizeFaces
from load_native_graph_Dec04 import load
from taxonomy_geometry_20261112 import MapView, xy
from trial_native_transactions_Dec11 import transactions, snapshot, restore
from line_crossing_quality import assess_crossed_regions

def make_map(seed,n,tier,request,variant=0):
    # Native split operations also draw from the legacy NumPy generator.
    np.random.seed(seed)
    rng=np.random.default_rng(seed)
    graph=json.loads(Path(request['_source_graph']).read_text())
    m=load(graph)
    Split.vertices,Split.edges,Split.faces=m.vertices,m.edges,m.faces
    Graph.vertexNum=max(v.num for v in m.vertices)+1
    Graph.faceNum=max(f.num for f in m.faces)+1
    inp=request['_source_inputs']
    ids={v.num:v for v in m.vertices}
    a,b=(xy(ids[z]) for z in inp['source_edge'])
    target=next(f for f in m.faces if f.letter==inp['target_region'])
    trace=[dict(split_type='source_native_graph',source_graph=request['_source_graph'],source_item=request['_source_item_id'])]
    def view():
        FinalizeFaces.FinalizeFaces(Split.vertices,Split.edges,Split.faces)
        return MapView(Graph.Map(Split.vertices,Split.edges,Split.faces,(1,1)))
    def side(q):
        return (b[0]-a[0])*(q.y-a[1])-(b[1]-a[1])*(q.x-a[0])
    with transactions():
        while True:
            V=view()
            if len(V.fs)==n:break
            crossed=set(V.line(a,b)[0])
            neighbors=V.all_ns[target]
            options=[]
            for f in sorted(crossed & neighbors, key=lambda face: face.num):
                for e in f.edges:
                    if e.reverse.leftFace is not target:continue
                    for t in (.25,.5,.75):
                        p=Graph.Vector((1-t)*e.tail.p.x+t*e.head.p.x,(1-t)*e.tail.p.y+t*e.head.p.y)
                        for exit_edge in f.edges:
                            if exit_edge is e:continue
                            for u in (.25,.5,.75):
                                q=Graph.Vector((1-u)*exit_edge.tail.p.x+u*exit_edge.head.p.x,(1-u)*exit_edge.tail.p.y+u*exit_edge.head.p.y)
                                if side(p)*side(q)<-1e-10:options.append((f,e,p,exit_edge,q))
            rng.shuffle(options)
            previous=len(crossed)
            for f,e,p,exit_edge,q in options[:120]:
                saved=snapshot()
                if Split.SplitFaceEE(f,e,p,exit_edge,q):
                    updated=view()
                    cs=set(updated.line(a,b)[0])
                    if len(cs)==previous+1 and len(updated.all_ns[target])==len(neighbors)+1 and updated.all_ns[target]<=cs and assess_crossed_regions({z.letter:updated.points[z] for z in cs},a,b,1)['acceptable']:
                        trace.append(dict(split_type='EE',start=[p.x,p.y],end=[q.x,q.y]))
                        break
                restore(saved)
            else:raise ValueError('no_contact_preserving_crossed_split')
    m=V.m
    if not GraphCheck.GraphCheck(m.vertices,m.edges,m.faces):raise ValueError('native_split_failed_check')
    m.generation_trace=trace
    return m
