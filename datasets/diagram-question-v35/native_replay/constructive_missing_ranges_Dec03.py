"""Native constructions for rare in-range neighbor conditions."""
from unittest.mock import patch
import math,numpy as np
import BuildRandomMap as B,Split,Graph
from constructive_HK_contact_examples_Nov27 import face_at,edge_at,vertex_at

def equal_edges(seed,n=17):
 step=0;rng=np.random.default_rng(seed)
 def add(structure_complexity='current'):
  nonlocal step
  kind='EE'
  if step==0:f=face_at(.5,.5);a=(0,.5);b=(1,.5)
  elif step==1:f=face_at(.5,.2);a=(.18,0);b=(.18,.5)
  elif step==2:f=face_at(.5,.2);a=(.82,0);b=(.82,.5)
  elif step<6:
   y=[.125,.25,.375][step-3];f=face_at(.5,y);a=(.18,y);b=(.82,y)
  elif step==6:f=face_at(.5,.8);a=(0,.65);b=(1,.65)
  else:
   ok=False
   for _ in range(100):
    fs=[f for f in Split.faces if f.bounded and f.area>.04001 and min(v.p.y for v in f.vertices)>=.65-1e-8]
    if not fs:raise ValueError('No eligible separated background')
    f=fs[int(rng.integers(len(fs)))];ok=B.RandomlySplitEEPath(f,'current') if step%3==0 else B.RandomlySplitEE(f)
    if ok:kind=B.last_successful_split['split_type'];break
   if not ok:raise ValueError('Background split failed')
   B.generation_trace.append({'split_type':kind,'sampling_policy':'C123 separate upper background'});step+=1;return
  ok=Split.SplitFaceEE(f,edge_at(f,a),Graph.Vector(*a),edge_at(f,b),Graph.Vector(*b))
  if not ok:raise ValueError('Equal edge-neighbor split failed')
  B.generation_trace.append({'split_type':kind,'sampling_policy':'C123 five common neighbors'});step+=1
 with patch.object(B,'AddRandomFace',add):return B.BuildRandomMap(n,1,1,seed)

def equal_points(seed,n=17):
 from constructive_equal_neighbor_sets_Dec03 import build
 # Original 13-face core, plus cuts at top/bottom of both target columns.
 original=B.AddRandomFace; original_build=B.BuildRandomMap
 def intercepted_build(count,*args,**kwargs):
  core_add=B.AddRandomFace;counter=0
  def add(structure_complexity='current'):
   nonlocal counter
   if counter<12:core_add(structure_complexity)
   else:
    side=(counter-12)//2;y=.09 if counter%2==0 else .91;left,right=(0,.25) if side==0 else (.75,1);f=face_at((left+right)/2,.05 if y<.5 else .95);a=(left,y);b=(right,y)
    ok=Split.SplitFaceEE(f,edge_at(f,a),Graph.Vector(*a),edge_at(f,b),Graph.Vector(*b))
    if not ok:raise ValueError('Separated target-column corner split failed')
    B.generation_trace.append({'split_type':'EE','sampling_policy':'C102 added target-column corners'})
   counter+=1
  with patch.object(B,'AddRandomFace',add):return original_build(n,*args,**kwargs)
 with patch.object(B,'BuildRandomMap',intercepted_build):return build(seed,True,0,contact_heights=[.17,.335,.5,.665,.83])

