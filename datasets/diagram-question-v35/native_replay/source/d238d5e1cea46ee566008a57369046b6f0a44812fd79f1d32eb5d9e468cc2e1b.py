"""Isolate the first segment of a bent source interface with a native junction."""
from unittest.mock import patch
import numpy as np
import Graph, BuildRandomMap as B, Split
from constructive_HK_contact_examples_Nov27 import face_at,edge_at,vertex_at
from trial_native_transactions_Dec11 import transactions

def make_map(seed,n,tier,request,variant=0):
    rng=np.random.default_rng(seed)
    h=.18
    x=rng.uniform(.51,.54)
    hub=(x-.026,.38)
    nodes=[hub]+[(x+(.074 if j%2 else .165)+rng.uniform(-.006,.006),float(y)) for j,y in enumerate(np.linspace(.46,.92,8))]
    left=rng.uniform(.19,.23)
    steps=iter([((0,h),(1,h),[],False),((x,h),(x+.174,1),nodes,False),(hub,(x+.117,h),[],True),((left,h),(left,1),[],False)])
    def divide(*args):
        a,b,path,at_vertex=next(steps)
        f=face_at(*((np.array(a)+b)/2))
        eb=edge_at(f,b)
        if at_vertex:ok=Split.SplitFaceVE(f,vertex_at(a),eb,Graph.Vector(*b))
        else:
            ea=edge_at(f,a)
            ok=Split.SplitFaceEEPath(f,ea,eb,Graph.Vector(*a),Graph.Vector(*b),[Graph.Vector(*p) for p in path]) if path else Split.SplitFaceEE(f,ea,Graph.Vector(*a),eb,Graph.Vector(*b))
        if not ok:raise ValueError('native_partition_source_split')
        B.generation_trace.append(dict(split_type='VE' if at_vertex else 'EEPath' if path else 'EE',start=a,end=b,path=path))
    with transactions(),patch.object(B,'AddRandomFace',divide):
        return B.BuildRandomMap(n,1,1,seed)
