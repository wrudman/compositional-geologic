"""Seeded frame corner cuts with distributed turns around a central region."""
from unittest.mock import patch
import BuildRandomMap as B
import Split, Graph
import numpy as np
from constructive_HK_contact_examples_Nov27 import face_at,edge_at
from trial_native_transactions_Dec11 import transactions

def make_map(seed,n,tier,request):
    rng=np.random.default_rng(seed)
    steps=[]
    for i in range(4):
        def turn(x,y):
            for _ in range(i):x,y=1-y,x
            return x,y
        x,y=rng.uniform(.23,.42,2)
        steps.append((turn(x,0),turn(0,y),[turn(.64*x,.67*y)]))
    for i in range(n-5):
        def turn(x,y):
            for _ in range(i):x,y=1-y,x
            return x,y
        steps.append((turn(.13,0),turn(0,.14),[]))
    tasks=iter(steps)
    def add(*args,**kwargs):
        a,b,nodes=next(tasks)
        f=face_at((a[0]+b[0])/2,(a[1]+b[1])/2)
        va,vb=Graph.Vector(*a),Graph.Vector(*b)
        ea,eb=edge_at(f,a),edge_at(f,b)
        ok=Split.SplitFaceEEPath(f,ea,eb,va,vb,[Graph.Vector(*p) for p in nodes]) if nodes else Split.SplitFaceEE(f,ea,va,eb,vb)
        if not ok:raise ValueError("Rejected corner cut")
        B.generation_trace.append(dict(split_type="EEPath" if nodes else "EE",start=a,end=b,path=nodes))
    with transactions(),patch.object(B,"AddRandomFace",add):
        return B.BuildRandomMap(n,1,1,seed)
