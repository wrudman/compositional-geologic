"""Two neighbors of a reentrant source region and remote oblique corner slices."""
from unittest.mock import patch
import numpy as np
import Graph,Split,BuildRandomMap as B
from constructive_HK_contact_examples_Nov27 import face_at,edge_at,vertex_at
from trial_native_transactions_Dec11 import transactions

def make_map(seed,n,tier,request,variant=0):
    rng=np.random.default_rng(seed)
    h=rng.uniform(.53,.57)
    a=(rng.uniform(.29,.33),h)
    b=(rng.uniform(.44,.48),h)
    left=(0.,h+.24)
    right=(1.,.093)
    outline=[(.22,h+.24),a,b,(b[0]+.05,.093)]
    over=[(a[0]+.07,h+.18),(b[0]+.18,h+.15),(b[0]+.21,h-.12),(b[0]+.11,h-.17)]
    if tier=='complex':
        start=outline[-1]
        for j,t in enumerate(np.linspace(.18,.83,5)):
            outline.append((start[0]+t*(1-start[0]),.093+(.055 if j%2==0 else -.023)))
    steps=[('EEPath',left,right,outline),('VVPath',a,b,over)]
    for j in range(4):
        t=j/3
        p=(.54+t*.27+rng.uniform(-.009,.009),1.)
        q=(1.,.168+t*.20+rng.uniform(-.009,.009))
        path=[]
        if tier=='complex' and j in (0,3):
            for i,u in enumerate((.27,.48,.70) if j==0 else (.32,.66)):
                x,y=np.array(p)*(1-u)+np.array(q)*u
                path.append((x+(-1)**i*.071,y+.02*(-1)**i))
        steps.append(('EEPath' if path else 'EE',p,q,path))
    steps=iter(steps)
    def divide(*args):
        mode,p,q,path=next(steps)
        f=face_at(a[0]+.03,h+.06) if mode=='VVPath' else face_at(*((np.array(p)+q)/2))
        nodes=[Graph.Vector(*v) for v in path]
        if mode=='VVPath':
            ok=Split.SplitFaceVVPath(f,vertex_at(p),vertex_at(q),nodes)
        else:
            ea,eb=edge_at(f,p),edge_at(f,q)
            ok=Split.SplitFaceEEPath(f,ea,eb,Graph.Vector(*p),Graph.Vector(*q),nodes) if path else Split.SplitFaceEE(f,ea,Graph.Vector(*p),eb,Graph.Vector(*q))
        if not ok:raise ValueError(f'native_lens_slice_{len(B.generation_trace)}')
        B.generation_trace.append(dict(split_type=mode,start=p,end=q,path=path))
    with transactions(),patch.object(B,'AddRandomFace',divide):
        return B.BuildRandomMap(n,1,1,seed)
