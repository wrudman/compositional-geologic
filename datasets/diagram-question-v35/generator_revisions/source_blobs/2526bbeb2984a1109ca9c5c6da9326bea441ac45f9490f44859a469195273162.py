"""Prescribed native gap and lens refinements for high-IV equal point-neighbor sets."""
from pathlib import Path
import numpy as np,math
from unittest.mock import patch
import Graph,Split,BuildRandomMap as B,FinalizeFaces
from constructive_shared_neighbors_v112_Dec14 import build
from constructive_HK_contact_examples_Nov27 import face_at,vertex_at
from constructive_native_straighten_v63_Dec14 import merge_cleanup
from native_collinear_cleanup_v73_Dec14 import collapse_collinear
from trial_native_transactions_Dec11 import transactions
from existing_map_padding_v103_Dec14 import pad_existing

def make_map(seed,n,tier,request,variant=0):
 if request['condition_id']!='C-102' or request['property_level']!=12 or request.get('_target_category')!='"Yes"' or tier!='complex' or n<15:raise ValueError('prescribed_equal_lenses_profile_required')
 ys=list(np.linspace(.12,.88,6))
 with transactions():m=build(seed,True,0,ys,6)
 protected={vertex_at((x,y)).num for x in (.25,.75) for y in ys}
 with transactions():
  for x,probe,offset in [(.25,.1,-.028),(.75,.9,.028)]:
   for lo,hi in zip(ys,ys[1:]):
    midpoint=(lo+hi)/2;a=face_at(probe,midpoint);b=face_at(.5,midpoint);merged=merge_cleanup(a,b);collapse_collinear(protected);va=vertex_at((x,lo));vb=vertex_at((x,hi));nodes=[Graph.Vector(x+offset,midpoint)]
    if not Split.SplitFaceVVPath(merged,va,vb,nodes):raise ValueError('native_equal_set_gap_refinement_failed')
    B.generation_trace.append(dict(split_type='native_union_then_VVPath',sampling_policy='point-neighbor-preserving gap refinement',nodes=[[p.x,p.y] for p in nodes]));FinalizeFaces.FinalizeFaces(Split.vertices,Split.edges,Split.faces)
  wanted=38 if n<=17 else 39 if n==18 else 40
  # A later three-bend cap adds three IV without changing the point-neighbor sets.
  if n>=16:wanted=round(2.5*n)-2*(n-16)-3
  iv=lambda:sum(1e-8<v.p.x<1-1e-8 and 1e-8<v.p.y<1-1e-8 for v in Split.vertices)
  for j in range(5):
   if iv()>=wanted:break
   y=ys[j];a=face_at(.5,y);b=face_at(.5,(y+ys[j+1])/2);merged=merge_cleanup(a,b);collapse_collinear(protected);va=vertex_at((.25,y));vb=vertex_at((.75,y));nodes=[Graph.Vector(.35,y+.06),Graph.Vector(.65,y+.06)]
   if not Split.SplitFaceVVPath(merged,va,vb,nodes):raise ValueError('native_equal_set_arch_refinement_failed')
   B.generation_trace.append(dict(split_type='native_union_then_VVPath',sampling_policy='point-neighbor-preserving two-corner lens arch',nodes=[[p.x,p.y] for p in nodes]));FinalizeFaces.FinalizeFaces(Split.vertices,Split.edges,Split.faces)
  if iv()!=wanted:raise ValueError('native_equal_set_core_IV_target_not_met')
  if n>=16:
   a=(0,.30);b=(.18,0);f=face_at(.05,.1)
   from constructive_HK_contact_examples_Nov27 import edge_at
   dx,dy=b[0]-a[0],b[1]-a[1];length=math.hypot(dx,dy);nodes=[Graph.Vector(a[0]+dx*t-dy/length*.03*(-1)**j,a[1]+dy*t+dx/length*.03*(-1)**j) for j,t in enumerate((.25,.5,.75))]
   if not Split.SplitFaceEEPath(f,edge_at(f,a),edge_at(f,b),Graph.Vector(*a),Graph.Vector(*b),nodes):raise ValueError('native_equal_set_outer_cap_failed')
   B.generation_trace.append(dict(split_type='EEPath',sampling_policy='native exterior cap retaining all six shared point neighbors',nodes=[[p.x,p.y] for p in nodes]));FinalizeFaces.FinalizeFaces(Split.vertices,Split.edges,Split.faces)
 m=Graph.Map(Split.vertices,Split.edges,Split.faces,(1,1));m.generation_trace=list(B.generation_trace)
 with transactions():return pad_existing(m,n,seed,tier,request)
