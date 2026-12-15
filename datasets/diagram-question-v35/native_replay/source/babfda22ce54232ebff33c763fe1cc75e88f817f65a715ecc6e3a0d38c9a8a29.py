"""Create unequal vertex incidences using native paths between two frame vertices."""
from unittest.mock import patch
import numpy as np
import Graph
import BuildRandomMap as B
import Split
from constructive_HK_contact_examples_Nov27 import face_at, edge_at, vertex_at
from trial_native_transactions_Dec11 import transactions

def make_map(seed,n,tier,request,variant=0):
    rng=np.random.default_rng(seed)
    center=rng.uniform(.46,.54)
    a=(0.,center)
    b=(1.,center)
    heights=[0.,.20,-.20,.43]
    step=0
    def divide(*args):
        nonlocal step
        if step<4:
            height=heights[step]
            mid=(.5,center+height)
            face=face_at(*mid)
            if step==0:
                ok=Split.SplitFaceEE(face,edge_at(face,a),Graph.Vector(*a),edge_at(face,b),Graph.Vector(*b))
            else:
                ok=Split.SplitFaceVVPath(face,vertex_at(a),vertex_at(b),[Graph.Vector(*mid)])
        else:
            end=(.18,1.) if step==4 else (.27,0.)
            face=face_at(end[0]*.7,center+.7*(end[1]-center))
            ok=Split.SplitFaceVE(face,vertex_at(a),edge_at(face,end),Graph.Vector(*end))
        if not ok:raise ValueError(f'native_incident_lens_step_{step}')
        B.generation_trace.append(dict(split_type='native_incident_lens',step=step))
        step+=1
    with transactions(),patch.object(B,'AddRandomFace',divide):
        return B.BuildRandomMap(n,1,1,seed)
