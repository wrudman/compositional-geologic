"""Three crossed regions with 3, 3 and 6 corners above a folded background."""
from unittest.mock import patch
import numpy as np
import Graph,Split,BuildRandomMap as B
from constructive_HK_contact_examples_Nov27 import face_at,edge_at
from trial_native_transactions_Dec11 import transactions

def make_map(seed,n,tier,request,variant=0):
    rng=np.random.default_rng(seed)
    hi=(0.,rng.uniform(.40,.46));lo=(0.,rng.uniform(.10,.17))
    apex=(rng.uniform(.42,.50),rng.uniform(.78,.85))
    rt=(rng.uniform(.58,.66),1.);rb=(1.,rng.uniform(.13,.20))
    y=rng.uniform(.60,.65)
    def at(a,b,y):
        return (a[0]+(b[0]-a[0])*(y-a[1])/(b[1]-a[1]),y)
    p,q=at(lo,apex,y),at(rb,rt,y)
    steps=[('same',hi,lo,[apex],(.5,.5)),('ee',rt,rb,[],(.85,.5)),
           ('ee',p,q,[],((p[0]+q[0])/2,y))]
    stage=0
    def divide(*args):
        nonlocal stage
        if stage<3:
            mode,a,b,path,sample=steps[stage]
        elif stage==3:
            mode='ee';a=(.18,0.);b=at(rb,rt,.43)
            iv=sum(1e-8<v.p.x<1-1e-8 and 1e-8<v.p.y<1-1e-8 for v in Split.vertices)
            k=round(2.5*n)-iv-1
            path=[(a[0]+t*(b[0]-a[0]),t*b[1]+(-1)**i*.055) for i,t in enumerate(np.linspace(.13,.87,k))]
            sample=(.65,.25)
        else:
            mode='ee';a=(.69,0.);b=(1.,.10);path=[];sample=(.85,.05)
        face=face_at(*sample);ea=edge_at(face,a);va,vb=Graph.Vector(*a),Graph.Vector(*b)
        nodes=[Graph.Vector(*pt) for pt in path]
        if mode=='same':ok=Split.SplitFaceSameEdgePath(face,ea,va,vb,nodes)
        else:
            eb=edge_at(face,b)
            ok=Split.SplitFaceEEPath(face,ea,eb,va,vb,nodes) if nodes else Split.SplitFaceEE(face,ea,va,eb,vb)
        if not ok:raise ValueError(f'apex_stage_{stage}')
        B.generation_trace.append(dict(split_type=mode,start=a,end=b,path=path));stage+=1
    with transactions(),patch.object(B,'AddRandomFace',divide):return B.BuildRandomMap(n,1,1,seed)
