"""Native convex ten-corner region with a readable unique widest angle."""
import math,numpy as np
from unittest.mock import patch
import BuildRandomMap as B,Split,Graph
from constructive_HK_contact_examples_Nov27 import face_at,edge_at

def make_map(seed):
 rng=np.random.default_rng(seed);rotation=seed%4;step=0
 a=list(rng.uniform(.27,.31,4));b=list(rng.uniform(.27,.31,4));b[0]=a[0]+float(rng.uniform(-.008,.008));b[1]=a[1]*float(rng.uniform(1.62,1.68))
 d1=min(float(rng.uniform(.29,.32)),1-a[3]-a[0]-.045);d2=d1/float(rng.uniform(1.525,1.545));t=d2/math.hypot(a[0],b[0]);ds=float(rng.uniform(.20,.22));u=ds/math.hypot(a[1],b[1])
 cuts=[((0,a[0]),(b[0],0)),((1-b[1],0),(1,a[1])),((1,1-a[2]),(1-b[2],1)),((b[3],1),(0,1-a[3])),((0,a[0]+d1),(b[0]*t,a[0]*(1-t))),((1,a[1]+ds),(1-b[1]*u,a[1]*(1-u)))]
 def tr(p):
  x,y=p
  for _ in range(rotation):x,y=1-y,x
  return(x,y)
 def add(structure_complexity='current'):
  nonlocal step
  pa,pb=[tr(q) for q in cuts[step]];f=face_at(*tr((.5,.5)));ok=Split.SplitFaceEE(f,edge_at(f,pa),Graph.Vector(*pa),edge_at(f,pb),Graph.Vector(*pb))
  if not ok:raise ValueError('Convex decagon native cut failed '+str(step))
  B.generation_trace.append({'split_type':'EE','sampling_policy':'native convex decagon via six corner cuts'});step+=1
 with patch.object(B,'AddRandomFace',add):return B.BuildRandomMap(7,1,1,seed)
