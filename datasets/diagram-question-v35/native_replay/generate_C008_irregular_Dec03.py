"""Asymmetric eight-edge junctions with bent arms, using native splits only."""
from pathlib import Path
from unittest.mock import patch
import math,json,contextlib,io,tempfile,os
import numpy as np
import BuildRandomMap as B,Split,Graph,DrawGraph,GraphCheck
from constructive_HK_contact_examples_Nov27 import face_at,edge_at,vertex_at
from generate_all_simple_review_Nov26 import stream,boundary,insideframe
from taxonomy_geometry_20261112 import MapView
ROOT=Path(__file__).resolve().parent;OUT=ROOT/'outputs/proposed_C008_irregular_Dec03'
def build(seed,n):
 rng=np.random.default_rng(seed);center=(rng.uniform(.35,.60),rng.uniform(.38,.64));phase=0;rotation=rng.uniform(-15,15);angles=[math.radians(a+rotation+rng.uniform(-2,2)) for a in [5,29,64,102,145,190,275,325]]
 def point(theta,d):return (center[0]+d*math.cos(theta),center[1]+d*math.sin(theta))
 def endpoint(theta):
  dx,dy=math.cos(theta),math.sin(theta);ts=[(side-center[k])/d for k,d in [(0,dx),(1,dy)] for side in [0,1] if abs(d)>1e-8 and (side-center[k])/d>0];return point(theta,min(ts))
 def vec(p):return Graph.Vector(*p)
 def add(structure_complexity='current'):
  nonlocal phase
  if phase==0:
   a,b=endpoint(angles[0]),endpoint(angles[4]);bend=point(angles[4]+math.radians(10),.22);f=face_at(*center);ok=Split.SplitFaceEEPath(f,edge_at(f,a),edge_at(f,b),vec(a),vec(b),[vec(center),vec(bend)]);kind='EEPath'
  elif phase<=6:
   j=[6,2,1,3,5,7][phase-1];theta=angles[j];p=endpoint(theta);bend=point(theta-math.radians(10),.22)
   f=face_at(*point(theta-math.radians(10) if j==6 else theta,.08))
   if j==6:ok=Split.SplitFaceVEPath(f,vertex_at(center),edge_at(f,p),vec(p),[vec(bend)]);kind='VEPath'
   else:ok=Split.SplitFaceVE(f,vertex_at(center),edge_at(f,p),vec(p));kind='VE'
  else:
   ok=False;kind='EE'
   for _ in range(160):
    fs=[f for f in Split.faces if f.bounded and f.area>.040001]
    if not fs:break
    f=fs[int(rng.integers(len(fs)))];ok=B.RandomlySplitEEPath(f,'current') if rng.random()<.65 else B.RandomlySplitEE(f)
    if ok:kind=B.last_successful_split['split_type'];break
  if not ok:raise ValueError('Irregular eight-edge native split failed '+str(phase))
  B.generation_trace.append({'split_type':kind,'sampling_policy':'C008 asymmetric junction with bent arms'});phase+=1
 with patch.object(B,'AddRandomFace',add):return B.BuildRandomMap(n,1,1,seed),center

def main():
 OUT.mkdir(exist_ok=True);table=json.load(open(ROOT/'outputs/five_region_HK_dataset_Nov27/dataset.json'))['specifications'];items=[]
 with tempfile.TemporaryDirectory() as temp:
  previous=os.getcwd();os.chdir(temp)
  try:
   for tier in ['simple','complex']:
    found=0
    for i in range(1200):
     seed=476000000+(10000 if tier=='complex' else 0)+i;n=8 if tier=='simple' else 17+i%4
     try:
      with contextlib.redirect_stdout(io.StringIO()),patch.object(DrawGraph,'DrawGraph',lambda*a:None):m,center=build(seed,n)
      V=MapView(m);V.seed=seed;v=vertex_at(center)
      if not GraphCheck.GraphCheck(m.vertices,m.edges,m.faces):continue
      if min(V.areas.values())<(.02 if tier=='simple' else .008):continue
      x=next((x for x in stream(V,table,{'C-008':[(None,8)]}) if x['question_inputs']['vertex_id']==v.num),None)
      if not x:continue
      ns={e.head.num if e.tail is v else e.tail.num for e in m.edges if e.tail is v or e.head is v};angles=sorted(math.atan2(w.p.y-v.p.y,w.p.x-v.p.x) for w in m.vertices if w.num in ns);gaps=[(angles[(j+1)%8]-a)%(2*math.pi) for j,a in enumerate(angles)];assert len(ns)==8==int(x['answer']) and min(gaps)>=.3
      stem=f'C008_8_{tier}_irregular_{found+1}';graph={'bounds':[1,1],'vertices':[{'id':w.num,'x':w.p.x,'y':w.p.y} for w in m.vertices],'regions':[{'label':f.letter,'vertex_ids':[w.num for w in boundary(f)],'corner_vertex_ids':[w.num for w in V.cv[f]]} for f in V.fs],'generation_trace':m.generation_trace};(OUT/(stem+'.json')).write_text(json.dumps(graph,indent=2))
      with contextlib.redirect_stdout(io.StringIO()):DrawGraph.DrawGraph(m.faces,1,1)
      (OUT/(stem+'.png')).write_bytes(Path('Attempt1_color.png').read_bytes());x.update(diagram_seed=seed,global_tier=tier,region_count=len(V.fs),interior_vertex_count=sum(insideframe(w) for w in m.vertices),image_path=str((OUT/(stem+'.png')).relative_to(ROOT)),graph_path=str((OUT/(stem+'.json')).relative_to(ROOT)),minimum_incident_angle_degrees=math.degrees(min(gaps)),maximum_incident_angle_degrees=math.degrees(max(gaps)),proposal_only=True,variant='Irregular bent-arm layout');items.append(x);found+=1;print(tier,found,seed,'min/max gap',round(math.degrees(min(gaps)),1),round(math.degrees(max(gaps)),1),flush=True)
      if found==3:break
     except (ValueError,AssertionError,StopIteration,ZeroDivisionError):continue
    if found<3:raise ValueError('Only '+str(found)+' irregular variants for '+tier)
  finally:os.chdir(previous)
 (OUT/'examples.json').write_text(json.dumps(items,ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':main()
