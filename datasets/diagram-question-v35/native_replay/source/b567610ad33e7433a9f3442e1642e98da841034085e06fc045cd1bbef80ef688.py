"""Increase interior crossings while retaining the source edge and its point contacts."""
import numpy as np
import Graph,Split,BuildRandomMap as B,FinalizeFaces,GraphCheck
from taxonomy_geometry_20261112 import MapView,xy
from taxonomy_identification_20261112 import TextIdentifiers
from load_native_graph_Dec04 import load
import json
from pathlib import Path
from trial_native_transactions_Dec11 import transactions,snapshot,restore,validate_active
from line_crossing_quality import assess_crossed_regions

def make_map(seed,n,tier,request,variant=0):
    # BuildRandomMap split operations draw from the legacy NumPy generator.
    np.random.seed(seed)
    rng=np.random.default_rng(seed)
    graph=json.loads(Path(request['_source_graph']).read_text())
    m=load(graph)
    Split.vertices,Split.edges,Split.faces=m.vertices,m.edges,m.faces
    Graph.vertexNum=max(v.num for v in m.vertices)+1
    Graph.faceNum=max(f.num for f in m.faces)+1
    original_n=sum(f.bounded for f in m.faces)
    trace=[dict(split_type='source_native_graph',source_graph=request['_source_graph'])]
    V=MapView(m);ids=TextIdentifiers(V)
    source=[]
    for f in V.fs:
        if len(V.point_ns[f])!=request['feature_level']:continue
        for e in V.edges[f]:
            if not all(0<v.p.x<1 and 0<v.p.y<1 for v in (e['a'],e['b'])):continue
            a,b=xy(e['a']),xy(e['b']);cs=set(V.line(a,b)[0]);count=len(cs)
            if request['property_level']-(n-original_n)<=count<=request['property_level'] and len(cs&V.point_ns[f])==request['_preserved_count'] and ids.edge(f,e):
                source.append((count,f,a,b))
    if not source:raise ValueError('no_reachable_source')
    _,target,a,b=max(source,key=lambda z:z[0])
    def view():
        FinalizeFaces.FinalizeFaces(Split.vertices,Split.edges,Split.faces)
        return MapView(Graph.Map(Split.vertices,Split.edges,Split.faces,(1,1)))
    with transactions():
        while len(V.fs)<n:
            cs=set(V.line(a,b)[0]); grow=len(cs)<request['property_level']
            options=[f for f in V.fs if f!=target and (not grow or f in cs and f not in V.point_ns[target])]
            success=False
            for i in range(110):
                if not options:break
                face=options[int(rng.integers(len(options)))];saved=snapshot()
                operation=B.RandomlySplitVE if i%3 else B.RandomlySplitEE
                if tier=='complex' and i%4:
                    operation=B.RandomlySplitEEPath if i%2 else B.RandomlySplitVEPath
                if operation(face) and validate_active():
                    updated=view(); crossed=set(updated.line(a,b)[0]);point=updated.point_ns[target]
                    iv=sum(1e-8<v.p.x<1-1e-8 and 1e-8<v.p.y<1-1e-8 for v in updated.m.vertices)
                    remaining=n-len(updated.fs)
                    tier_ok=tier!='complex' or iv<=int(2.5*n+1) and iv+6*remaining>=2.5*n-1
                    if tier_ok and len(point)==request['feature_level'] and len(crossed)==len(cs)+int(grow) and len(crossed&point)==request['_preserved_count'] and assess_crossed_regions({z.letter:updated.points[z] for z in crossed},a,b,1)['acceptable']:
                        V=updated;trace.append(dict(split_type=operation.__name__,preserved_source_line=[a,b]));success=True;break
                restore(saved)
            if not success:raise ValueError('no_crossing_preserving_cut')
    V.m.generation_trace=trace
    return V.m
