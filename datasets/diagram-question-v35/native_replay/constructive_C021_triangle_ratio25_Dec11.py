"""Protect a readable obtuse triangle; fill the remainder with oblique native cuts."""
import numpy as np
from unittest.mock import patch
import BuildRandomMap as B,Graph,Split
from constructive_HK_contact_examples_Nov27 import face_at,edge_at
from trial_native_transactions_Dec11 import transactions,guarded,validate_active
from contact_background_proposals_Dec11 import split_background

def make_map(seed,n=8):
 rng=np.random.default_rng(seed);step=0;target=None
 def add(structure_complexity='current'):
  nonlocal step,target
  if step==0:
   f=face_at(.5,.5);a=(0,.08);b=(0,.92);apex=Graph.Vector(float(rng.uniform(.23,.28)),.5+float(rng.uniform(-.01,.01)))
   if not Split.SplitFaceSameEdgePath(f,edge_at(f,a),Graph.Vector(*a),Graph.Vector(*b),[apex]):raise ValueError('triangle_core_rejected')
   if not validate_active():raise ValueError('triangle_core_topology')
   target=face_at(.08,.5)
  else:
   ok=False
   for attempt in range(160):
    fs=sorted([f for f in Split.faces if f.bounded and f is not target],key=lambda f:-f.area)[:3];f=fs[0] if attempt<12 else fs[int(rng.integers(len(fs)))];path=rng.random()<.85;bends=2 if rng.random()<.8 else 3
    if guarded(lambda face,path=False:split_background(face,path=path,bends=bends),f,path):ok=True;break
   if not ok:raise ValueError('protected_triangle_background_limit')
  B.generation_trace.append({'split_type':'EEPath','sampling_policy':'protected obtuse triangle plus independent oblique background'});step+=1
 with transactions(),patch.object(B,'AddRandomFace',add):return B.BuildRandomMap(n,1,1,seed)
