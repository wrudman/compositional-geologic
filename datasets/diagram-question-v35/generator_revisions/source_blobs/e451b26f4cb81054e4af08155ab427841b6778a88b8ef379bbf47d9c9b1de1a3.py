"""Retain seven consecutive locatable sides and fold the unused corner interface."""
import json
from pathlib import Path
import numpy as np
from unittest.mock import patch
import Graph,Split,BuildRandomMap as B
from trial_native_transactions_Dec11 import transactions
from constructive_HK_contact_examples_Nov27 import face_at,edge_at

def make_map(seed,n,tier,request,variant=0):
    rng=np.random.default_rng(seed)
    for _ in range(24):
        arms=rng.uniform(.11,.74,(8000,4,2))
        gaps=1-arms[:,:,1]-np.roll(arms[:,:,0],-1,axis=1)
        lengths=np.linalg.norm(arms,axis=2)
        seven=np.sort(np.column_stack((gaps,lengths[:,1:])),axis=1)
        eligible=(gaps.min(axis=1)>.085)&(lengths[:,0]>.72)&(np.prod(arms,axis=2).min(axis=1)>.018)&np.all(seven[:,1:]>1.205*seven[:,:-1],axis=1)
        if np.any(eligible):break
    else:raise ValueError('no_separated_corner_dimensions')
    bl,br,tr,tl=arms[np.flatnonzero(eligible)[0]]
    coords=[((1-br[0],0.),(1.,br[1])),((1.,1-tr[0]),(1-tr[1],1.)),((tl[0],1.),(0.,1-tl[1])),((0.,bl[0]),(bl[1],0.))]
    steps=[dict(start=a,end=b) for a,b in coords]
    stage=0
    def divide(*args):
        nonlocal stage
        row=steps[stage];a,b=map(np.array,(row['start'],row['end']))
        delta=b-a;normal=np.array([-delta[1],delta[0]])/np.linalg.norm(delta)
        face=face_at(*((a+b)/2));ea,eb=edge_at(face,a),edge_at(face,b)
        path=[]
        if stage==3:
            k=int(rng.choice([12,13]));amp=rng.uniform(.025,.042)
            path=[tuple(a+t*delta+(0. if i in (0,k-1) else (-1)**i*amp)*normal) for i,t in enumerate(np.linspace(.20,.80,k))]
        va,vb=Graph.Vector(*a),Graph.Vector(*b)
        ok=Split.SplitFaceEEPath(face,ea,eb,va,vb,[Graph.Vector(*z) for z in path]) if path else Split.SplitFaceEE(face,ea,va,eb,vb)
        if not ok:raise ValueError(f'corner_cut_{stage}')
        B.generation_trace.append(dict(split_type='EEPath' if path else 'EE',start=row['start'],end=row['end'],path=path));stage+=1
    with transactions(),patch.object(B,'AddRandomFace',divide):return B.BuildRandomMap(n,1,1,seed)
