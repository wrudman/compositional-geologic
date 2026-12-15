"""Native convex ten-corner region with a readable unique widest angle."""
import math,numpy as np
from unittest.mock import patch
import BuildRandomMap as B,Split,Graph
from constructive_HK_contact_examples_Nov27 import face_at,edge_at

def make_map(seed,n=12,tier="simple",corners=10):
 rng=np.random.default_rng(seed);rotation=seed%4;step=0
 a=list(rng.uniform(.34,.36,4) if n>=14 else rng.uniform(.27,.31,4));b=list(rng.uniform(.34,.36,4) if n>=14 else rng.uniform(.27,.31,4));
 if n>=14:a[1]=float(rng.uniform(.32,.34))
 b[0]=a[0]+float(rng.uniform(-.008,.008));b[1]=a[1]*float(rng.uniform(1.62,1.68))
 d1=min(float(rng.uniform(.29,.32)),1-a[3]-a[0]-.045);d2=d1/float(rng.uniform(1.525,1.545));t=d2/math.hypot(a[0],b[0]);ds=float(rng.uniform(.20,.22));u=ds/math.hypot(a[1],b[1])
 cuts=[((0,a[0]),(b[0],0)),((1-b[1],0),(1,a[1])),((1,1-a[2]),(1-b[2],1)),((b[3],1),(0,1-a[3])),((0,a[0]+d1),(b[0]*t,a[0]*(1-t))),((1,a[1]+ds),(1-b[1]*u,a[1]*(1-u)))]
 if corners==8:cuts=[((0,.43),(.46,0)),((.58,0),(1,.39)),((1,.56),(.62,1)),((.4,1),(0,.67))]
 elif corners==6:cuts=([((0,.32+float(rng.uniform(-.008,.008))),(.90,0)),((1,.35),(.50,1))] if n>=14 else [((0,.25+float(rng.uniform(-.008,.008))),(.85,0)),((1,.40),(.65,1))])
 elif corners!=10:raise ValueError("Only six or ten target corners supported")
 def tr(p):
  x,y=p
  for _ in range(rotation):x,y=1-y,x
  return(x,y)
 def add(structure_complexity='current'):
  nonlocal step
  if step<len(cuts):
   pa,pb=[tr(q) for q in cuts[step]];f=face_at(*tr((.5,.5)));ok=Split.SplitFaceEE(f,edge_at(f,pa),Graph.Vector(*pa),edge_at(f,pb),Graph.Vector(*pb));kind='EE'
  else:
   target=face_at(*tr((.5,.5)));ok=False;kind='EE'
   for attempt in range(140):
    fs=sorted([f for f in Split.faces if f.bounded and f is not target and f.area>.018],key=lambda f:-f.area)
    if not fs:break
    f=fs[0] if attempt<50 else fs[int(rng.integers(len(fs)))];path=tier=='complex' and rng.random()<.65
    ok=B.RandomlySplitEEPath(f,'current') if path else B.RandomlySplitEE(f)
    if ok:kind='EEPath' if path else 'EE';break
  if not ok:raise ValueError('Protected convex target native split failed '+str(step))
  B.generation_trace.append({'split_type':kind,'sampling_policy':'native protected convex target with background proposals'});step+=1

 with patch.object(B,'AddRandomFace',add):return B.BuildRandomMap(n,1,1,seed)
