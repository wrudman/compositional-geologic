"""Native cores for missing direction, unequal-count and centroid-ray answers."""
import json,math,numpy as np
from unittest.mock import patch
import Graph,Split,BuildRandomMap as B
from constructive_HK_contact_examples_Nov27 import face_at,edge_at,vertex_at
from protected_padding_v52_Dec14 import fixed_n

def triangle(seed,category):
 rng=np.random.default_rng(seed);rotation={'Left':0,'Down':1,'Right':2,'Up':3}[category]
 def tr(p):
  x,y=p
  for _ in range(rotation):x,y=1-y,x
  return x,y
 def add(*a,**kw):
  face=face_at(.5,.5);a=tr((0,.08+float(rng.uniform(-.012,.012))));b=tr((0,.92+float(rng.uniform(-.012,.012))));apex=tr((float(rng.uniform(.36,.40)),.5+float(rng.uniform(-.01,.01))))
  if not Split.SplitFaceSameEdgePath(face,edge_at(face,a),Graph.Vector(*a),Graph.Vector(*b),[Graph.Vector(*apex)]):raise ValueError('native_obtuse_triangle_rejected')
  B.generation_trace.append(dict(split_type='SameEdgePath',sampling_policy='obtuse triangular target with requested opening direction'))
 with patch.object(B,'AddRandomFace',add):return B.BuildRandomMap(2,1,1,seed)

def centroid_ray(seed,count,category):
 rng=np.random.default_rng(seed);height=float(rng.uniform(.54,.62));winner={'start':0,'middle':count//2,'last':count-1}[category];widths=rng.uniform(.9,1.1,count);widths[winner]=0;widths*=.77/sum(widths);widths[winner]=.23;cuts=np.cumsum(widths)[:-1];step=0;offsets=rng.uniform(-.015,.015,len(cuts))
 def add(*a,**kw):
  nonlocal step
  if step==0:pa,pb,probe=(0,height),(1,height),(.5,.5)
  else:
   x=float(cuts[step-1]);pa,pb,probe=(x,0),(x+float(offsets[step-1]),height),(min(.999,x+.02),.01)
  face=face_at(*probe)
  if not Split.SplitFaceEE(face,edge_at(face,pa),Graph.Vector(*pa),edge_at(face,pb),Graph.Vector(*pb)):raise ValueError('native_centroid_ray_cut_rejected')
  B.generation_trace.append(dict(split_type='EE',sampling_policy='graded oblique centroid-ray candidates with reserved background',core_step=step));step+=1
 with patch.object(B,'AddRandomFace',add):return B.BuildRandomMap(count+1,1,1,seed)

def unequal_counts(seed,total):
 rng=np.random.default_rng(seed);height=.65;step=0;radius=float(rng.uniform(.32,.36));center=.5+float(rng.uniform(-.02,.02));bends=(total-6)//2;rotation=seed%4
 def tr(p):
  x,y=p
  for _ in range(rotation):x,y=1-y,x
  return x,y
 def add(*a,**kw):
  nonlocal step
  if step==0:
   face=face_at(.5,.5);a,b=tr((0,height)),tr((1,height));ok=Split.SplitFaceEE(face,edge_at(face,a),Graph.Vector(*a),edge_at(face,b),Graph.Vector(*b));kind='EE'
  else:
   face=face_at(*tr((.5,.2)));a,b=tr((0,0)),tr((1,0));amplitude=float(rng.uniform(.032,.038));arch=float(rng.uniform(.41,.43));nodes=[Graph.Vector(*tr((float(t),arch*math.sin(math.pi*t)+amplitude*(-1)**j))) for j,t in enumerate(np.linspace(1/(bends+1),bends/(bends+1),bends))];ok=Split.SplitFaceVVPath(face,vertex_at(a),vertex_at(b),nodes);kind='VVPath'
  if not ok:raise ValueError('unequal_count_arc_native_rejected_'+str(step))
  B.generation_trace.append(dict(split_type=kind,sampling_policy='two unequal boundary counts with reserved oblique background'));step+=1
 with patch.object(B,'AddRandomFace',add):return B.BuildRandomMap(3,1,1,seed)

def make_map(seed,n,tier,request,variant=0):
 p=int(request['property_level']);category=json.loads(request['_target_category']);recipe=request['_core_recipe']
 if recipe=='obtuse_triangle':builder=lambda:triangle(seed,category)
 elif recipe=='asymmetric_counts':
  builder=lambda:unequal_counts(seed,p)
 elif recipe=='centroid_ray':builder=lambda:centroid_ray(seed,p,category)
 else:raise ValueError('unsupported new-gap recipe')
 return fixed_n(builder,n,seed,tier,request)
