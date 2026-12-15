"""A frame-attached target with one isolated point contact near its interior apex."""
from unittest.mock import patch
import numpy as np
import BuildRandomMap as B
import Graph,Split
from constructive_HK_contact_examples_Nov27 import face_at,edge_at,vertex_at
from trial_native_transactions_Dec11 import transactions

def make_map(seed,n,tier,request,variant=0):
    rng=np.random.default_rng(seed)
    k=request['property_level']
    hi=(0.,rng.uniform(.71,.76));lo=(0.,rng.uniform(.17,.22))
    apex=(rng.uniform(.15,.19),rng.uniform(.29,.35))
    steps=[('same',hi,lo,[apex])]
    angles=np.array([-31.,7.,57.] if k==4 else [-34.,-12.,8.,34.,59.])+rng.uniform(-1.,1.,k-1)
    for j,angle in enumerate(angles):
        slope=np.tan(np.radians(angle))
        scale=min(1.,(1-hi[1])/slope if slope>0 else hi[1]/-slope)
        q=(scale,min(1.,max(0.,hi[1]+scale*slope)))
        path=[]
        if tier=='complex':
            count=2 if j%2 else 3
            for i,t in enumerate(np.linspace(.26,.72,count)):
                d=np.array(q)-hi
                p=np.array(hi)+t*d
                p+=(-1)**i*.055*np.array([-d[1],d[0]])/np.linalg.norm(d)
                path.append(tuple(p))
        steps.append(('fan',hi,q,path))
    steps.append(('fan',lo,(rng.uniform(.33,.46),0.),[]))
    for _ in range(n-k-2):steps.append(('distal',None,None,[]))
    iterator=iter(steps)
    def divide(*args):
        mode,p,q,path=next(iterator)
        nodes=[Graph.Vector(*point) for point in path]
        if mode=='same':
            f=face_at(.5,.5)
            ok=Split.SplitFaceSameEdgePath(f,edge_at(f,p),Graph.Vector(*p),Graph.Vector(*q),nodes)
        elif mode=='distal':
            choices=[f for f in Split.faces if f.bounded and f is not face_at(.04,.42)]
            choices.sort(key=lambda f: -f.area*rng.uniform(.6,1.4))
            ok=any(B.RandomlySplitEE(f) for f in choices)
        elif mode=='corner':
            f=face_at(*((np.array(p)+q)/2))
            ok=Split.SplitFaceEE(f,edge_at(f,p),Graph.Vector(*p),edge_at(f,q),Graph.Vector(*q))
        else:
            v=vertex_at(p);owner=None
            for f in v.faces:
                if not f.bounded:continue
                try:edge=edge_at(f,q)
                except ValueError:continue
                owner=f;break
            if owner is None:raise ValueError('no_fan_sector')
            ok=Split.SplitFaceVEPath(owner,v,edge,Graph.Vector(*q),nodes) if nodes else Split.SplitFaceVE(owner,v,edge,Graph.Vector(*q))
        if not ok:raise ValueError(f'native_asymmetric_fan_{len(B.generation_trace)}')
        B.generation_trace.append(dict(split_type=mode,start=p,end=q,path=path))
    with transactions(),patch.object(B,'AddRandomFace',divide):
        return B.BuildRandomMap(n,1,1,seed)
