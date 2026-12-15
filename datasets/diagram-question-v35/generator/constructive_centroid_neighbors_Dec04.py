"""Seven native radial sectors with individually clipped centroid distances."""
import math,numpy as np
from unittest.mock import patch
import BuildRandomMap as B,Split,Graph
from constructive_HK_contact_examples_Nov27 import face_at,edge_at,vertex_at

def make_map(seed):
 rng=np.random.default_rng(seed);phase=float(rng.uniform(.15,.5));angles=[phase+j*2*math.pi/7 for j in range(7)];center=(.5,.5);factor=2*math.cos(math.pi/7)/3
 # Assign ascending distances first to nearby angular sectors, then farther ones.
 order=[1,6,2,5,3,4]
 for _ in range(40000):
  a=float(rng.uniform(.09,.16));first=float(rng.uniform(.085,.155));ratio=float(rng.uniform(1.205,1.29));rr=[a/factor]+[0]*6
  if rng.random()<.5:order=[6,1,5,2,4,3]
  for rank,j in enumerate(order):
   d=first*ratio**rank*(1 if rank<5 else rng.uniform(1.12,1.35));theta=j*2*math.pi/7;disc=d*d-a*a*math.sin(theta)**2
   if disc<=0:break
   t=a*math.cos(theta)+math.sqrt(disc);rr[j]=t/factor
  else:
   if min(rr)>.155 and max(rr)<.46 and all(abs(rr[j]-rr[(j+1)%7])>.041 for j in range(7)):break
 else:raise ValueError('No native-separated centroid radii')
 step=0;placed={0,3};insertion=[]
 while len(placed)<7:
  options=[]
  for j in set(range(7))-placed:
   lo=min((angles[j]-angles[q])%(2*math.pi) for q in placed);hi=min((angles[q]-angles[j])%(2*math.pi) for q in placed)
   if min(lo,hi)>.31 and abs(lo-math.pi)>.31 and abs(hi-math.pi)>.31:options.append((min(lo,hi),j))
  if not options:raise ValueError('No native-safe centroid fan insertion')
  j=max(options)[1];placed.add(j);insertion.append(j)
 def point(t,r):return (.5+r*math.cos(t),.5+r*math.sin(t))
 def endpoint(t):return point(t,min(.5/abs(math.cos(t)),.5/abs(math.sin(t))))
 def vec(p):return Graph.Vector(*p)
 def add(structure_complexity='current'):
  nonlocal step
  if step==0:
   a,b=endpoint(angles[0]),endpoint(angles[3]);f=face_at(.5,.5);ok=Split.SplitFaceEEPath(f,edge_at(f,a),edge_at(f,b),vec(a),vec(b),[vec(center)]);kind='EEPath'
  elif step<6:
   t=angles[insertion[step-1]];b=endpoint(t);f=face_at(*point(t,.1));ok=Split.SplitFaceVE(f,vertex_at(center),edge_at(f,b),vec(b));kind='VE'
  else:
   j=step-6;ta=angles[j];tb=angles[(j+1)%7];mid=ta+math.pi/7;f=face_at(*point(mid,.1));a=point(ta,rr[j]);b=point(tb,rr[j]);ok=Split.SplitFaceEE(f,edge_at(f,a),vec(a),edge_at(f,b),vec(b));kind='EE'
  if not ok:raise ValueError('Centroid-neighbor native split failed '+str(step))
  B.generation_trace.append({'split_type':kind,'sampling_policy':'native clipped radial sectors with separated centroid distances'});step+=1
 with patch.object(B,'AddRandomFace',add):return B.BuildRandomMap(14,1,1,seed)
