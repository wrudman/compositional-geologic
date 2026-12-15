"""Native eight-region centroid-distance control with one optional bent interface."""
import numpy as np
from unittest.mock import patch
import BuildRandomMap as B,Graph,Split
from constructive_HK_contact_examples_Nov27 import face_at,edge_at

def make_map(seed,tier='simple'):
 rng=np.random.default_rng(seed);widths=np.array([.10,.08,.08,.09,.10,.15,.16,.24]);cuts=np.cumsum(widths)[:-1];step=0
 # Native input jitter keeps varied geometry without changing the graded order.
 cuts[:-1]+=rng.uniform(-.002,.002,len(cuts)-1)
 def vec(p):return Graph.Vector(*p)
 def add(structure_complexity='current'):
  nonlocal step
  x=float(cuts[step]);f=face_at(min(x+.02,.99),.5);a=(x,0);b=(x,1)
  path=[(x+.095,.28),(x-.095,.72)] if tier=='complex' and step==6 else None
  ok=Split.SplitFaceEEPath(f,edge_at(f,a),edge_at(f,b),vec(a),vec(b),[vec(p) for p in path]) if path else Split.SplitFaceEE(f,edge_at(f,a),vec(a),edge_at(f,b),vec(b))
  if not ok:raise ValueError('Graded centroid-strip native split failed '+str(step))
  B.generation_trace.append({'split_type':'EEPath' if path else 'EE','sampling_policy':'graded full-height native centroid strips'});step+=1
 with patch.object(B,'AddRandomFace',add):return B.BuildRandomMap(8,1,1,seed)
