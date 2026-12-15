"""Split two opposite corner caps to place six isolated contacts on two boundaries."""
import numpy as np
from unittest.mock import patch
import Graph, Split, BuildRandomMap as B
from constructive_HK_contact_examples_Nov27 import vertex_at, edge_at, face_at

def make_map(seed,n,tier,request,variant=0):
    if n != 11 or request['property_level'] != 6:
        raise ValueError('Two opposite caps require twelve regions and six contacts')
    rng=np.random.default_rng(seed)
    steps=[]
    for reverse in (False,True):
        def xy(x,y):
            return (1-x,1-y) if reverse else (x,y)
        h=rng.uniform(.74,.88)
        w=rng.uniform(.68,.86)
        reach=w*rng.uniform(.38,.49)
        a,b,p=xy(0,h),xy(w,0),xy(reach,0)
        m=np.linalg.norm(np.subtract(b,a))/(np.linalg.norm(np.subtract(b,a))+np.linalg.norm(np.subtract(b,p)))
        mid=xy(reach*m,h*(1-m))
        steps.extend([(a,b),(a,p),(b,mid)])
        t=rng.uniform(.28,.55)
        x=xy(w*t,h*(1-t))
        u=np.linalg.norm(np.subtract(x,mid))/(np.linalg.norm(np.subtract(x,mid))+np.linalg.norm(np.subtract(x,b)))
        inner=xy(reach*m*(1-u)+w*u,h*(1-m)*(1-u))
        steps.extend([(mid,x),(x,inner)])
    queue=iter(steps)
    def add(*args,**kwargs):
        a,b=next(queue)
        f=face_at((a[0]+b[0])/2,(a[1]+b[1])/2)
        try:v=vertex_at(a)
        except StopIteration:v=None
        if v is None:
            ok=Split.SplitFaceEE(f,edge_at(f,a),Graph.Vector(*a),edge_at(f,b),Graph.Vector(*b))
        else:
            ok=Split.SplitFaceVE(f,v,edge_at(f,b),Graph.Vector(*b))
        if not ok:raise ValueError('Native corner split rejected')
        B.generation_trace.append(dict(split_type='opposite_corner_contacts',source=[a,b],seed=seed))
    with patch.object(B,'AddRandomFace',add):
        return B.BuildRandomMap(n,1,1,seed)
