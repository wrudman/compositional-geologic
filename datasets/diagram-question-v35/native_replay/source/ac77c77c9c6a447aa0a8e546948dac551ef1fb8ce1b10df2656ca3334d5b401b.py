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
    right=(1.,h+rng.uniform(.06,.13))
    outline=[(.22,h+.24),a,b,(b[0]+.05,.093)]
    over=[((a[0]+b[0])/2,h+rng.uniform(.13,.18))]
    steps=[('EEPath',left,right,outline),('VVPath',a,b,over)]
    steps.extend([('VE',left,(rng.uniform(.28,.34),1.),[]),
                  ('VE',left,(rng.uniform(.08,.13),1.),[]),
                  ('VE',right,(rng.uniform(.44,.59),1.),[]),
                  ('VE',right,(rng.uniform(.78,.86),1.),[])])
    if tier=='complex':
        first=[(.22,h+.24),a,b,(b[0]+.05,.093)]
        for j,t in enumerate(np.linspace(.15,.85,5)):
            p=np.array(first[3])*(1-t)+np.array(right)*t
            first.append((p[0],p[1]+(-1)**j*.038))
        steps[0]=('EEPath',left,right,first)
        p=steps[5][2]
        path=steps[5][3][:]
        first=path[0]
        for j,t in enumerate(np.linspace(.21,.79,3)):
            v=np.array(first)*(1-t)+np.array(p)*t
            path.append((v[0]+(-1)**j*.065,v[1]))
        steps[5]=('VEPath',right,p,path)
    steps=iter(steps)
    def divide(*args):
        mode,p,q,path=next(steps)
        f=face_at(a[0]+.03,h+.06) if mode=='VVPath' else face_at(*(np.array(p)*.9+np.array(path[0])*.1)) if mode=='VEPath' else face_at(*((np.array(p)+q)/2))
        nodes=[Graph.Vector(*v) for v in path]
        if mode=='VVPath':
            ok=Split.SplitFaceVVPath(f,vertex_at(p),vertex_at(q),nodes)
        elif mode in ('VE','VEPath'):
            hub=vertex_at(p)
            candidates=[]
            for owner in hub.faces:
                if not owner.bounded:continue
                try: sector_edge=edge_at(owner,q)
                except ValueError:continue
                candidates.append((owner,sector_edge))
            if len(candidates)!=1:raise ValueError(f'no_unique_native_fan_sector_{len(B.generation_trace)}')
            f,eb=candidates[0]
            if nodes: ok=Split.SplitFaceVEPath(f,vertex_at(p),eb,Graph.Vector(*q),nodes)
            else: ok=Split.SplitFaceVE(f,vertex_at(p),eb,Graph.Vector(*q))
        else:
            ea,eb=edge_at(f,p),edge_at(f,q)
            ok=Split.SplitFaceEEPath(f,ea,eb,Graph.Vector(*p),Graph.Vector(*q),nodes) if path else Split.SplitFaceEE(f,ea,Graph.Vector(*p),eb,Graph.Vector(*q))
        if not ok:raise ValueError(f'native_lens_slice_{len(B.generation_trace)}')
        B.generation_trace.append(dict(split_type=mode,start=p,end=q,path=path))
    with transactions(),patch.object(B,'AddRandomFace',divide):
        return B.BuildRandomMap(n,1,1,seed)
