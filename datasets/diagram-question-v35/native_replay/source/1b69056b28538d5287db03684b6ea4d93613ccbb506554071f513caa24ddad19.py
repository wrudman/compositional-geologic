"""Three crossed faces in a sloped partition, with native path cuts in a reserved cap."""
from unittest.mock import patch
import numpy as np
import BuildRandomMap as B
import Graph,Split
from constructive_HK_contact_examples_Nov27 import face_at,edge_at
from trial_native_transactions_Dec11 import transactions

def make_map(seed,n,tier,request,variant=0):
    rng=np.random.default_rng(seed)
    h=rng.uniform(.58,.70)
    left=rng.uniform(.38,.45)
    right=left+rng.uniform(.052,.088)
    a,b=(.13,0.),(left,h)
    c,d=(.75,0.),(right,h)
    t,u=rng.uniform(.36,.42),rng.uniform(.50,.57)
    p=(a[0]+t*(left-a[0]),t*h)
    q=(c[0]+u*(right-c[0]),u*h)
    steps=[((0.,h),(1.,h),[]),(a,b,[]),(c,d,[]),(p,q,[]),
           ((right+.065,h),(1.,h*rng.uniform(.12,.19)),[])]
    stage=0
    def divide(*args):
        nonlocal stage
        if stage<len(steps):
            s,e,path=steps[stage]
            sample=(np.array(s)+e)/2
        else:
            count=n-6
            j=stage-5
            level=h+(1-h)*(j+1)/(count+1)
            s,e=(0.,level),(1.,level)
            sample=(.5,.995)
            iv=sum(1e-8<v.p.x<1-1e-8 and 1e-8<v.p.y<1-1e-8 for v in Split.vertices)
            k=round((round(2.5*n)-iv)/(count-j))
            amplitude=min(.069,.33*(1-h)/(count+1))
            path=[(t,level+(-1)**i*amplitude) for i,t in enumerate(np.linspace(.075,.925,k))]
        face=face_at(*sample);ea,eb=edge_at(face,s),edge_at(face,e)
        va,vb=Graph.Vector(*s),Graph.Vector(*e)
        ok=Split.SplitFaceEEPath(face,ea,eb,va,vb,[Graph.Vector(*z) for z in path]) if path else Split.SplitFaceEE(face,ea,va,eb,vb)
        if not ok:raise ValueError(f'sloped_cap_stage_{stage}')
        B.generation_trace.append(dict(split_type='EEPath' if path else 'EE',start=s,end=e,path=path));stage+=1
    with transactions(),patch.object(B,'AddRandomFace',divide):return B.BuildRandomMap(n,1,1,seed)
