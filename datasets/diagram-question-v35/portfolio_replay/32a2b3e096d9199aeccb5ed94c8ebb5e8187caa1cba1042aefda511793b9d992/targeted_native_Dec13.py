"""Fixed-N native proposal portfolio for missing settings; validators stay unchanged."""
import numpy as np
from unittest.mock import patch
import BuildRandomMap as B, Split
from trial_native_transactions_Dec11 import transactions, guarded
from contact_background_proposals_Dec11 import split_background

def fixed_n(builder,n,seed,tier):
 original=B.BuildRandomMap
 rng=np.random.default_rng(seed)
 def build(core_n,*args,**kwargs):
  if core_n>n:raise ValueError('directed_core_exceeds_requested_N')
  core_add=B.AddRandomFace;steps=0
  def add(*a,**kw):
   nonlocal steps
   if steps<core_n-1:
    core_add(*a,**kw);steps+=1;return
   for attempt in range(100):
    faces=sorted([f for f in Split.faces if f.bounded],key=lambda f:-f.area)[:6]
    face=faces[int(rng.integers(len(faces)))]
    path=tier=='complex' and rng.random()<.85
    def proposal(f,path=False):return split_background(f,path=path,bends=int(rng.integers(2,5)))
    if guarded(proposal,face,path):
     B.generation_trace.append({'split_type':'EEPath' if path else 'EE','sampling_policy':'targeted native background; independent angles'})
     steps+=1;return
   raise ValueError('directed_background_proposal_limit')
  with patch.object(B,'AddRandomFace',add):return original(n,*args,**kwargs)
 with transactions(),patch.object(B,'BuildRandomMap',build):return builder()

def constructor(seed,n,tier,r,i,fallback):
 cid,p,f=r['condition_id'],r['property_level'],r['feature_level'];variant=(i-10003)//10
 builder=None;mode=None
 if cid=='C-099' and p==6 and f in (4,7):
  from constructive_C099_six_controlled_Dec04 import make_map
  builder=lambda:make_map(seed,int(f),variant%4);mode='controlled_line_point_contacts'
 elif cid=='C-120' and p==6 and f in (4,6):
  from constructive_C120_six_none_partial_Dec04 import make_map
  builder=lambda:make_map(seed,int(f),variant%3);mode='controlled_line_edge_contacts'
 elif cid=='C-057' and f==2:
  from constructive_C057_two_all_Dec04 import make_map
  builder=lambda:make_map(seed,int(p));mode='two_neighbor_line_core'
 elif cid=='C-057' and variant%2==0:
  from constructive_C057_none_Dec04 import make_map
  builder=lambda:make_map(seed,int(p),max(-2,min(3,int(f)-4)));mode='remote_crossing_core'
 elif cid in {'C-006','C-079','C-080','C-081','C-060'}:
  from constructive_varied_junction_Dec04 import star_contacts
  sectors=min(n-1,max(7,int(f or p)+2))
  if sectors<7:return fallback(seed,n,tier,r,i)
  builder=lambda:star_contacts(seed,sectors,True);mode='variable_junction_core'
 if builder is None:return fallback(seed,n,tier,r,i)
 return fixed_n(builder,n,seed,tier),mode
