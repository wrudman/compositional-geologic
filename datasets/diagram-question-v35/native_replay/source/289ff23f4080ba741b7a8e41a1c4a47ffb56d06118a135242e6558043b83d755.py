"""Seven native regions meeting at a single non-corner frame vertex."""
from unittest.mock import patch
import numpy as np
import Graph
import Split
import BuildRandomMap as B
from constructive_HK_contact_examples_Nov27 import face_at, edge_at, vertex_at
from trial_native_transactions_Dec11 import transactions

def make_map(seed, n, tier, request, variant=0):
    rng = np.random.default_rng(seed)
    origin = np.array([rng.uniform(.42,.58), 0.])
    ends = []
    for step in ((2,1,3,4) if n==5 else (3,1,2,5,4,6)):
        angle = np.pi * step / min(7,n) + rng.uniform(-.008,.008)
        ray = np.array([np.cos(angle),np.sin(angle)])
        limits = [1/ray[1], ((1 if ray[0]>0 else 0)-origin[0])/ray[0]]
        ends.append(np.clip(origin+ray*min(limits),0,1))
    endpoints = iter(ends)
    def divide(*args):
        endpoint = next(endpoints,None)
        if endpoint is None:
            from contact_background_proposals_Dec11 import split_background
            from trial_native_transactions_Dec11 import guarded
            faces=sorted([f for f in Split.faces if f.bounded],key=lambda f:-f.area)
            iv=sum(1e-8<v.p.x<1-1e-8 and 1e-8<v.p.y<1-1e-8 for v in Split.vertices)
            remaining=n-len(faces)
            for attempt in range(120):
                f=faces[int(rng.integers(min(5,len(faces))))]
                count=max(0,min(4,round((round(2.5*n)-iv)/remaining)-int(rng.integers(1,3))))
                if guarded(lambda face,path=False:split_background(face,path=bool(count),bends=count),f,bool(count)):
                    B.generation_trace.append(dict(split_type='background_split',bends=count))
                    return
            raise ValueError('frame_sector_padding_failed')
        dest = np.array(endpoint)
        d = dest - origin
        face = face_at(*(origin + .83*d))
        edge = edge_at(face, dest)
        start = Graph.Vector(*origin)
        end = Graph.Vector(*dest)
        nodes = []
        if tier == 'complex':
            normal = np.array([-d[1],d[0]]) / np.linalg.norm(d)
            for i, t in enumerate((.27,.51,.74)):
                nodes.append(Graph.Vector(*(origin+t*d+normal*(1 if d[0]>0 else -1)*(.012,-.070,.052)[i]*np.linalg.norm(d))))
        if len(Split.faces)==2:
            first = edge_at(face, origin)
            ok = Split.SplitFaceEEPath(face,first,edge,start,end,nodes) if nodes else Split.SplitFaceEE(face,first,start,edge,end)
        else:
            hub = vertex_at(origin)
            ok = Split.SplitFaceVEPath(face,hub,edge,end,nodes) if nodes else Split.SplitFaceVE(face,hub,edge,end)
        if not ok:raise ValueError('native_frame_hub_split_rejected')
        B.generation_trace.append(dict(split_type='frame_hub_split',endpoint=dest.tolist(),path=[[v.x,v.y] for v in nodes]))
    with transactions(), patch.object(B,'AddRandomFace',divide):
        return B.BuildRandomMap(n,1,1,seed)
