"""Native notch/corner-cut polygon with nine angles and a late larger angle."""
import numpy as np
from unittest.mock import patch
import BuildRandomMap as B,Split,Graph
from constructive_HK_contact_examples_Nov27 import face_at,edge_at,vertex_at

def make_map(seed,comparisons=8,*,vary_layout=False):
 rng=np.random.default_rng(seed);step=0;mirror=seed%2
 a=(.30,1);b=(.70,1);p=(.35,float(rng.uniform(.425,.44)));q=(.65,float(rng.uniform(.505,.52)));stop=(1,.40)
 left_trim=right_trim=.23
 if vary_layout:
  a=(float(rng.uniform(.15,.39)),1);b=(float(rng.uniform(.64,.91)),1)
  p=(float(rng.uniform(.18,.42)),float(rng.uniform(.30,.57)))
  q=(float(rng.uniform(.56,.80)),float(rng.uniform(.40,.68)))
  stop=(1,float(rng.uniform(.28,.56)))
  left_trim=float(rng.uniform(.14,.34));right_trim=float(rng.uniform(.13,.27))
 def tr(z):return (1-z[0],z[1]) if mirror else z
 def vec(z):return Graph.Vector(*tr(z))
 def locate(z):return face_at(*tr(z))
 def add(structure_complexity='current'):
  nonlocal step
  if step==0:
   f=locate((.5,.5));ok=Split.SplitFaceSameEdgePath(f,edge_at(f,tr(a)),vec(a),vec(b),[vec(p),vec(q)]);kind='SameEdgePath'
  elif step==1:
   f=locate((.5,.2));u,v=(0,left_trim),(left_trim,0);ok=Split.SplitFaceEE(f,edge_at(f,tr(u)),vec(u),edge_at(f,tr(v)),vec(v));kind='EE'
  elif step==2:
   f=locate((.8,.4));ok=Split.SplitFaceVE(f,vertex_at(tr(q)),edge_at(f,tr(stop)),vec(stop));kind='VE'
  else:
   f=locate((.5,.2));u,v=(1-right_trim,0),(1,right_trim);ok=Split.SplitFaceEE(f,edge_at(f,tr(u)),vec(u),edge_at(f,tr(v)),vec(v));kind='EE'
  if not ok:raise ValueError('Late-found native angle construction failed '+str(step))
  B.generation_trace.append({'split_type':kind,'sampling_policy':'native nine-angle notch with adjacent first/last comparison candidates'});step+=1
 # The second corner cut adds the ninth corner; omit it for fallback seven.
 count=5 if comparisons==8 else 4
 with patch.object(B,'AddRandomFace',add):return B.BuildRandomMap(count,1,1,seed)
