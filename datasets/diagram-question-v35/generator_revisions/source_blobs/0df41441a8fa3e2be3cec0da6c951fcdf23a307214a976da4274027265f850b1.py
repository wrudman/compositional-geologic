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
            if request['property_level']-(n-original_n)<=count<=request['property_level'] and len(cs&V.point_ns[f])==request['_preserved_count']+1 and ids.edge(f,e):
                source.append((count,f,a,b))
    if not source:raise ValueError('no_reachable_source')
    _,target,a,b=max(source,key=lambda z:z[0])
    def view():
        FinalizeFaces.FinalizeFaces(Split.vertices,Split.edges,Split.faces)
        return MapView(Graph.Map(Split.vertices,Split.edges,Split.faces,(1,1)))
    with transactions():
        while len(V.fs)<n:
            cs=set(V.line(a,b)[0]); grow=len(cs)<request['property_level']
            options=list(cs & V.point_ns[target])
            success=False
            for i in range(260):
                if not options:break
                face=options[int(rng.integers(len(options)))];saved=snapshot()
                direction=np.subtract(b,a);normal=np.array([-direction[1],direction[0]])/np.linalg.norm(direction)
                contact=next(iter(set(V.bound[face]) & set(V.bound[target])))
                corner=np.array(xy(contact))
                phi=float(rng.uniform(-.45,.45))
                normal=np.array([normal[0]*np.cos(phi)-normal[1]*np.sin(phi),normal[0]*np.sin(phi)+normal[1]*np.cos(phi)])
                center=np.array(a)+(np.array(b)-a)*.5
                offset=float(rng.uniform(.18,.85))*float((corner-center)@normal)
                cuts=[]
                for edge in face.edges:
                    v0,v1=np.array(xy(edge.tail)),np.array(xy(edge.head))
                    d0,d1=(v0-center)@normal-offset,(v1-center)@normal-offset
                    if d0*d1<0:
                        p=v0+(v1-v0)*(d0/(d0-d1));cuts.append((edge,Graph.Vector(*p)))
                if len(cuts)!=2:continue
                (e,p),(g,q)=cuts
                if i%3:
                    mid=(np.array([p.x,p.y])+np.array([q.x,q.y]))*.5+normal*rng.choice([-.07,.07])
                    operation=Split.SplitFaceEEPath
                    ok=operation(face,e,g,p,q,[Graph.Vector(*mid)])
                else:
                    operation=Split.SplitFaceEE
                    ok=operation(face,e,p,g,q)
                if ok and validate_active():
                    updated=view(); crossed=set(updated.line(a,b)[0]);point=updated.point_ns[target]
                    iv=sum(1e-8<v.p.x<1-1e-8 and 1e-8<v.p.y<1-1e-8 for v in updated.m.vertices)
                    remaining=n-len(updated.fs)
                    tier_ok=tier!='complex' or iv<=int(2.5*n+1) and iv+6*remaining>=2.5*n-2.5
                    if tier_ok and len(point)==request['feature_level'] and len(crossed)==len(cs)+int(grow) and len(crossed&point)==request['_preserved_count'] and assess_crossed_regions({z.letter:updated.points[z] for z in crossed},a,b,1)['acceptable']:
                        V=updated;trace.append(dict(split_type=operation.__name__,preserved_source_line=[a,b]));success=True;break
                restore(saved)
            if not success:raise ValueError('no_crossing_preserving_cut')
    if iv<2.5*n-1:
        import tempfile
        from generate_full_dataset_Dec12 import graph_of
        from constructive_pair_gap_reroute_v333_Dec14 import make_map as finish
        V.m.generation_trace=trace
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'candidate.json'
            p.write_text(json.dumps(graph_of(V.m)))
            r=dict(request,_source_graph=str(p),_source_inputs=dict(source_edge=request['_source_inputs']['source_edge']))
            m=finish(seed,n,tier,r)
            m.generation_trace=trace+[z for z in m.generation_trace[len(trace):] if z.get('split_type')!='source_native_graph']
            return m
    V.m.generation_trace=trace
    return V.m
