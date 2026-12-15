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
    # Native split operations also draw from the legacy NumPy generator.
    np.random.seed(seed)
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
    from PIL import Image,ImageDraw
    def fits_label(face):
        poly=[(round(800*z.p.x),round(800*z.p.y)) for z in face.vertices]
        lo=np.min(poly,axis=0); hi=np.max(poly,axis=0)
        width,height=hi-lo+1
        side=49
        if min(width,height)<side:return False
        mask=Image.new('L',(int(width),int(height)),0)
        ImageDraw.Draw(mask).polygon([(x-int(lo[0]),y-int(lo[1])) for x,y in poly],fill=1)
        total=np.pad(np.asarray(mask),((1,0),(1,0))).cumsum(0,dtype=np.int32).cumsum(1,dtype=np.int32)
        squares=total[side:,side:]-total[:-side,side:]-total[side:,:-side]+total[:-side,:-side]
        return bool(np.any(squares==side*side))
    def search(view):
        ns=view.point_ns[target]
        if len(view.fs)==n:
            return view if len(ns)==request['feature_level'] else None
        options=[]
        for face in sorted(view.all_ns[target], key=lambda region: region.num):
            for start in sorted(set(view.bound[target]) & set(view.bound[face]), key=lambda vertex: vertex.num):
                for edge in face.edges:
                    if start in (edge.head,edge.tail):continue
                    for t in (.35,.5,.65):
                        p=Graph.Vector(edge.tail.p.x*(1-t)+edge.head.p.x*t,edge.tail.p.y*(1-t)+edge.head.p.y*t)
                        dx,dy=p.x-start.p.x,p.y-start.p.y
                        L=np.hypot(dx,dy)
                        options.append((face,start,edge,p,[]))
                        if L>.15:
                            t2=rng.uniform(.37,.64)
                            for h in (.075,-.075):
                                options.append((face,start,edge,p,[Graph.Vector(start.p.x+t2*dx-h*dy/L,start.p.y+t2*dy+h*dx/L)]))
        rng.shuffle(options)
        for face,start,edge,p,nodes in options:
            saved=snapshot()
            if (Split.SplitFaceVEPath(face,start,edge,p,nodes) if nodes else Split.SplitFaceVE(face,start,edge,p)) and validate_active():
                FinalizeFaces.FinalizeFaces(Split.vertices,Split.edges,Split.faces)
                mv=Graph.Map(Split.vertices,Split.edges,Split.faces,(1,1))
                if all(fits_label(z) for z in mv.faces if z.bounded and z not in view.fs) and GraphCheck.GraphCheck(mv.vertices,mv.edges,mv.faces):
                    u=MapView(mv)
                    crossed=set(u.line(a,b)[0])
                    if len(u.point_ns[target])==len(ns)+1 and len(crossed)==6 and len(crossed & u.point_ns[target])==3 and assess_crossed_regions({z.letter:u.points[z] for z in crossed},a,b,1)['acceptable']:
                        trace.append(dict(split_type='VEPath' if nodes else 'VE',start=xy(start),end=(p.x,p.y),path=[(z.x,z.y) for z in nodes]))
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
