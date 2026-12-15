"""Seeded oblique source edges in two independently subdivided bands."""
from unittest.mock import patch
import numpy as np
import BuildRandomMap as B
import Graph
import Split
from constructive_HK_contact_examples_Nov27 import edge_at,face_at


def make_map(seed,n,tier,request):
    rng=np.random.default_rng(seed)
    lo,hi=rng.uniform(.22,.34),rng.uniform(.63,.75)
    tasks=[((0,lo),(1,lo)),((0,hi),(1,hi))]
    for x in (.21,.49,.76):
        tasks.append(((x+rng.uniform(-.04,.02),lo),(x+rng.uniform(.04,.12),hi)))
    tasks.append(((.39,0),(.37,lo)))
    if n==9:
        tasks.extend([((0,.9),(.16,1)),((.82,0),(1,.15))])
    steps=iter(tasks)
    def add(*args,**kwargs):
        a,b=next(steps)
        f=face_at((a[0]+b[0])/2,(a[1]+b[1])/2)
        if not Split.SplitFaceEE(f,edge_at(f,a),Graph.Vector(*a),edge_at(f,b),Graph.Vector(*b)):
            raise ValueError("Rejected oblique cut")
        B.generation_trace.append(dict(split_type="EE", start=a,end=b))
    with patch.object(B,"AddRandomFace",add):
        return B.BuildRandomMap(n,1,1,seed)
