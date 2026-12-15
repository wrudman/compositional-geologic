"""Seeded area-ranked partitions with full-height columns and transverse cuts."""
from unittest.mock import patch
import numpy as np
import BuildRandomMap as B
import Graph
import Split
from constructive_HK_contact_examples_Nov27 import face_at, edge_at


def make_map(seed,n,tier,request):
    rng=np.random.default_rng(seed)
    areas=rng.uniform(1.25,1.34)**np.arange(7)
    if n==8:
        areas=np.append(areas,2.2)
    rng.shuffle(areas)
    areas=areas/areas.sum()
    groups=np.split(areas,[3,4]) if n==7 else np.split(areas,[4])
    tasks=[]
    left=0.
    for group in groups[:-1]:
        left+=sum(group)
        tasks.append(((left,0.),(left,1.),0))
    left=0.
    for group in groups:
        width=sum(group)
        for j,y in enumerate(np.cumsum(group)[:-1]/width):
            k=(2 if len(tasks)<5 else 3) if tier=='complex' else 0
            tasks.append(((left,y),(left+width,y),k))
        left+=width
    steps=iter(tasks)
    def add(*args,**kwargs):
        a,b,k=next(steps)
        f=face_at((a[0]+b[0])/2,(a[1]+b[1])/2)
        nodes=[Graph.Vector(a[0]+(b[0]-a[0])*t,a[1]+.04*sign)
               for t,sign in ([(.3,1),(.7,-1)] if k==2 else [(.22,1),(.5,-1.55),(.78,1)] if k else [])]
        ea,eb=edge_at(f,a),edge_at(f,b)
        va,vb=Graph.Vector(*a),Graph.Vector(*b)
        ok=Split.SplitFaceEEPath(f,ea,eb,va,vb,nodes) if nodes else Split.SplitFaceEE(f,ea,va,eb,vb)
        if not ok:raise ValueError("Rejected ranked column cut")
        B.generation_trace.append(dict(split_type="EEPath" if nodes else "EE",start=a,end=b))
    with patch.object(B,"AddRandomFace",add):
        return B.BuildRandomMap(n,1,1,seed)
