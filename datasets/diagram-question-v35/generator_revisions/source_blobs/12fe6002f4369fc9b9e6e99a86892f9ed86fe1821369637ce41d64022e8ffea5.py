"""Use opposing frame-attached triangles so both owners of the source edge are crossed."""
from unittest.mock import patch
import numpy as np
import Graph,Split,BuildRandomMap as B
from constructive_HK_contact_examples_Nov27 import face_at,edge_at,vertex_at
from trial_native_transactions_Dec11 import transactions

def make_map(seed,n,tier,request,variant=0):
    rng=np.random.default_rng(seed)
    top=(0.,rng.uniform(.06,.17));bottom=(rng.uniform(.24,.34),0.)
    apex=(rng.uniform(.42,.47),rng.uniform(.67,.74))
    def flip(p):return (1-p[0],1-p[1])
    y=.5
    p=(bottom[0]+(apex[0]-bottom[0])*y/apex[1],y)
    q=flip(p)
    t=float(rng.uniform(.58,.72))
    m=(apex[0]*t,top[1]+t*(apex[1]-top[1]))
    reach=apex[0]*(y-top[1])/(apex[1]-top[1])
    node=((reach+p[0])/2,y-rng.uniform(.053,.078))
    shoulder=(rng.uniform(.19,.27),rng.uniform(.68,.78))
    steps=[('cap',top,bottom,[shoulder,apex],(.5,.5)),('cap',flip(top),flip(bottom),[flip(shoulder),flip(apex)],(.5,.5)),('ee',p,q,[],(.5,.5))]
    for side in (0,1):
        transform=flip if side else lambda z:z
        if request['condition_id']=='C-120':
            # Select two opposite sides of the source line in the triangular neighbor.
            start=(0.,0.);end=apex;path=[];mode='vv'
        else:
            start=p;end=(rng.uniform(.08,.18),0.)
            elbow=(p[0]-rng.uniform(.075,.135),y+rng.uniform(.065,.12))
            path=[elbow]
            # Bends below the source line preserve both point contacts.
            for t,offset in zip((.32,.54,.77),(.045,-.03,.04)):
                path.append((elbow[0]+t*(end[0]-elbow[0])+offset*rng.uniform(.65,1.1),
                             elbow[1]*(1-t)))
            mode='ve'
        steps.append((mode,transform(start),transform(end),[transform(z) for z in path],transform(((top[0]+bottom[0]+apex[0])/3,(top[1]+bottom[1]+apex[1])/3))))
    it=iter(steps)
    def divide(*args):
        mode,a,b,path,sample=next(it);face=face_at(*sample)
        va,vb=Graph.Vector(*a),Graph.Vector(*b);eb=None if mode=="vv" else edge_at(face,b)
        nodes=[Graph.Vector(*z) for z in path]
        if mode=='vv':ok=Split.SplitFaceVV(face,vertex_at(a),vertex_at(b))
        elif mode=='cap':ok=Split.SplitFaceEEPath(face,edge_at(face,a),eb,va,vb,nodes)
        elif mode=='same':ok=Split.SplitFaceSameEdgePath(face,eb,va,vb,nodes)
        elif mode=='ee':ok=Split.SplitFaceEE(face,edge_at(face,a),va,eb,vb)
        elif nodes:ok=Split.SplitFaceVEPath(face,vertex_at(a),eb,vb,nodes)
        else:ok=Split.SplitFaceVE(face,vertex_at(a),eb,vb)
        if not ok:raise ValueError(f'opposed_apices_{len(B.generation_trace)}')
        B.generation_trace.append(dict(split_type=mode,start=a,end=b,path=path))
    with transactions(),patch.object(B,'AddRandomFace',divide):return B.BuildRandomMap(n,1,1,seed)
