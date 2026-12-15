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
    left=(0.,.16)
    right=(1.,.16)
    outline=[a,b,(b[0]+.07,.16)]
    over=[(a[0]-.065,h+.16),(b[0]+.17,h+.17),(b[0]+.21,h-.12),(b[0]+.125,h-.16)]
    steps=[('EEPath',left,right,outline),('VVPath',a,b,over)]
    for j,x in enumerate((.085,.82)):
        p=(x,.16+(h-.16)*x/a[0] if x<a[0] else .16)
        q=(x+rng.uniform(-.035,.035),1.)
        path=[]
        if tier=='complex':
            for i,t in enumerate((.24,.63) if j in (0,2) else (.25,)):
                position=np.array(p)*(1-t)+np.array(q)*t
                path.append((position[0]+(-1)**i*(.067 if j<2 else -.067),position[1]))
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
