"""Create an identifiable source edge between two extrema of a frame-attached face."""
import numpy as np
from unittest.mock import patch
import BuildRandomMap as B
import Graph,Split
from constructive_HK_contact_examples_Nov27 import face_at,edge_at,vertex_at
from trial_native_transactions_Dec11 import transactions

def make_map(seed,n,tier,request,variant=0):
    rng=np.random.default_rng(seed)
    hi=(0.,rng.uniform(.735,.78));lo=(0.,rng.uniform(.22,.26))
    a=(rng.uniform(.09,.13),rng.uniform(.80,.85))
    b=(rng.uniform(.19,.24),rng.uniform(.51,.59))
    c=(rng.uniform(.115,.16),rng.uniform(.26,.32))
    outline=[a,b,c]
    if tier=='complex':
        outline=[a,b,(.54,.43),(.61,.35),(.54,.26),(.46,.32),c,(.24,.18),(.15,.25)]
    steps=[('SameEdgePath',hi,lo,outline)]
    for side,hub,xs in [(1.,hi,[.20,.082]),(0.,lo,[.52,.14])]:
        for j,x in enumerate(xs):
            q=(x+rng.uniform(-.018,.018),side)
            path=[]
            if tier=='complex' and j==0:
                for i,t in enumerate((.26,.51,.76)):
                    v=np.array(hub)*(1-t)+np.array(q)*t
                    path.append((v[0]+(-1)**i*.044,v[1]-(-1)**i*.038*(2*side-1)))
            steps.append(('VEPath' if path else 'VE',hub,q,path))
    steps=iter(steps)
    def divide(*args):
        mode,p,q,path=next(steps)
        if mode=='SameEdgePath':
            f=face_at(.5,.5)
            ok=Split.SplitFaceSameEdgePath(f,edge_at(f,p),Graph.Vector(*p),Graph.Vector(*q),[Graph.Vector(*z) for z in path])
        else:
            v=vertex_at(p)
            owner=None
            for f in v.faces:
                if not f.bounded:continue
                try:edge=edge_at(f,q)
                except ValueError:continue
                owner=f;break
            if owner is None:raise ValueError('fan_frame_destination_unavailable')
            ok=Split.SplitFaceVEPath(owner,v,edge,Graph.Vector(*q),[Graph.Vector(*z) for z in path]) if path else Split.SplitFaceVE(owner,v,edge,Graph.Vector(*q))
        if not ok:raise ValueError(f'native_extremal_fan_{len(B.generation_trace)}')
        B.generation_trace.append(dict(split_type=mode,start=p,end=q,path=path))
    with transactions(),patch.object(B,'AddRandomFace',divide):
        return B.BuildRandomMap(n,1,1,seed)
