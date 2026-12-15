"""Create an identifiable source edge between two extrema of a frame-attached face."""
import numpy as np
from unittest.mock import patch
import BuildRandomMap as B
import Graph,Split
from constructive_HK_contact_examples_Nov27 import face_at,edge_at,vertex_at
from trial_native_transactions_Dec11 import transactions

def make_map(seed,n,tier,request,variant=0):
    rng=np.random.default_rng(seed)
    hi=(0.,rng.uniform(.58,.69));lo=(0.,rng.uniform(.25,.39))
    a=(rng.uniform(.32,.59),hi[1]+rng.uniform(.03,.075))
    b=(rng.uniform(a[0]+.11,min(.84,a[0]+.28)),lo[1]+rng.uniform(.06,.14))
    outline=[a,b]
    steps=[('SameEdgePath',hi,lo,outline)]
    for hub,angles in [(hi,[30,50,70]),(lo,[-70,-50,-30,-10])]:
        for angle in angles:
            slope=np.tan(np.radians(angle+rng.uniform(-1.,1.)))
            x=min(1.,(1-hub[1])/slope if slope>0 else -hub[1]/slope)
            q=(x,np.clip(hub[1]+x*slope,0,1))
            steps.append(('VE',hub,q,[]))
    middle=steps[2][2]
    fraction=rng.uniform(.53,.80)
    end=tuple(hi[k]+fraction*(middle[k]-hi[k]) for k in (0,1))
    steps.append(('VE',steps[3][2],end,[]))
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
