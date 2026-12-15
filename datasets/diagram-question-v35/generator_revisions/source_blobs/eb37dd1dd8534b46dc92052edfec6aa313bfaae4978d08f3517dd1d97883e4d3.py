"""Build a three-region crossing task below an independently split background band."""
from unittest.mock import patch
import numpy as np
import BuildRandomMap as B
import Graph,Split
from constructive_HK_contact_examples_Nov27 import face_at,edge_at,vertex_at
from trial_native_transactions_Dec11 import transactions

def make_map(seed,n,tier,request,variant=0):
    rng=np.random.default_rng(seed)
    h=rng.uniform(.57,.67)
    y=h*rng.uniform(.43,.57)
    p=(rng.uniform(.20,.35),y)
    q=(rng.uniform(.57,.73),y)
    stage=0
    def divide(*args):
        nonlocal stage
        v=lambda p:Graph.Vector(*p)
        if stage==0:
            face=face_at(.5,.5);a=(0,h);b=(1,h)
            ok=Split.SplitFaceEE(face,edge_at(face,a),v(a),edge_at(face,b),v(b))
        elif stage==1:
            face=face_at(.5,h*.5)
            ok=Split.SplitFaceVVPath(face,vertex_at((0,0)),vertex_at((1,h)),[v(p),v(q)])
        elif stage==2:
            face=face_at(.1,y) if seed%2 else face_at(.88,y)
            ok=B.RandomlySplitVV(face)
        else:
            split_count=n-4
            index=stage-3
            level=h+(1-h)*(index+1)/(split_count+1)
            a=(0,level);b=(1,level)
            face=face_at(.5,1-.001)
            current=sum(1e-8<pt.p.x<1-1e-8 and 1e-8<pt.p.y<1-1e-8 for pt in Split.vertices)
            count=round((round(2.5*n)-current)/(split_count-index))
            amplitude=min(.07,(1-h)/(split_count+1)*.29)
            nodes=[v((t,level+(-1)**i*amplitude)) for i,t in enumerate(np.linspace(.08,.92,count))]
            ok=Split.SplitFaceEEPath(face,edge_at(face,a),edge_at(face,b),v(a),v(b),nodes)
        if not ok:raise ValueError(f'folded_cap_stage_{stage}')
        B.generation_trace.append(dict(split_type='folded_cap',stage=stage));stage+=1
    with transactions(),patch.object(B,'AddRandomFace',divide):
        return B.BuildRandomMap(n,1,1,seed)
