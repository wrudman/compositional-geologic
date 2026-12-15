"""Split two opposite corner caps to place four isolated contacts on two boundaries."""
import numpy as np
from unittest.mock import patch
import Graph, Split, BuildRandomMap as B
from constructive_HK_contact_examples_Nov27 import vertex_at, edge_at, face_at

def make_map(seed,n,tier,request,variant=0):
    if n != 7 or request['property_level'] != 4:
        raise ValueError('Two opposite caps require eight regions and four contacts')
    rng=np.random.default_rng(seed)
    steps=[]
    for reverse in (False,True):
        def xy(x,y):
            return (1-x,1-y) if reverse else (x,y)
        h=rng.uniform(.64,.68)
        w=rng.uniform(.50,.54)
        a,b,p=xy(0,h),xy(w,0),xy(.24,0)
        mid=xy(.24*.72,h*.28)
        steps.extend([(a,b),(a,p),(b,mid)])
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
