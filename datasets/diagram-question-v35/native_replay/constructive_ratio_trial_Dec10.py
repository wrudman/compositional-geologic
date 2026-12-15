"""Native EE/EEPath proposals favoring large faces and well-separated edges.
This changes proposal sampling only; native geometry checks remain authoritative.
"""
import math,numpy as np
from unittest.mock import patch
import BuildRandomMap as B,Graph,Split

def make_map(seed,n,tier='simple',bend_count=2):
 rng=np.random.default_rng(seed);step=0
 def add(structure_complexity='current'):
  nonlocal step
  for attempt in range(160):
   fs=sorted([f for f in Split.faces if f.bounded],key=lambda f:-f.area)[:3]
   if not fs:raise ValueError('No bounded face')
   face=fs[0] if attempt<45 else fs[int(rng.integers(len(fs)))];edges=face.edges
   options=[]
   for i,a in enumerate(edges):
    for j,b in enumerate(edges[:i]):
     if min(Graph.vecDist(a.tail.p,a.head.p),Graph.vecDist(b.tail.p,b.head.p))<.12:continue
     ma=((a.tail.p.x+a.head.p.x)/2,(a.tail.p.y+a.head.p.y)/2);mb=((b.tail.p.x+b.head.p.x)/2,(b.tail.p.y+b.head.p.y)/2)
     options.append((math.dist(ma,mb),a,b))
   if not options:continue
   options.sort(key=lambda q:-q[0]);_,ea,eb=options[int(rng.integers(min(4,len(options))))]
   def point(e):
    t=float(rng.uniform(.32,.68));return Graph.Vector(e.tail.p.x*(1-t)+e.head.p.x*t,e.tail.p.y*(1-t)+e.head.p.y*t)
   a,b=point(ea),point(eb);path=tier=='complex' and step>0 and rng.random()<.90
   if path:
    dx,dy=b.x-a.x,b.y-a.y;length=math.hypot(dx,dy);amp=min(.045,length*.10);sgn=rng.choice([-1,1]);ps=[Graph.Vector(a.x+dx*t-sgn*dy/length*amp*(-1)**i,a.y+dy*t+sgn*dx/length*amp*(-1)**i) for i,t in enumerate(np.linspace(.18,.82,bend_count))]
    ok=Split.SplitFaceEEPath(face,ea,eb,a,b,ps);kind='EEPath'
   else:ok=Split.SplitFaceEE(face,ea,a,eb,b);kind='EE'
   if ok:
    B.generation_trace.append({'split_type':kind,'sampling_policy':'large-face separated-edge native pilot proposals'});step+=1;return
  raise ValueError('Balanced native pilot proposal limit')
 with patch.object(B,'AddRandomFace',add):return B.BuildRandomMap(n,1,1,seed)
