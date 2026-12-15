"""Native source edges above a convex target for three parallel cuts."""
import numpy as np
from unittest.mock import patch
import BuildRandomMap as B,Graph,Split
from constructive_HK_contact_examples_Nov27 import face_at,edge_at
from trial_guarded_background_Dec11 import split_background as default_background
from trial_native_transactions_Dec11 import guarded
from contact_background_proposals_Dec11 import split_background as propose_background
from trial_native_transactions_Dec11 import transactions

def make_map(seed,n,tier):
 rng=np.random.default_rng(seed);step=0;cut=.38;
 def split_background(face,path=False):
  if n==8:return guarded(lambda face,path=False:propose_background(face,path=True,bends=4),face,True)
  return default_background(face,path=path)
 xs=np.array([.15,.35,.60])+rng.uniform(-.008,.008,3)
 def vec(p):return Graph.Vector(*p)
 def add(structure_complexity='current'):
  nonlocal step
  if step<4:
   if step==0:f=face_at(.5,.5);a=(0,cut);b=(1,cut)
   else:
    x=float(xs[step-1]);f=face_at(x+.02,.8);a=(x,cut);b=(x,1)
   ok=Split.SplitFaceEE(f,edge_at(f,a),vec(a),edge_at(f,b),vec(b))
  else:
   target=face_at(.5,.2);ok=False
   for _ in range(120):
    fs=sorted([f for f in Split.faces if f.bounded and f is not target and f.area>.018],key=lambda f:-f.area)
    if not fs:break
    f=fs[0] if rng.random()<.8 else fs[int(rng.integers(len(fs)))];ok=split_background(f,path=tier=='complex' and rng.random()<.8)
    if ok:break
  if not ok:raise ValueError('Native parallel-cut background split failed '+str(step))
  B.generation_trace.append({'split_type':'EE','sampling_policy':'convex target with three external parallel source lines'});step+=1
 with transactions(),patch.object(B,'AddRandomFace',add):return B.BuildRandomMap(n,1,1,seed)
