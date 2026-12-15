"""Native-only graded partitions for local feasibility, not a preferred dataset template."""
import numpy as np
from unittest.mock import patch
import BuildRandomMap as B,Split,Graph
from constructive_HK_contact_examples_Nov27 import face_at,edge_at,vertex_at

def make_map(seed,kind='centroid',category=None,n=12,crossed=7):
 rng=np.random.default_rng(seed);step=0;rotation=(2 if seed%2 else 0) if kind=='vertex_ray' else 0;bg=set();top=.4
 if kind in {'centroid','centroid_ray'}:widths=[.10,.08,.08,.09,.10,.15,.16,.24]
 elif kind=='line':widths=[.26]+[.74/(crossed-2)]*(crossed-2)
 else:widths=[.26]+[.74/7]*7
 if kind=='centroid_ray':
  tail=list(widths);rng.shuffle(tail);wide=tail.index(.24);tail[wide],tail[{'start':1,'middle':4,'last':7}.get(category,7)]=tail[{'start':1,'middle':4,'last':7}.get(category,7)],tail[wide];widths=tail
 cuts=list(np.cumsum(widths)[:-1]);bands=len(widths)
 def tr(p):
  x,y=p
  for _ in range(rotation):x,y=1-y,x
  return x,y
 def vec(p):return Graph.Vector(*tr(p))
 def locate(p):return face_at(*tr(p))
 def add(structure_complexity='current'):
  nonlocal step,bg
  kind_name='EE'
  if step==0:
   f=locate((.5,.5));a=(0,top);b=(1,top);ok=Split.SplitFaceEE(f,edge_at(f,tr(a)),vec(a),edge_at(f,tr(b)),vec(b));bg={locate((.5,.9))}
  elif step<bands:
   x=cuts[step-1];f=locate((x+.005,.2));a=(x,0);b=(x,top);ok=Split.SplitFaceEE(f,edge_at(f,tr(a)),vec(a),edge_at(f,tr(b)),vec(b))
  elif kind in {'line','vertex_ray'} and step==bands:
   f=locate((.12,.18));a=(0,.33);b=(.26,.07);ok=Split.SplitFaceEEPath(f,edge_at(f,tr(a)),edge_at(f,tr(b)),vec(a),vec(b),[vec((.07,.20)),vec((.19,.20))]);kind_name='EEPath'
  elif kind in {'line','vertex_ray'} and step in (bands+1,bands+2):
   first=step==bands+1;p=(.07,.20) if first else (.19,.20);q=(.12,.4) if first else (.22,.4);f=locate((.10,.3) if first else (.20,.3));ok=Split.SplitFaceVE(f,vertex_at(tr(p)),edge_at(f,tr(q)),vec(q));kind_name='VE'
  else:
   ok=False
   for _ in range(100):
    fs=[f for f in bg if f in Split.faces and f.area>.03]
    if not fs:break
    f=max(fs,key=lambda f:f.area);before=set(Split.faces);ok=B.RandomlySplitEE(f)
    if ok:bg.discard(f);bg.update(set(Split.faces)-before);break
  if not ok:raise ValueError('Graded band native split failed '+str(step))
  B.generation_trace.append({'split_type':kind_name,'sampling_policy':'graded native feasibility bands; layout warning retained'});step+=1
 with patch.object(B,'AddRandomFace',add):m=B.BuildRandomMap(n,1,1,seed)
 if kind=='centroid':
  xs=np.cumsum([0]+widths);m.c013_candidate_labels=[locate(((xs[i]+xs[i+1])/2,.2)).letter for i in range(1,bands)];m.c013_reference_label=locate((widths[0]/2,.2)).letter
 return m

def two_neighbor_line(seed,crossed=7):
 rng=np.random.default_rng(seed);step=0;cap=.36;cuts=[cap+j*(1-cap)/(crossed-1) for j in range(crossed-1)];center_y=.5+float(rng.uniform(-.02,.02))
 def vec(p):return Graph.Vector(*p)
 def add(structure_complexity='current'):
  nonlocal step
  if step<len(cuts):
   x=cuts[step];f=face_at(min(x+.005,.99),.5);a=(x,0);b=(x,1);ok=Split.SplitFaceEE(f,edge_at(f,a),vec(a),edge_at(f,b),vec(b));kind='EE'
  else:
   f=face_at(.12,.5);a=(0,center_y-.10);b=(0,center_y-.20);path=[(.13,center_y+.06),(.25,center_y)];ok=Split.SplitFaceSameEdgePath(f,edge_at(f,a),vec(a),vec(b),[vec(p) for p in path]);kind='SameEdgePath'
  if not ok:raise ValueError('Two-neighbor line split failed '+str(step))
  B.generation_trace.append({'split_type':kind,'sampling_policy':'native two-neighbor concave frame target'});step+=1
 with patch.object(B,'AddRandomFace',add):return B.BuildRandomMap(crossed+1,1,1,seed)
