"""Grow a stored parent diagram by seeded native cuts."""
from pathlib import Path
import json
import numpy as np
import BuildRandomMap as B
import Graph, Split, FinalizeFaces
from load_native_graph_Dec04 import load
from trial_native_transactions_Dec11 import transactions, guarded
from contact_background_proposals_Dec11 import split_background

def make_map(seed,n,tier,request):
    parent=json.loads(Path(request['_source_graph']).read_text())
    from scipy.optimize import linprog
    vertices={v['id']:v for v in parent['vertices']}
    edges={tuple(sorted((a,b))) for f in parent['regions'] for a,b in zip(f['vertex_ids'],f['vertex_ids'][1:]+f['vertex_ids'][:1])}
    rng=np.random.default_rng(seed)
    for axis,other in [('x','y'),('y','x')]:
        levels=sorted({round(v[axis],9) for v in vertices.values()}); size=len(levels)
        segments=[]
        for a,b in edges:
            u,v=vertices[a],vertices[b]
            if abs(u[axis]-v[axis])<1e-9:
                segments.append((levels.index(round(u[axis],9)),*sorted([u[other],v[other]])))
        A=[];Blim=[]
        def gap(i,j,d):
            row=np.zeros(2*size);row[i]=1;row[j]=-1;A.append(row);Blim.append(-d)
        for i in range(size-1):gap(i,i+1,min(.018,levels[i+1]-levels[i]))
        for i,l,h in segments:
            for j,lo,hi in segments:
                if i<j and min(h,hi)>=max(l,lo)-1e-8:gap(i,j,.073+rng.uniform(0,.008))
        for i,z in enumerate(levels):
            for sign in (1,-1):
                row=np.zeros(2*size);row[i]=sign;row[size+i]=-1;A.append(row);Blim.append(sign*z)
        fit=linprog(np.r_[np.zeros(size),rng.uniform(.8,1.2,size)],A_ub=A,b_ub=Blim,bounds=[(0,0)]+[(0,1)]*(size-2)+[(1,1)]+[(0,None)]*size,method='highs')
        if not fit.success:raise ValueError("No ordered spacing solution")
        for v in vertices.values():v[axis]=float(fit.x[levels.index(round(v[axis],9))])
    m=load(parent)
    Split.vertices,Split.edges,Split.faces=m.vertices,m.edges,m.faces
    Graph.vertexNum=max(v.num for v in m.vertices)+1
    Graph.faceNum=max(f.num for f in m.faces)+1
    np.random.seed(seed)
    rng=np.random.default_rng(seed)
    B.generation_trace=[dict(split_type="source_native_graph",source_graph=request['_source_graph'])]
    with transactions():
        while sum(f.bounded for f in Split.faces)<n:
            faces=sorted((f for f in Split.faces if f.bounded and f.area>.018),key=lambda f:f.num)
            for attempt in range(80):
                f=faces[int(rng.integers(len(faces)))]
                mode=int(rng.integers(3))
                def proposal(face,path):
                    if mode==0:return B.RandomlySplitVE(face)
                    return split_background(face,path=mode==2,bends=1)
                if guarded(proposal,f,False):break
            else:raise ValueError("No valid parent split")
    FinalizeFaces.FinalizeFaces(Split.vertices,Split.edges,Split.faces)
    m=Graph.Map(Split.vertices,Split.edges,Split.faces,(1,1))
    m.generation_trace=list(B.generation_trace)
    return m
