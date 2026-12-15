"""Use opposing frame-attached triangles so both owners of the source edge are crossed."""
from unittest.mock import patch
import numpy as np
import Graph,Split,BuildRandomMap as B
from constructive_HK_contact_examples_Nov27 import face_at,edge_at,vertex_at
from trial_native_transactions_Dec11 import transactions

def make_map(seed,n,tier,request,variant=0):
    rng=np.random.default_rng(seed)
    top=(0.,rng.uniform(.26,.32));bottom=(rng.uniform(.20,.27),0.)
    apex=(rng.uniform(.36,.43),rng.uniform(.63,.69))
    def flip(p):return (1-p[0],1-p[1])
    y=.5
    p=(bottom[0]+(apex[0]-bottom[0])*y/apex[1],y)
    q=flip(p)
    t=float(rng.uniform(.58,.72))
    m=(apex[0]*t,top[1]+t*(apex[1]-top[1]))
    reach=apex[0]*(y-top[1])/(apex[1]-top[1])
    node=((reach+p[0])/2,y-rng.uniform(.053,.078))
    # Shape each wedge before opening the reference edge. Keep the last
    # segment leading to the central contact straight so its intersection is exact.
    def wave(a,b,ts,offsets):
        dx,dy=b[0]-a[0],b[1]-a[1]
        length=np.hypot(dx,dy)
        return [(a[0]+t*dx-h*dy/length,a[1]+t*dy+h*dx/length)
                for t,h in zip(ts,offsets)]
    cap=wave(top,apex,[.14,.30,.46,.63,.81],
             [rng.uniform(-.045,-.012),rng.uniform(.012,.055),
              rng.uniform(-.022,.01),rng.uniform(.03,.09),rng.uniform(.025,.085)])+[apex]
    steps=[('cap',top,bottom,cap,(.5,.5)),
           ('cap',flip(top),flip(bottom),[flip(z) for z in cap],(.5,.5)),
           ('ee',p,q,[],(.5,.5))]
    for side in (0,1):
        transform=flip if side else lambda z:z
        path=wave((0.,0.),apex,[.24,.52],
                  [rng.uniform(.04,.08),rng.uniform(-.025,.025)])
        steps.append(('vv',transform((0.,0.)),transform(apex),
                      [],transform((.19,.26))))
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