def star_contacts(seed,sectors=7,truncate=True):
 rng=np.random.default_rng(seed);phase=0;center=(.5,.5);angles=[(i*2*math.pi/sectors)+(.34+(-.16 if i<4 else .16) if sectors==8 else .22) for i in range(sectors)]
 def vec(p):return Graph.Vector(*p)
 def edgepoint(t):
  dx,dy=math.cos(t),math.sin(t);scale=.5/max(abs(dx),abs(dy));return (.5+scale*dx,.5+scale*dy)
 def point(t,d):return (.5+d*math.cos(t),.5+d*math.sin(t))
 def add(structure_complexity='current'):
  nonlocal phase
  if phase==0:
   f=face_at(.5,.5);a,b=edgepoint(angles[0]),edgepoint(angles[3]);ok=Split.SplitFaceEEPath(f,edge_at(f,a),edge_at(f,b),vec(a),vec(b),[vec(center)]);kind='EEPath'
  elif phase<=sectors-2:
   j=[i for i in range(sectors) if i not in (0,3)][phase-1];t=angles[j];p=edgepoint(t);f=face_at(*point(t,.12));ok=Split.SplitFaceVE(f,vertex_at(center),edge_at(f,p),vec(p));kind='VE'
  else:
   t0,t1=angles[0],angles[1];f=face_at(*point((t0+t1)/2,.15));a,b=point(t0,.32),point(t1,.32);bend=point((t0+t1)/2,.38);ok=Split.SplitFaceEEPath(f,edge_at(f,a),edge_at(f,b),vec(a),vec(b),[vec(bend)]);kind='EEPath'
  if not ok:raise ValueError('Star contact split failed '+str(phase))
  B.generation_trace.append({'split_type':kind,'sampling_policy':'C098 shared-point angular fan'});phase+=1
 with patch.object(B,'AddRandomFace',add):return B.BuildRandomMap(sectors+(1 if truncate else 0),1,1,seed)

def unequal_edges(seed):
 step=0
 def add(structure_complexity='current'):
  nonlocal step
  if step<4:
   x=[.2,.4,.6,.8][step];f=face_at(.95,.5);a=(x,0);b=(x,1)
  else:
   y=[.25,.5,.75][step-4];f=face_at(.5,y);a=(.4,y);b=(.6,y)
  ok=Split.SplitFaceEE(f,edge_at(f,a),Graph.Vector(*a),edge_at(f,b),Graph.Vector(*b))
  if not ok:raise ValueError('Unequal edge-neighbor split failed')
  B.generation_trace.append({'split_type':'EE','sampling_policy':'C123 overlapping unequal sets'});step+=1
 with patch.object(B,'AddRandomFace',add):return B.BuildRandomMap(8,1,1,seed)

def three_contacts(seed):
 step=0;ys=[.3,.7];xs=[.44,.30]
 def add(structure_complexity='current'):
  nonlocal step
  if step==0:
   f=face_at(.7,.5);a=(.37,0);b=(.37,1);ok=Split.SplitFaceEEPath(f,edge_at(f,a),edge_at(f,b),Graph.Vector(*a),Graph.Vector(*b),[Graph.Vector(x,y) for x,y in zip(xs,ys)]);kind='EEPath'
  elif step<=4:
   i=(step-1)//2;y=ys[i];x=xs[i];delta=-.10 if step%2 else .10;p=(0,y+delta);f=face_at(x*.5,y);ok=Split.SplitFaceVE(f,vertex_at((x,y)),edge_at(f,p),Graph.Vector(*p));kind='VE'
  else:
   f=face_at(.1,.1);p=(0,.12);ok=Split.SplitFaceVE(f,vertex_at((.37,0)),edge_at(f,p),Graph.Vector(*p));kind='VE'
  if not ok:raise ValueError('Three-contact split failed')
  B.generation_trace.append({'split_type':kind,'sampling_policy':'C097 three contact vertices'});step+=1
 with patch.object(B,'AddRandomFace',add):return B.BuildRandomMap(7,1,1,seed)

