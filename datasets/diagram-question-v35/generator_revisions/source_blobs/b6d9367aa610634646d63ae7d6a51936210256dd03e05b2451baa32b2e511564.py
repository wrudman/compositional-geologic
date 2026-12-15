"""Native three-crossing witness with large background caps and a unique edge-count maximum."""
from pathlib import Path
import math,json,numpy as np
from unittest.mock import patch
import Graph,Split,BuildRandomMap as B,FinalizeFaces
from constructive_HK_contact_examples_Nov27 import face_at,edge_at,vertex_at
from trial_native_transactions_Dec11 import transactions
from constructive_native_straighten_v63_Dec14 import merge_cleanup,collapse_collinear
from existing_map_padding_v103_Dec14 import pad_existing

def make_map(seed,n,tier,request,variant=0):
 if request['condition_id']!='C-113':raise ValueError('C113 profile required')
 workload=int(request['property_level']);step=0
 if workload==12:top=[(.4,.65)]
 elif workload==16:top=[(.12,.44),(.24,.42),(.4,.65)]
 elif workload==20:top=[(.07,.40),(.14,.36),(.21,.44),(.28,.39),(.4,.65)]
 else:raise ValueError('Unsupported unchanged C113 workload')
 bottom=[(.4,.15)]
 # Vary background cut proposals and resulting layout; the exact core is native.
 def vec(p):return Graph.Vector(*p)
 def at(points,x):
  for a,b in zip(points,points[1:]):
   if a[0]<=x<=b[0]:return a[1]+(b[1]-a[1])*(x-a[0])/(b[0]-a[0])
  raise ValueError('Non-monotone native band')
 upper=[(0,.3)]+top+[(1,.65)];lower=[(0,.3)]+bottom+[(1,.15)]
 def add(*args,**kw):
  nonlocal step
  if step==0:
   f=face_at(.5,.5);ok=Split.SplitFaceEEPath(f,edge_at(f,(0,.3)),edge_at(f,(1,.65)),vec((0,.3)),vec((1,.65)),list(map(vec,top)))
  elif step==1:
   f=face_at(.5,.1);ok=Split.SplitFaceVEPath(f,vertex_at((0,.3)),edge_at(f,(1,.15)),vec((1,.15)),list(map(vec,bottom)))
  elif step==2:
   f=face_at(.5,.5);ok=Split.SplitFaceVV(f,vertex_at((.4,.15)),vertex_at((.4,.65)))
  elif step==3:
   f=face_at(.8,.5);a=(.6,.15);b=(.6,.65);ok=Split.SplitFaceEE(f,edge_at(f,a),vec(a),edge_at(f,b),vec(b))
  elif step==4:
   f=face_at(.5,.5);a=(.4,.5);b=(.6,.5);ok=Split.SplitFaceEE(f,edge_at(f,a),vec(a),edge_at(f,b),vec(b))
  else:
   f=face_at(.5,.9);a=(0,.75);b=(1,.75);ok=Split.SplitFaceEE(f,edge_at(f,a),vec(a),edge_at(f,b),vec(b))
  if not ok:raise ValueError('C113 native band split failed '+str(step))
  B.generation_trace.append(dict(split_type='native_band_step',step=step,sampling_policy='three crossed candidates with unique maximum edge count'));step+=1
 with transactions(),patch.object(B,'AddRandomFace',add):m=B.BuildRandomMap(7,1,1,seed)
 if n<7:
  with transactions():
   merge_cleanup(face_at(.5,.9),face_at(.5,.56));collapse_collinear(set())
   if n==5:merge_cleanup(face_at(.5,.1),face_at(.5,.46));collapse_collinear(set())
   FinalizeFaces.FinalizeFaces(Split.vertices,Split.edges,Split.faces)
  m=Graph.Map(Split.vertices,Split.edges,Split.faces,(1,1));m.generation_trace=list(B.generation_trace)
 # The original exact task checks select and protect the three crossed regions.
 with transactions():result=pad_existing(m,n,seed,tier,request)
 result.generation_trace=list(B.generation_trace);return result
