"""Native interior triangular target, two neighbors and two crossed regions."""
from unittest.mock import patch
import numpy as np
import BuildRandomMap as B,Split,Graph
from constructive_HK_contact_examples_Nov27 import face_at,edge_at,vertex_at

def make_map(seed):
 step=0;rng=np.random.default_rng(seed);left=.38+rng.uniform(-.025,.025);right=.65+rng.uniform(-.02,.02);bottom=.29+rng.uniform(-.02,.02);top=.70+rng.uniform(-.02,.02);end=.52;cut=.85;tx=left+(end-left)*(cut-top)/(1-top)
 def vec(p):return Graph.Vector(*p)
 def add(structure_complexity='current'):
  nonlocal step
  if step==0:
   f=face_at(.5,.5);a=(end,0);b=(end,1);ok=Split.SplitFaceEEPath(f,edge_at(f,a),edge_at(f,b),vec(a),vec(b),[vec((left,bottom)),vec((right,.5)),vec((left,top))]);kind='EEPath'
  elif step==1:
   f=face_at(.2,.5);ok=Split.SplitFaceVV(f,vertex_at((left,bottom)),vertex_at((left,top)));kind='VV'
  elif step==2:
   f=face_at(.1,.8);a=(0,cut);b=(tx,cut);ok=Split.SplitFaceEE(f,edge_at(f,a),vec(a),edge_at(f,b),vec(b));kind='EE'
  else:
   f=face_at(.1,.95);a=(.20,cut);b=(.20,1);ok=Split.SplitFaceEE(f,edge_at(f,a),vec(a),edge_at(f,b),vec(b));kind='EE'
  if not ok:raise ValueError('Native direct-contact construction failed '+str(step))
  B.generation_trace.append({'split_type':kind,'sampling_policy':'C057 two-neighbor interior target with direct side locator'});step+=1
 with patch.object(B,'AddRandomFace',add):return B.BuildRandomMap(5,1,1,seed)
