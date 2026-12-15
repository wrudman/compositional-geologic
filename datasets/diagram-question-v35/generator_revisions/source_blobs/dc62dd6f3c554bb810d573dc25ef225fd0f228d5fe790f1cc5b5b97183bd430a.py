"""Target-specific native cores followed by guarded, task-local background padding."""
import math,importlib,numpy as np
from unittest.mock import patch
import BuildRandomMap as B,Split,Graph
from constructive_HK_contact_examples_Nov27 import face_at,edge_at
from trial_native_transactions_Dec11 import transactions
from protected_padding_v49_Dec14 import fixed_n

def equal_edges(seed,total):
 rng=np.random.default_rng(seed);count=total//2-1;left=.20+float(rng.uniform(-.015,.015));right=.8+float(rng.uniform(-.015,.015));top=.50;reserve=.62;step=0;tasks=[((0,top),(1,top),(.5,.2)),((left,0),(left,top),(.5,.2)),((right,0),(right,top),(.9,.2))]
 for y in np.linspace(0,top,count+1)[1:-1]:tasks.append(((left,float(y)),(right,float(y)),(.5,float(y)+.01)))
 tasks.append(((0,reserve),(1,reserve),(.5,.9)))
 def add(*a,**kw):
  nonlocal step
  a,b,probe=tasks[step];face=face_at(*probe)
  if not Split.SplitFaceEE(face,edge_at(face,a),Graph.Vector(*a),edge_at(face,b),Graph.Vector(*b)):raise ValueError('equal_edge_set_native_cut_rejected')
  B.generation_trace.append(dict(split_type='EE',sampling_policy='equal edge-neighbor sets with separate background',core_step=step));step+=1
 with patch.object(B,'AddRandomFace',add):return B.BuildRandomMap(len(tasks)+1,1,1,seed)

def triangle(seed):
 rng=np.random.default_rng(seed);phase=float(rng.uniform(0,2*math.pi));points=[(.5+.33*math.cos(a+phase),.5+.33*math.sin(a+phase)) for a in (0,1.7,4.0)];step=0
 def add(*a,**kw):
  nonlocal step
  pa,pb=points[step],points[(step+1)%3];dx,dy=pb[0]-pa[0],pb[1]-pa[1];face=face_at(.5,.5);hits=[]
  for e in face.edges:
   a,b=e.tail.p,e.head.p;ex,ey=b.x-a.x,b.y-a.y;den=ex*dy-ey*dx
   if abs(den)<1e-9:continue
   t=((pa[0]-a.x)*dy-(pa[1]-a.y)*dx)/den
   if 1e-7<t<1-1e-7:
    q=Graph.Vector(a.x+t*ex,a.y+t*ey);hits.append((q.x*dx+q.y*dy,e,q))
  hits.sort(key=lambda z:z[0])
  if len(hits)!=2 or not Split.SplitFaceEE(face,hits[0][1],hits[0][2],hits[1][1],hits[1][2]):raise ValueError('triangle_support_cut_rejected')
  B.generation_trace.append(dict(split_type='EE',sampling_policy='oblique triangular target support cuts'));step+=1
 with patch.object(B,'AddRandomFace',add):return B.BuildRandomMap(4,1,1,seed)

def make_map(seed,n,tier,request,variant=0):
 cid,p,f=[request[k] for k in ('condition_id','property_level','feature_level')];recipe=request['_core_recipe']
 if recipe=='equal_edge_sets':builder=lambda:equal_edges(seed,int(p))
 elif recipe=='widest':
  from constructive_pilot_widest_Dec04 import make_map as build
  builder=(lambda:triangle(seed)) if p==3 else lambda:build(seed,3 if p==6 else 7,'simple',int(p))
 elif recipe=='seven_lengths':
  from constructive_C107_strict_v49_Dec14 import make_map as build
  builder=lambda:build(seed,6)
 elif recipe=='crossed_counts':
  from constructive_C113_twenty_Dec04 import make_map as twenty
  from constructive_C113_reserved_background_Dec03 import make_map as other
  builder=(lambda:twenty(seed,8,bool(variant%2))) if p==20 else lambda:other(seed,int(p),8 if p==16 else 5)
 elif recipe=='two_boundary_counts':
  from constructive_upper_counts_Dec04 import make_map as build
  builder=lambda:build(seed,pieces=2,total=int(p),n=3,asymmetric=bool(variant%2),varied_turns=True,target_top=.65)
 elif recipe=='late_angle':
  from constructive_C063_late_found_Dec04 import make_map as build
  builder=lambda:build(seed,8)
 elif recipe=='degree_chain':
  from constructive_degree_chain_Dec13 import make_map as build
  builder=lambda:build(seed,min(n,8 if p<=4 else 10),'simple')
 else:raise ValueError('unknown_broad_core_recipe')
 return fixed_n(builder,n,seed,tier,request)
