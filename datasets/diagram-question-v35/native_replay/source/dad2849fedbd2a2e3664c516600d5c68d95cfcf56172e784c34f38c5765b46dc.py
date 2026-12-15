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
    for _ in range(150):
        widths=.065+(1-k*.065)*rng.dirichlet(np.ones(k),4000)
        centers=widths.cumsum(axis=1)-widths/2
        distances=np.sort(np.hypot(centers-.5,(1-floor)/2),axis=1)
        eligible=np.flatnonzero((distances[:,1:]>1.205*distances[:,:-1]).all(axis=1))
        if len(eligible):break
    else:raise ValueError('No strip spacing achieved the distance ratios')
    cuts=np.cumsum(widths[eligible[0]])[:-1]
    pairs=[((0,floor),(1,floor)),((0,ceiling),(1,ceiling))]
    pairs.extend(((x,floor),(x,ceiling)) for x in cuts)
    columns=n-k-2
    pairs.append(((0,.53),(1,.53)))
    pairs.extend(((x,0),(x,.53)) for x in np.arange(1,columns)/columns)
    bends=round(2.5*n)-2*(k-1)-(columns-1)
    bent=max(1,min(columns-1,bends//5))
    step=0
    def add(structure_complexity='current'):
        nonlocal step
        a,b=pairs[step];face=face_at((a[0]+b[0])/2,(a[1]+b[1])/2)
        nodes=[]
        if step>=k+1:
            j=step-k-1
            count=(bends//bent+int(j<=bends%bent)) if 0<j<=bent else 0
            for index in range(1,count+1):
                t=index/(count+1)
                shift=.047*(-1)**index
                nodes.append(Graph.Vector((1-t)*a[0]+t*b[0]+(shift if j else 0),
                                          (1-t)*a[1]+t*b[1]+(0 if j else shift)))
        first,last=edge_at(face,a),edge_at(face,b)
        ok=(Split.SplitFaceEEPath(face,first,last,Graph.Vector(*a),Graph.Vector(*b),nodes)
            if nodes else Split.SplitFaceEE(face,first,Graph.Vector(*a),last,Graph.Vector(*b)))
        if not ok:
            raise ValueError(f'Band split failed at {step}')
        B.generation_trace.append(dict(split_type='EEPath' if nodes else 'EE',sampling_policy='Distance-separated neighboring regions'))
        step+=1
    with patch.object(B,'AddRandomFace',add):return B.BuildRandomMap(n,1,1,seed)
