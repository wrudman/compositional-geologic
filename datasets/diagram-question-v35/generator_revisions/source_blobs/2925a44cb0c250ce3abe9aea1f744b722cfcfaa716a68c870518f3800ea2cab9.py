"""Increase interior crossings while retaining the source edge and its point contacts."""
import numpy as np
import Graph,Split,BuildRandomMap as B,FinalizeFaces,GraphCheck
from taxonomy_geometry_20261112 import MapView,xy
from taxonomy_identification_20261112 import TextIdentifiers
from constructive_extremal_point_fans_Dec14 import make_map as initial
from trial_native_transactions_Dec11 import transactions,snapshot,restore,validate_active
from line_crossing_quality import assess_crossed_regions

def make_map(seed,n,tier,request,variant=0):
    rng=np.random.default_rng(seed)
    m=initial(seed,6,'simple',request)
    trace=list(m.generation_trace)
    V=MapView(m);ids=TextIdentifiers(V)
    source=[]
    for f in V.fs:
        if len(V.point_ns[f])!=4:continue
        for e in V.edges[f]:
            if not all(0<v.p.x<1 and 0<v.p.y<1 for v in (e['a'],e['b'])):continue
            a,b=xy(e['a']),xy(e['b']);cs=set(V.line(a,b)[0]);count=len(cs)
            if 6-(n-6)<=count<=6 and len(cs&V.point_ns[f])<=3 and ids.edge(f,e):
                source.append((count,f,a,b))
    if not source:raise ValueError('no_reachable_source')
    _,target,a,b=max(source,key=lambda z:z[0])
    def view():
        FinalizeFaces.FinalizeFaces(Split.vertices,Split.edges,Split.faces)
        return MapView(Graph.Map(Split.vertices,Split.edges,Split.faces,(1,1)))
    with transactions():
        while len(V.fs)<n:
            cs=set(V.line(a,b)[0]); grow=len(cs)<6
            options=[f for f in V.fs if f!=target and (not grow or f in cs)]
            success=False
            for i in range(110):
                if not options:break
                face=options[int(rng.integers(len(options)))];saved=snapshot()
                operation=B.RandomlySplitVE if i%3 else B.RandomlySplitEE
                if operation(face) and validate_active():
                    updated=view(); crossed=set(updated.line(a,b)[0]);point=updated.point_ns[target]
                    if len(point)==4 and len(crossed)==len(cs)+int(grow) and len(crossed&point)<=3 and assess_crossed_regions({z.letter:updated.points[z] for z in crossed},a,b,1)['acceptable']:
                        V=updated;trace.append(dict(split_type=operation.__name__,preserved_source_line=[a,b]));success=True;break
                restore(saved)
            if not success:raise ValueError('no_crossing_preserving_cut')
    V.m.generation_trace=trace
    return V.m
