"""Two neighbors of a reentrant source region and remote oblique corner slices."""
from unittest.mock import patch
import numpy as np
import Graph,Split,BuildRandomMap as B
from constructive_HK_contact_examples_Nov27 import face_at,edge_at,vertex_at
from trial_native_transactions_Dec11 import transactions

def make_map(seed,n,tier,request,variant=0):
    rng=np.random.default_rng(seed)
    h=rng.uniform(.53,.57)
    a=(rng.uniform(.24,.28),h)
    b=(rng.uniform(.38,.42),h)
    left=(0.,h+rng.uniform(.16,.21))
    right=(1.,rng.uniform(.36,.43))
    outline=[(.16,left[1]-.02),a,b,(b[0]+.05,.093)]
    over=[(a[0]+.07,h+.18),(b[0]+.18,h+.15),(b[0]+.21,h-.12),(b[0]+.11,h-.17)]
    steps=[('EEPath',left,right,outline),('VVPath',a,b,over)]
    steps.extend([('VE',left,(rng.uniform(.28,.34),1.),[]),
                  ('VEPath',right,(rng.uniform(.38,.49),1.),[(rng.uniform(.71,.76),rng.uniform(.48,.53)),(rng.uniform(.56,.61),rng.uniform(.78,.84))]),
                  ('VE',right,(rng.uniform(.51,.60),1.),[]),
                  ('VE',right,(rng.uniform(.77,.81),1.),[])])
    steps.extend([('VE',left,(rng.uniform(.15,.19),1.),[]),
                  ('VE',left,(rng.uniform(.065,.085),1.),[]),
                  ('VV',b,over[-2],[])])
    if tier=='complex':
        first=[(.16,left[1]-.02),a,b,(b[0]+.05,.093)]
        for j,t in enumerate(np.linspace(.15,.85,5)):
            p=np.array(first[3])*(1-t)+np.array(right)*t
            first.append((p[0],p[1]+(-1)**j*.038))
        steps[0]=('EEPath',left,right,first)
        steps[0][3].insert(0,(.08,h+.31))
    steps=iter(steps)
    def divide(*args):
        mode,p,q,path=next(steps)
        f=face_at(a[0]+.03,h+.06) if mode=='VVPath' else face_at(*((np.array(p)+path[0])/2)) if mode=='VEPath' else face_at(*((np.array(p)+q)/2))
        nodes=[Graph.Vector(*v) for v in path]
        if mode=='VVPath':
            ok=Split.SplitFaceVVPath(f,vertex_at(p),vertex_at(q),nodes)
        elif mode=='VV':ok=Split.SplitFaceVV(f,vertex_at(p),vertex_at(q))
        elif mode in ('VE','VEPath'):
            eb=edge_at(f,q)
            if nodes: ok=Split.SplitFaceVEPath(f,vertex_at(p),eb,Graph.Vector(*q),nodes)
            else: ok=Split.SplitFaceVE(f,vertex_at(p),eb,Graph.Vector(*q))
        else:
            ea,eb=edge_at(f,p),edge_at(f,q)
            ok=Split.SplitFaceEEPath(f,ea,eb,Graph.Vector(*p),Graph.Vector(*q),nodes) if path else Split.SplitFaceEE(f,ea,Graph.Vector(*p),eb,Graph.Vector(*q))
        if not ok:raise ValueError(f'native_lens_slice_{len(B.generation_trace)}')
        B.generation_trace.append(dict(split_type=mode,start=p,end=q,path=path))
    with transactions(),patch.object(B,'AddRandomFace',divide):
        return B.BuildRandomMap(n,1,1,seed)
