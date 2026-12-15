"""Directed native-split constructions for contact and incident-angle endpoints.
No polygons edited after splitting. Original EEPath, VE, VVPath, VV, EE used.
"""
from pathlib import Path
from unittest.mock import patch
import contextlib,io,json,os,tempfile
import numpy as np
import BuildRandomMap as B,Split,Graph,GraphCheck
from taxonomy_geometry_20261112 import MapView,xy
from generate_all_simple_review_Nov26 import stream,insideframe,boundary,key
from generate_five_region_HK_dataset_Nov27 import OUT,dump,render

def face_at(x,y):return next(f for f in Split.faces if f.bounded and Graph.pointInsideFace(Graph.Vector(x,y),f))
def vertex_at(p):return next(v for v in Split.vertices if np.hypot(v.p.x-p[0],v.p.y-p[1])<1e-8)
def edge_at(face,p):
 for e in face.edges:
  a,b=xy(e.tail),xy(e.head);d=(b[0]-a[0],b[1]-a[1]);den=d[0]*d[0]+d[1]*d[1];t=((p[0]-a[0])*d[0]+(p[1]-a[1])*d[1])/den
  if 1e-8<t<1-1e-8 and np.hypot(a[0]+t*d[0]-p[0],a[1]+t*d[1]-p[1])<1e-8:return e
 raise ValueError('No edge interior at requested point')
def build_contacts(seed,extra_background_split=False,orientation=0,omit_right_contacts=False,add_background_bend=False,warp=None):
 def transform(p):
  x,y=p
  if warp is not None:
   sx,sy=warp;x,y=x+sx*(y-.5)*4*x*(1-x),y+sy*(x-.5)*4*y*(1-y)
  if orientation>=4:x=1-x
  for _ in range(orientation%4):x,y=1-y,x
  return x,y
 original_face_at,original_vertex_at,original_edge_at=face_at,vertex_at,edge_at
 def locate(x,y):return original_face_at(*transform((x,y)))
 def vertex(p):return original_vertex_at(transform(p))
 def edge(f,p):return original_edge_at(f,transform(p))
 def vector(*p):return Graph.Vector(*transform(p))
 rng=np.random.default_rng(seed);lx=.30+rng.uniform(-.003,.003);rx=.70+rng.uniform(-.003,.003);lb=.40+rng.uniform(-.003,.003);lt=.80+rng.uniform(-.003,.003);rb=.20+rng.uniform(-.003,.003);rt=.65+rng.uniform(-.003,.003);step=0
 def add(structure_complexity='current'):
  nonlocal step
  step+=1
  if omit_right_contacts and step==5:step=7
  kind='VE';bends=0
  if step==1:
   f=locate(.5,.5);pa=(lx,0);pb=(lx,1);path=[(lx,lb),(.36,.55),(.24,.69),(lx,lt)];ok=Split.SplitFaceEEPath(f,edge(f,pa),edge(f,pb),vector(*pa),vector(*pb),[vector(*p) for p in path]);kind='EEPath';bends=4
  elif step==2:
   f=locate(.8,.5);pa=(rx,0);pb=(rx,1);path=[(rx,rb),(.80,.425),(rx,rt)];ok=Split.SplitFaceEEPath(f,edge(f,pa),edge(f,pb),vector(*pa),vector(*pb),[vector(*p) for p in path]);kind='EEPath';bends=3
  elif step in (3,4):
   y=lb if step==3 else lt;f=locate(.1,.6 if step==3 else .9);p=(0,y);ok=Split.SplitFaceVE(f,vertex((lx,y)),edge(f,p),vector(*p))
  elif step in (5,6):
   y=rb if step==5 else rt;f=locate(.9,.5 if step==5 else .9);p=(1,y);ok=Split.SplitFaceVE(f,vertex((rx,y)),edge(f,p),vector(*p))
  elif step==7:
   f=locate(.5,.5);ok=Split.SplitFaceVVPath(f,vertex((lx,lb)),vertex((rx,rb)),[vector(.5,.25)]);kind='VVPath';bends=1
  elif step==8:
   f=locate(.5,.6);ok=Split.SplitFaceVV(f,vertex((lx,lt)),vertex((rx,rt)));kind='VV'
  elif step>=10:
   ok=False;kind='EEPath';bends=1
   for attempt in range(100):
    candidates=[f for f in Split.faces if f.bounded and f.area>.04 and len(f.trueVertices)-1!=8]
    if not candidates:break
    chosen=candidates[int(rng.integers(len(candidates)))]
    if B.RandomlySplitEEPath(chosen,'current'):ok=True;break
  else:
   f=locate(.1,.1);pa=(0,.29);pb=(.23,0)
   ok=Split.SplitFaceEEPath(f,edge(f,pa),edge(f,pb),vector(*pa),vector(*pb),[vector(.10,.08)]);kind='EEPath';bends=1
  if not ok:raise ValueError('Native constructive split rejected at step '+str(step))
  B.generation_trace.append({'split_type':kind,'internal_bend_count':bends,'is_path_split':bends>0,'sampling_policy':'directed contact construction','orientation':orientation,'pre_split_warp':warp})
 with patch.object(B,'AddRandomFace',add):return B.BuildRandomMap(11 if add_background_bend else 8 if omit_right_contacts else 10 if extra_background_split else 9,1,1,seed)

