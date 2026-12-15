"""Balanced native split proposals for reserved background faces.
No native checks, label rules, or task filters are bypassed.
"""
import math,numpy as np
import Graph,Split,BuildRandomMap as B

def split_background(face,path=False,bends=2):
 ps=[v.p for v in face.vertices];xmin,xmax=min(p.x for p in ps),max(p.x for p in ps);ymin,ymax=min(p.y for p in ps),max(p.y for p in ps)
 for _ in range(25):
  cx=(xmin+xmax)/2+float(np.random.uniform(-.16,.16))*(xmax-xmin);cy=(ymin+ymax)/2+float(np.random.uniform(-.16,.16))*(ymax-ymin)
  angle=float(np.random.uniform(0,math.pi));dx,dy=math.cos(angle),math.sin(angle);hits=[]
  for e in face.edges:
   ax,ay=e.tail.p.x,e.tail.p.y;ex,ey=e.head.p.x-ax,e.head.p.y-ay;den=ex*dy-ey*dx
   if abs(den)<1e-9:continue
   t=((cx-ax)*dy-(cy-ay)*dx)/den
   if not .03<t<.97:continue
   x,y=ax+t*ex,ay+t*ey;hits.append(((x-cx)*dx+(y-cy)*dy,e,Graph.Vector(x,y)))
  hits.sort(key=lambda q:q[0])
  for a,b in zip(hits,hits[1:]):
   if not a[0]<0<b[0]:continue
   pa,pb=a[2],b[2]
   if path:
    vx,vy=pb.x-pa.x,pb.y-pa.y;length=math.hypot(vx,vy);amp=min(.06,length*.16)
    nodes=[Graph.Vector(pa.x+vx*t-vy/length*amp*(-1)**i,pa.y+vy*t+vx/length*amp*(-1)**i) for i,t in enumerate(([.5] if bends==1 else np.linspace(.25,.75,bends)))]
    ok=Split.SplitFaceEEPath(face,a[1],b[1],pa,pb,nodes);kind='EEPath'
   else:ok=Split.SplitFaceEE(face,a[1],pa,b[1],pb);kind='EE'
   if ok:return B.RecordSuccessfulSplit(kind)
 return False
