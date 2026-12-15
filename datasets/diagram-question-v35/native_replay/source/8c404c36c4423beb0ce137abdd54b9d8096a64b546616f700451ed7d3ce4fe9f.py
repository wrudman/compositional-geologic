"""Form distinct contact heights at two frame endpoints and along edge-neighbor pockets."""
from unittest.mock import patch
import numpy as np
import Graph,Split,BuildRandomMap as B
from constructive_HK_contact_examples_Nov27 import face_at,edge_at,vertex_at
from trial_native_transactions_Dec11 import transactions

def make_map(seed,n,tier,request,variant=0):
    rng=np.random.default_rng(seed)
    x=rng.uniform(.34,.44)
    low,high=(x,0.),(x,1.)
    steps=[('EE',low,high,[],(.50,.5))]
    for center in (.28,.71):
        width=rng.uniform(.23,.255);halo=rng.uniform(.035,.052);far=x+rng.uniform(.28,.33)
        a=(x,center-width/2); b=(x,center+width/2)
        p=(far,a[1]-halo);q=(far,b[1]+halo)
        facepoint=((x+far)/2,center)
        def shoulder(start, end, sign):
            return [(start[0]+t*(end[0]-start[0]),
                     start[1]+t*(end[1]-start[1])+sign*h)
                    for t,h in ((.34,.025),(.68,-.012))]
        steps.append(('same',a,b,shoulder(a,p,-1)+[p,q]+list(reversed(shoulder(b,q,1))),facepoint))
        steps.append(('VE',a,(far,center-.058),[((x+far)/2,center-.049)],facepoint))
        steps.append(('VE',b,(far,center+.058),[((x+far)/2,center+.049)],facepoint))
    for p,end in [(low,(1.,.215)),(high,(1.,.785))]:
        path=[]
        steps.append(('VE',p,end,path,((p[0]+1)/2,(end[1]+p[1])/2)))
    iterator=iter(steps)
    def divide(*args):
        mode,p,q,path,sample=next(iterator)
        f=face_at(*sample);nodes=[Graph.Vector(*z) for z in path]
        if mode=='EE':
            ok=Split.SplitFaceEE(f,edge_at(f,p),Graph.Vector(*p),edge_at(f,q),Graph.Vector(*q))
        elif mode=='same':
            ok=Split.SplitFaceSameEdgePath(f,edge_at(f,p),Graph.Vector(*p),Graph.Vector(*q),nodes)
        elif nodes:
            ok=Split.SplitFaceVEPath(f,vertex_at(p),edge_at(f,q),Graph.Vector(*q),nodes)
        else:
            ok=Split.SplitFaceVE(f,vertex_at(p),edge_at(f,q),Graph.Vector(*q))
        if not ok:raise ValueError(f'native_contact_pocket_{len(B.generation_trace)}')
        B.generation_trace.append(dict(split_type=mode,start=p,end=q,path=path))
    with transactions(),patch.object(B,'AddRandomFace',divide):
        return B.BuildRandomMap(n,1,1,seed)
