"""Native grid control with bends allocated to separate split interfaces."""
import numpy as np
from unittest.mock import patch
import BuildRandomMap as B,Graph,Split
from constructive_HK_contact_examples_Nov27 import face_at,edge_at

def make_map(seed,n,ratio):
 rng=np.random.default_rng(seed);cols,rows=3,5;step=0
 base=(cols-1)*(rows-1)+2;vertical_bends=2;total=round(n*ratio)-base-(cols-1)*vertical_bends;cuts=cols*(rows-1)
 counts=[total//cuts+(j<total%cuts) for j in range(cuts)];rng.shuffle(counts)
 def add(structure_complexity='current'):
  nonlocal step
  if step<cols-1:
   x=(step+1)/cols;face=face_at(x+.01,.5);a=(x,0);b=(x,1);nodes=[Graph.Vector(x+.045,.3),Graph.Vector(x-.045,.7)]
  else:
   j=step-cols+1;col=j//(rows-1);r=j%(rows-1);y=(r+1)/rows+(-.083 if col==2 and r in (0,2) else 0);x0=col/cols;x1=(col+1)/cols
   def boundary_x(x):return x if x in (0,1) else float(np.interp(y,[0,.3,.7,1],[x,x+.045,x-.045,x]))
   x0,x1=boundary_x(x0),boundary_x(x1);face=face_at((x0+x1)/2,min(y+.01,.99));a=(x0,y);b=(x1,y);k=counts[j];amp=.043
   nodes=[Graph.Vector(x0+(x1-x0)*t,y+amp*(-1)**z) for z,t in enumerate(([.5] if k==1 else np.linspace(.3,.7,k)))]
  va,vb=Graph.Vector(*a),Graph.Vector(*b)
  av=next((v for v in face.vertices if abs(v.p.x-a[0])+abs(v.p.y-a[1])<1e-8),None);bv=next((v for v in face.vertices if abs(v.p.x-b[0])+abs(v.p.y-b[1])<1e-8),None)
  if av and bv:ok=Split.SplitFaceVVPath(face,av,bv,nodes) if nodes else Split.SplitFaceVV(face,av,bv)
  elif av:ok=Split.SplitFaceVEPath(face,av,edge_at(face,b),vb,nodes) if nodes else Split.SplitFaceVE(face,av,edge_at(face,b),vb)
  elif bv:ok=Split.SplitFaceVEPath(face,bv,edge_at(face,a),va,list(reversed(nodes))) if nodes else Split.SplitFaceVE(face,bv,edge_at(face,a),va)
  else:ok=Split.SplitFaceEEPath(face,edge_at(face,a),edge_at(face,b),va,vb,nodes) if nodes else Split.SplitFaceEE(face,edge_at(face,a),va,edge_at(face,b),vb)
  if not ok:raise ValueError('ratio_grid_native_split_'+str(step))
  B.generation_trace.append({'split_type':'EEPath' if nodes else 'EE','sampling_policy':'isolated ratio grid control'});step+=1
 with patch.object(B,'AddRandomFace',add):return B.BuildRandomMap(n,1,1,seed)
