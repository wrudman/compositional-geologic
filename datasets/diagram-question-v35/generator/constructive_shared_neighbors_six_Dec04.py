"""Native EE/EEPath/VVPath constructions with five shared neighbors."""
from unittest.mock import patch
import numpy as np
import BuildRandomMap as B,Split,Graph
from constructive_HK_contact_examples_Nov27 import face_at,edge_at,vertex_at

def build(seed,point_only=True,extra=5,contact_heights=None,shared_count=6,mismatch=False):
 rng=np.random.default_rng(seed);step=0
 left,right=(.25,.75) if point_only else (.18,.82)
 ys=contact_heights if contact_heights is not None else list(np.linspace(.15,.83,shared_count))
 def vec(p):return Graph.Vector(*p)
 def add(structure_complexity='current'):
  nonlocal step
  if step<2:
   x=left if step==0 else right;f=face_at(.5,.5);a=(x,0);b=(x,1);ok=Split.SplitFaceEE(f,edge_at(f,a),vec(a),edge_at(f,b),vec(b));kind='EE'
  elif point_only and step<2+2*shared_count:
   i=(step-2)//2;y=ys[i];a=(left,y);b=(right,y);bend=(.5+rng.uniform(-.002,.002),y+(-(.035 if shared_count>=6 else .045) if step%2==0 else (.035 if shared_count>=6 else .045)));f=face_at(.5,y if step%2==0 else y+.025)
   if step%2==0:ok=Split.SplitFaceEEPath(f,edge_at(f,a),edge_at(f,b),vec(a),vec(b),[vec(bend)]);kind='EEPath'
   else:ok=Split.SplitFaceVVPath(f,vertex_at(a),vertex_at(b),[vec(bend)]);kind='VVPath'
  elif not point_only and step<shared_count+1:
   y=list(np.linspace(.10,.50,shared_count-1))[step-2];a=(left,y);b=(right,y);f=face_at(.5,y);ok=Split.SplitFaceEE(f,edge_at(f,a),vec(a),edge_at(f,b),vec(b));kind='EE'
  elif mismatch and not point_only and step==shared_count+1:
   f=face_at(.1,.25);p=(left,.5);q=(0,.5);ok=Split.SplitFaceVE(f,vertex_at(p),edge_at(f,q),vec(q));kind='VE'
  elif step==(2+2*shared_count if point_only else shared_count+1+int(mismatch)):
   f=face_at(.1,.9) if point_only else face_at(.5,.95);a=(0,.4) if point_only else (.23,1);b=(.20,1) if point_only else (.77,1);path=[(.1,.55)] if point_only else [(.26,.58),(.74,.58)];ok=Split.SplitFaceEEPath(f,edge_at(f,a),edge_at(f,b),vec(a),vec(b),[vec(p) for p in path]) if point_only else Split.SplitFaceSameEdgePath(f,edge_at(f,a),vec(a),vec(b),[vec(p) for p in path]);kind='EEPath'
  else:
   candidates=[f for f in Split.faces if f.bounded and (all(v.p.x<=.201 and v.p.y>=.399 for v in f.vertices) if point_only else all(.18<v.p.x<.82 and v.p.y>=.579 for v in f.vertices))]
   ok=False;kind='EE'
   for _ in range(100):
    if not candidates:break
    f=max(candidates,key=lambda f:f.area);ok=B.RandomlySplitEE(f)
    if ok:break
  if not ok:raise ValueError('Native common-neighbor split failed '+str(step))
  B.generation_trace.append({'split_type':kind,'sampling_policy':'five common point neighbors' if point_only else 'five common edge neighbors'});step+=1
 count=(3+2*shared_count if point_only else shared_count+2)+extra
 with patch.object(B,'AddRandomFace',add):return B.BuildRandomMap(count,1,1,seed)
