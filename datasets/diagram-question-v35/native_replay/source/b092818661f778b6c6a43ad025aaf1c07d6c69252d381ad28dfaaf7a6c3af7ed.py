"""Slice the two regions on either extension of a shared interior edge."""
import numpy as np
from unittest.mock import patch
import BuildRandomMap as B
import Graph, Split
from constructive_HK_contact_examples_Nov27 import face_at,edge_at,vertex_at
from trial_native_transactions_Dec11 import transactions

def make_map(seed,n,tier,request,variant=0):
    rng=np.random.default_rng(seed)
    h=rng.uniform(.47,.53)
    x,y=rng.uniform(.415,.445),rng.uniform(.555,.585)
    rise=rng.uniform(.32,.37)
    lines=[((0,h+rise),(1,h-rise),[(x-.082,h+rise),(x,h),(y,h),(y+.082,h-rise)])]
    for count,span,origin,side,sign in [(3,x,0,0,1),(2,1-y,1,1,-1)]:
        for j in range(count-1):
            frac=(.067+j*.072+rng.uniform(-.006,.006))/span
            at=origin+sign*span*frac
            a=(at,h+sign*rise)
            b=(at+sign*rng.uniform(-.012,.012),side)
            nodes=[]
            lines.append((a,b,nodes))
        hub=(origin+sign*span,h)
        bend=(origin+sign*span*rng.uniform(.58,.65),h+sign*rng.uniform(.176,.238))
        end=(origin+sign*span*rng.uniform(.65,.81),side)
        path=[bend]
        if tier=='complex':
            for j,t in enumerate(np.linspace(.17,.83,5 if n>=8 else 4)):
                px,py=np.array(bend)*(1-t)+np.array(end)*t
                path.append((px+sign*(-.048 if j%2==0 else .072),py))
        lines.append((hub,end,path))
    if n>=8:
        lines.append(((rng.uniform(.23,.32),1.),(0.,rng.uniform(.88,.92)),[]))
    if n>=9:
        lines.append(((rng.uniform(.68,.77),0.),(1.,rng.uniform(.08,.12)),[]))
    steps=iter(lines)
    def divide(*args):
        a,b,nodes=next(steps)
        f=face_at(*((np.array(a)+b)/2))
        eb=edge_at(f,b)
        va,vb=Graph.Vector(*a),Graph.Vector(*b)
        if abs(a[1]-h)<1e-9:
            ok=Split.SplitFaceVEPath(f,vertex_at(a),eb,Graph.Vector(*b),[Graph.Vector(*p) for p in nodes])
        else:
            ea=edge_at(f,a)
            ok=Split.SplitFaceEEPath(f,ea,eb,va,vb,[Graph.Vector(*p) for p in nodes]) if nodes else Split.SplitFaceEE(f,ea,va,eb,vb)
        if not ok:raise ValueError(f'native_line_slice_{len(B.generation_trace)}')
        B.generation_trace.append(dict(split_type='VEPath' if abs(a[1]-h)<1e-9 else 'EEPath' if nodes else 'EE',start=a,end=b,path=nodes))
    with transactions(),patch.object(B,'AddRandomFace',divide):
        return B.BuildRandomMap(n,1,1,seed)
