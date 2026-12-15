"""Rank center distances across a shallow band of native polygonal neighbors."""
import numpy as np
from unittest.mock import patch
import BuildRandomMap as B, Graph, Split
from constructive_HK_contact_examples_Nov27 import face_at,edge_at

def make_map(seed,n,tier,request,variant=0):
    rng=np.random.default_rng(seed)
    k=request['property_level']
    floor=.76
    ceiling=.89
    for _ in range(30):
        widths=.065+(1-k*.065)*rng.dirichlet(np.ones(k),4000)
        centers=widths.cumsum(axis=1)-widths/2
        distances=np.sort(np.hypot(centers-.5,(1-floor)/2),axis=1)
        eligible=np.flatnonzero((distances[:,1:]>1.205*distances[:,:-1]).all(axis=1))
        if len(eligible):break
    else:raise ValueError('No strip spacing achieved the distance ratios')
    cuts=np.cumsum(widths[eligible[0]])[:-1]
    pairs=[((0,floor),(1,floor)),((0,ceiling),(1,ceiling))]
    pairs.extend(((x,floor),(x,ceiling)) for x in cuts)
    pairs.extend(((x,0),(x,floor)) for x in np.linspace(0,1,n-k)[1:-1])
    step=0
    def add(structure_complexity='current'):
        nonlocal step
        a,b=pairs[step];face=face_at((a[0]+b[0])/2,(a[1]+b[1])/2)
        if not Split.SplitFaceEE(face,edge_at(face,a),Graph.Vector(*a),edge_at(face,b),Graph.Vector(*b)):
            raise ValueError(f'Band split failed at {step}')
        B.generation_trace.append(dict(split_type='EE',sampling_policy='Distance-separated neighboring regions'))
        step+=1
    with patch.object(B,'AddRandomFace',add):return B.BuildRandomMap(n,1,1,seed)
