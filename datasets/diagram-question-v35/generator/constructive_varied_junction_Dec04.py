"""Seed-varying native radial-junction inputs; no geometry edited after splitting."""
import math,numpy as np
from unittest.mock import patch
import BuildRandomMap as B,Split,Graph
from constructive_HK_contact_examples_Nov27 import face_at,edge_at,vertex_at
def star_contacts(seed,sectors=7,truncate=True):
 rng=np.random.default_rng(seed);phase=0;center=(float(rng.uniform(.4,.6)),float(rng.uniform(.4,.6)));angles=[(i*2*math.pi/sectors)+(.34+(-.16 if i<4 else .16) if sectors==8 else .22) for i in range(sectors)];angles=[t+float(rng.uniform(-.035,.035)) for t in angles]
 placed={0,3};order=[]
 while len(placed)<sectors:
  options=[]
  for j in set(range(sectors))-placed:
   t=angles[j]%(2*math.pi);below=max(((t-angles[k])%(2*math.pi) for k in placed if (t-angles[k])%(2*math.pi)<2*math.pi),default=0)
   lower=min((t-angles[k])%(2*math.pi) for k in placed);upper=min((angles[k]-t)%(2*math.pi) for k in placed)
   if min(lower,upper)>.31 and abs(lower-math.pi)>.31 and abs(upper-math.pi)>.31:options.append((min(lower,upper),j))
  if not options:raise ValueError('No native-safe junction insertion order')
  j=max(options)[1];placed.add(j);order.append(j)
 def vec(p):return Graph.Vector(*p)
 def edgepoint(t):
  dx,dy=math.cos(t),math.sin(t);scales=[(1-center[0])/dx if dx>0 else -center[0]/dx if dx<0 else float('inf'),(1-center[1])/dy if dy>0 else -center[1]/dy if dy<0 else float('inf')];scale=min(scales);return (center[0]+scale*dx,center[1]+scale*dy)
 def point(t,d):return (center[0]+d*math.cos(t),center[1]+d*math.sin(t))
 def add(structure_complexity='current'):
  nonlocal phase
  if phase==0:
   f=face_at(*center);a,b=edgepoint(angles[0]),edgepoint(angles[3]);ok=Split.SplitFaceEEPath(f,edge_at(f,a),edge_at(f,b),vec(a),vec(b),[vec(center)]);kind='EEPath'
  elif phase<=sectors-2:
   j=order[phase-1];t=angles[j];p=edgepoint(t);f=face_at(*point(t,.12));ok=Split.SplitFaceVE(f,vertex_at(center),edge_at(f,p),vec(p));kind='VE'
  else:
   t0,t1=angles[0],angles[1];f=face_at(*point((t0+t1)/2,.15));a,b=point(t0,.32),point(t1,.32);bend=point((t0+t1)/2,.38);ok=Split.SplitFaceEEPath(f,edge_at(f,a),edge_at(f,b),vec(a),vec(b),[vec(bend)]);kind='EEPath'
  if not ok:raise ValueError('Star contact split failed '+str(phase))
  B.generation_trace.append({'split_type':kind,'sampling_policy':'C098 shared-point angular fan'});phase+=1
 with patch.object(B,'AddRandomFace',add):return B.BuildRandomMap(sectors+(1 if truncate else 0),1,1,seed)