def build_angle(seed):
 step=0
 def add(structure_complexity='current'):
  nonlocal step
  step+=1
  if step==1:
   f=face_at(.5,.5);pa=(0,.5);pb=(1,.5);ok=Split.SplitFaceEEPath(f,edge_at(f,pa),edge_at(f,pb),Graph.Vector(*pa),Graph.Vector(*pb),[Graph.Vector(.5,.6)]);kind='EEPath';bends=1
  elif step==2:
   f=face_at(.5,.2);p=(.5,0);ok=Split.SplitFaceVE(f,vertex_at((.5,.6)),edge_at(f,p),Graph.Vector(*p));kind='VE';bends=0
  else:
   f=face_at(.5,.9);pa=(0,.8);pb=(.5,1);ok=Split.SplitFaceEE(f,edge_at(f,pa),Graph.Vector(*pa),edge_at(f,pb),Graph.Vector(*pb));kind='EE';bends=0
  if not ok:raise ValueError('Native angle construction rejected at step '+str(step))
  B.generation_trace.append({'split_type':kind,'internal_bend_count':bends,'is_path_split':bends>0,'sampling_policy':'directed incident-angle construction'})
 with patch.object(B,'AddRandomFace',add):return B.BuildRandomMap(4,1,1,seed)

def angle_candidates(V):
 for a in V.fs:
  tops=sorted(V.cv[a],key=lambda v:v.p.y,reverse=True)
  if len(tops)>1 and abs(tops[0].p.y-tops[1].p.y)<1e-8:continue
  va=tops[0]
  for b in V.fs:
   if b is a:continue
   vb=min(V.cv[b],key=lambda v:(v.p.y,v.p.x))
   if va is vb:continue
   counts=[sum(v in V.cv[f] for f in V.fs) for v in (va,vb)]
   if sum(counts)!=4 or counts[0]==counts[1]:continue
   yield {'condition_id':'C-081','property_level':4,'feature_level':None,'question':f'Let v1 be the topmost vertex of {a.letter} and v2 the bottommost vertex of {b.letter}; if more than one vertex is bottommost, use the one that is leftmost. At which point do more labeled regions have an interior angle? Exclude straight 180° boundary points.','answer':'v1' if counts[0]>counts[1] else 'v2','target_regions':[f.letter for f in V.fs if va in V.cv[f] or vb in V.cv[f]],'question_inputs':{'reference_regions':[a.letter,b.letter]},'evidence':{'incident_angle_counts':counts,'vertex_ids':[va.num,vb.num]},'checks':['Two distinct reference points; non-straight incident angles counted separately.','Bottommost ties are resolved by choosing the leftmost vertex, as stated in the question.','Unequal counts; total incident-angle count is four.']}

def main():
 d=json.loads((OUT/'dataset.json').read_text());table=d['specifications'];best={};used=set(x['diagram_seed'] for x in d['items'])
 with tempfile.TemporaryDirectory() as tmp:
  old=os.getcwd();os.chdir(tmp)
  try:
   for i in range(30):
    seed=271600000+i;kind='angle' if i==0 else 'contacts'
    try:
     with contextlib.redirect_stdout(io.StringIO()):m=build_angle(seed) if i==0 else build_contacts(seed)
     V=MapView(m);V.seed=seed;assert GraphCheck.GraphCheck(m.vertices,m.edges,m.faces)
     candidates=angle_candidates(V) if i==0 else stream(V,table,{'C-097':[(8,4)],'C-099':[(8,4)],'C-100':[(8,4)]})
     iv=[v.num for v in m.vertices if insideframe(v)]
     for x in candidates:
      cid=x['condition_id'];k=key(cid,x['property_level'],x['feature_level'])
      if k in best or seed in used:continue
      if cid=='C-097' and x['question_inputs']['reference_region']==x['question_inputs']['target_region']:continue
      x.update(item_id=cid+'_p'+str(x['property_level'])+'_f'+str(x['feature_level']),diagram_seed=seed,region_count=len(V.fs),interior_vertex_count=len(iv),interior_vertex_ids=iv,sampling_policy='directed native '+kind+' construction',region_corner_counts={f.letter:len(V.cv[f]) for f in V.fs},spec_source_cells={c:c+str(table[cid]['row']) for c in ('H','I','J','K')},diagram_path=f'images/map_{seed}.png',graph_path=f'graphs/map_{seed}.json',generation_controls={'minimum_region_area':min(V.areas.values()),'directed_native_construction':True,'map_geometry_validated':True})
      (OUT/x['diagram_path']).write_bytes(Path('Attempt1_color.png').read_bytes());dump(OUT/x['graph_path'],{'bounds':[1,1],'coordinate_system':'origin_bottom_left','vertices':[{'id':v.num,'x':v.p.x,'y':v.p.y} for v in m.vertices],'regions':[{'label':f.letter,'vertex_ids':[v.num for v in boundary(f)]} for f in V.fs],'generation_trace':m.generation_trace});best[k]=x;used.add(seed);print(cid,'generated',x['region_count'],'regions',x['answer'],flush=True)
     if len(best)==4:break
    except Exception as e:print('rejected',seed,repr(e),flush=True)
  finally:os.chdir(old)
 dump(OUT/'directed_native_candidates.json',best);print('Saved candidate keys',list(best))
if __name__=='__main__':main()
