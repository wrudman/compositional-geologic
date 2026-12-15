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
    x,y=rng.uniform(.415,.46),rng.uniform(.54,.585)
    rise=rng.uniform(.32,.37)
    lines=[((0,h+rise),(1,h-rise),[(x-.082,h+rise),(x,h),(y,h),(y+.082,h-rise)])]
    for count,span,origin,side,sign in [(3,x,0,0,1),(2,1-y,1,1,-1)]:
        for j in range(count-1):
            frac=(.07+j*.072+rng.uniform(-.012,.012))/span
            at=origin+sign*span*frac
            a=(at,h+sign*rise)
            b=(at+sign*rng.uniform(-.012,.012),side)
            nodes=[]
            if tier=='complex':
                bends=1
                for i,t in enumerate(np.linspace(.33,.68,bends)):
                    pos=np.array(a)*(1-t)+np.array(b)*t
                    nodes.append((pos[0]+(-1)**i*.038,pos[1]))
            lines.append((a,b,nodes))
        hub=(origin+sign*span,h)
        bend=(origin+sign*span*rng.uniform(.38,.53),h+sign*rng.uniform(.155,.215))
        end=(origin+sign*span*rng.uniform(.43,.71),side)
        path=[bend]
        if tier=='complex':
            path.extend([(end[0]+sign*.057,h-sign*.09),(end[0]-sign*.034,h-sign*.24),(end[0]+sign*.058,h-sign*.37)])
        lines.append((hub,end,path))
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
