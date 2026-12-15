"""Native partitions with point-only neighbors at distinct heights, including frame endpoints."""
import numpy as np
from unittest.mock import patch
import Graph, Split, BuildRandomMap as B
from constructive_HK_contact_examples_Nov27 import vertex_at, edge_at, face_at

def make_map(seed,n,tier,request,variant=0):
    k=int(request['property_level'])
    if n!=2*k:raise ValueError('Endpoint fan requires twice the number of contacts')
    rng=np.random.default_rng(seed)
    width=rng.uniform(.235,.255) if k==6 else rng.uniform(.29,.37)
    mirror=seed%2==0
    def point(y,x):return (1-x if mirror else x,y)
    a=point(0,1-width);b=point(1,1-width+rng.uniform(-.008,.008))
    def owner(y):return (a[0]+(b[0]-a[0])*y,y)
    rays=[]
    for i in range(k):
        y=i/(k-1)
        if i==0: offsets=[.083]
        elif i==k-1: offsets=[-.083]
        else:offsets=[-.051,.051]
        for offset in offsets:rays.append((owner(y),point(y+offset,1)))
    steps=iter([None]+rays)
    def add(*args,**kwargs):
        step=next(steps)
        if step is None:
            f=next(f for f in Split.faces if f.bounded)
            ok=Split.SplitFaceEE(f,edge_at(f,a),Graph.Vector(*a),edge_at(f,b),Graph.Vector(*b))
        else:
            v,p=step
            f=face_at((v[0]+p[0])/2,(v[1]+p[1])/2)
            try:base=vertex_at(v)
            except StopIteration:base=None
            if base is None:ok=Split.SplitFaceEE(f,edge_at(f,v),Graph.Vector(*v),edge_at(f,p),Graph.Vector(*p))
            else:ok=Split.SplitFaceVE(f,base,edge_at(f,p),Graph.Vector(*p))
        if not ok:raise ValueError('Native split rejected')
        B.generation_trace.append(dict(split_type='frame_endpoint_contact_fan',source=step,seed=seed))
    with patch.object(B,'AddRandomFace',add):
        return B.BuildRandomMap(n,1,1,seed)