def reserved_extension(seed,n=17,three_crossed=False,eight_corners=False):
 """Keep the source/path below a background band; use native splits only."""
 rng=np.random.default_rng(seed);step=0;angle=(seed%8);height=.55
 def t(p):
  x,y=p
  for _ in range(angle%4):x,y=1-y,x
  if angle>=4:x=1-x
  return x,y
 def vec(p):return Graph.Vector(*t(p))
 def locate(p):return face_at(*t(p))
 def edge(f,p):return edge_at(f,t(p))
 def inverse(p):
  x,y=p
  if angle>=4:x=1-x
  for _ in range(angle%4):x,y=y,1-x
  return x,y
 def add(structure_complexity='current'):
  nonlocal step
  path=[];kind='EE'
  if step==0:f=locate((.5,.4));a=(0,height);b=(1,height)
  elif step==1:
   f=locate((.5,.2));a=(.3,0);b=(.7,height);path=[(.2,.12),(.3,.25),(.7,.25),(.82,.42)] if eight_corners else [(.3,.25),(.7,.25)];kind='EEPath'
  elif step==2 and three_crossed:f=locate((.1,.25));a=(0,.10);b=(.45,height)
  elif step==(3 if three_crossed else 2):f=locate((.5,.8));a=(0,.65);b=(1,.65)
  else:
   ok=False
   for _ in range(140):
    fs=[f for f in Split.faces if f.bounded and f.area>.040001 and min(inverse((v.p.x,v.p.y))[1] for v in f.vertices)>=.65-1e-8]
    if not fs:raise ValueError('Reserved background exhausted')
    f=max(fs,key=lambda f:f.area);ok=B.RandomlySplitEEPath(f,'current') if step%4==0 else B.RandomlySplitEE(f)
    if ok:B.generation_trace.append(dict(B.last_successful_split,sampling_policy='reserved extension background'));step+=1;return
   raise ValueError('Reserved background splitting failed')
  ok=Split.SplitFaceEEPath(f,edge(f,a),edge(f,b),vec(a),vec(b),[vec(p) for p in path]) if path else Split.SplitFaceEE(f,edge(f,a),vec(a),edge(f,b),vec(b))
  if not ok:raise ValueError('Reserved source split failed '+str(step))
  B.generation_trace.append({'split_type':kind,'sampling_policy':'reserved extension core'});step+=1
 with patch.object(B,'AddRandomFace',add):return B.BuildRandomMap(n,1,1,seed)

def four_contacts(seed):
 """Eight regions, eight target corners and four distinct point contacts."""
 step=0;ys=[.35,.65];xs=[.35,.35]
 def add(structure_complexity='current'):
  nonlocal step
  if step==0:
   f=face_at(.8,.5);a=(.8,0);b=(.8,1);path=[(.5,.15),(.35,.35),(.35,.65),(.5,.85)];ok=Split.SplitFaceEEPath(f,edge_at(f,a),edge_at(f,b),Graph.Vector(*a),Graph.Vector(*b),[Graph.Vector(*p) for p in path]);kind='EEPath'
  elif step<=4:
   i=(step-1)//2;y=ys[i];delta=-.10 if step%2 else .10;p=(0,y+delta);f=face_at(.15,y);ok=Split.SplitFaceVE(f,vertex_at((.35,y)),edge_at(f,p),Graph.Vector(*p));kind='VE'
  else:
   bottom=step==5;v=(.8,0 if bottom else 1);p=(.08,.25+.10*.08/.35) if bottom else (.08,.75-.10*.08/.35);f=face_at(.1,.1 if bottom else .9);ok=Split.SplitFaceVE(f,vertex_at(v),edge_at(f,p),Graph.Vector(*p));kind='VE'
  if not ok:raise ValueError('Four-contact split failed '+str(step))
  B.generation_trace.append({'split_type':kind,'sampling_policy':'four distinct point contacts in eight regions'});step+=1
 with patch.object(B,'AddRandomFace',add):return B.BuildRandomMap(8,1,1,seed)

def convex_three_contacts(seed):
 step=0;ys=[.3,.7];xs=[.30,.28]
 def add(structure_complexity='current'):
  nonlocal step
  if step==0:
   f=face_at(.7,.5);a=(.5,0);b=(.5,1);ok=Split.SplitFaceEEPath(f,edge_at(f,a),edge_at(f,b),Graph.Vector(*a),Graph.Vector(*b),[Graph.Vector(x,y) for x,y in zip(xs,ys)]);kind='EEPath'
  elif step<=4:
   i=(step-1)//2;y=ys[i];x=xs[i];delta=-.10 if step%2 else .10;p=(0,y+delta);f=face_at(x*.5,y);ok=Split.SplitFaceVE(f,vertex_at((x,y)),edge_at(f,p),Graph.Vector(*p));kind='VE'
  else:
   f=face_at(.1,.1);p=(.08,.2+.1*.08/.30);ok=Split.SplitFaceVE(f,vertex_at((.5,0)),edge_at(f,p),Graph.Vector(*p));kind='VE'
  if not ok:raise ValueError('Convex three-contact split failed '+str(step))
  B.generation_trace.append({'split_type':kind,'sampling_policy':'convex target three point contacts'});step+=1
 with patch.object(B,'AddRandomFace',add):return B.BuildRandomMap(7,1,1,seed)
