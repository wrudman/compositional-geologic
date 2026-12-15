"""Native convex cores with deliberately separated shared-edge lengths."""
import math,numpy as np
from unittest.mock import patch
import BuildRandomMap as B,Split,Graph
from constructive_HK_contact_examples_Nov27 import face_at
from trial_native_transactions_Dec11 import transactions
from existing_map_padding_v22_Dec13 import pad_existing

def make_map(seed,n,tier,request,variant=0):
 rng=np.random.default_rng(seed);k=int(request['property_level'])
 if k not in (4,6):raise ValueError('ranked_boundary_core_supports_4_or_6')
 gaps=np.array([.18,.32,.55,.88,1.35] if k==6 else [.35,.75,1.45]);gaps*=float(rng.uniform(.93,1.05));gaps=np.r_[gaps,2*math.pi-sum(gaps)];rng.shuffle(gaps)
 for _ in range(40):
  if min(gaps[j]+gaps[(j+1)%k] for j in range(k))>=.66:break
  rng.shuffle(gaps)
 angles=np.r_[0,np.cumsum(gaps)[:-1]]+float(rng.uniform(0,2*math.pi));radius=float(rng.uniform(.32,.39));center=np.array([.5,.5])+rng.uniform(-.035,.035,2);points=[center+radius*np.array([math.cos(a),math.sin(a)]) for a in angles];probe=np.mean(points,axis=0);order=list(range(k));rng.shuffle(order);step=0
 def add(*args,**kwargs):
  nonlocal step
  j=order[step];pa,pb=points[j],points[(j+1)%k];d=pb-pa;face=face_at(*probe);hits=[]
  for e in face.edges:
   a=np.array([e.tail.p.x,e.tail.p.y]);v=np.array([e.head.p.x-e.tail.p.x,e.head.p.y-e.tail.p.y]);den=v[0]*d[1]-v[1]*d[0]
   if abs(den)<1e-10:continue
   t=((pa[0]-a[0])*d[1]-(pa[1]-a[1])*d[0])/den
   if 1e-7<t<1-1e-7:
    z=a+t*v;hits.append((float(np.dot(z,d)),e,Graph.Vector(*z)))
  hits.sort(key=lambda a:a[0])
  if len(hits)!=2:raise ValueError('ranked_boundary_cut_has_no_two_interior_hits')
  if not Split.SplitFaceEE(face,hits[0][1],hits[0][2],hits[1][1],hits[1][2]):raise ValueError('native_ranked_boundary_cut_rejected')
  B.generation_trace.append(dict(split_type='EE',sampling_policy='convex shared-length core; native support-line cuts',support_index=j));step+=1
 with transactions(),patch.object(B,'AddRandomFace',add):core=B.BuildRandomMap(k+1,1,1,seed)
 return pad_existing(core,n,seed,tier,request)
