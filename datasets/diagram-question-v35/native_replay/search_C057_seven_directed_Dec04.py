"""Targeted native growth around a protected source edge; filters unchanged."""
import copy,json,contextlib,io,tempfile,os,signal,shutil
from pathlib import Path
from unittest.mock import patch
import numpy as np
import BuildRandomMap as B,Split,Graph,FinalizeFaces,GraphCheck,DrawGraph
from constructive_C057_direct_Dec03 import make_map as base_map
from taxonomy_geometry_20261112 import MapView,xy
from generate_all_simple_review_Nov26 import stream,boundary,insideframe
from generate_five_region_HK_dataset_Nov27 import OUT as DATA
from unique_diagram_policy_Dec03 import signature
ROOT=Path(__file__).resolve().parent;OUT=ROOT/'outputs/C057_cross_Dec04'
def grow(seed,neighbors,tier):
 m=base_map(seed);V=MapView(m);target=next(f for f in V.fs if len(V.all_ns[f])==2 and len(V.cv[f])==3 and all(insideframe(v) for v in V.cv[f]));center=tuple(np.mean([xy(v) for v in V.cv[target]],axis=0));edges=[]
 for e in V.edges[target]:
  seq,_=V.line(xy(e['a']),xy(e['b']))
  if len(set(seq))==2 and insideframe(e['a']) and insideframe(e['b']):edges.append(e)
 if not edges:raise ValueError('No source')
 e=edges[seed%len(edges)];a,b=xy(e['a']),xy(e['b']);trace=list(m.generation_trace);n=5;paths=0
 while n<16:
  oldV=V;oldtarget=target;oldcross=set(V.line(a,b)[0]);oldns=len(V.all_ns[target]);progress=False
  for attempt in range(160):
   snapshot=copy.deepcopy((Split.vertices,Split.edges,Split.faces))
   fs=[f for f in V.fs if f is not target and V.areas[f]>.022]
   if not fs:break
   prefer=[f for f in fs if f in oldcross] if len(oldcross)<7 else fs
   f=prefer[np.random.randint(len(prefer))] if prefer else fs[np.random.randint(len(fs))]
   path=tier=='complex' and np.random.random()<.6
   ok=False
   if f in oldcross and len(oldcross)<7 and np.random.random()<.85:
    _,intervals=V.line(a,b);iv=next(((lo,hi) for lo,hi,r in intervals if r is f),None)
    if iv:
     lo,hi=iv;t=lo+(hi-lo)*np.random.uniform(.30,.70);point=np.array(a)+(np.array(b)-a)*t;direction=np.array([-(b[1]-a[1]),b[0]-a[0]]);hits=[]
     for edge in f.edges:
      start=np.array(xy(edge.tail));delta=np.array(xy(edge.head))-start;mat=np.column_stack([direction,-delta])
      if abs(np.linalg.det(mat))<1e-10:continue
      tt,u=np.linalg.solve(mat,start-point)
      if 1e-7<u<1-1e-7:hits.append((edge,tuple(start+u*delta)))
     if len(hits)==2:
      (ea,pa),(eb,pb)=hits
      ok=Split.SplitFaceEE(f,ea,Graph.Vector(*pa),eb,Graph.Vector(*pb));path=False
      if ok:B.RecordSuccessfulSplit('EE')
   else:ok=B.RandomlySplitEEPath(f,'current') if path else B.RandomlySplitEE(f)
   if ok:
    FinalizeFaces.FinalizeFaces(Split.vertices,Split.edges,Split.faces);m=Graph.Map(Split.vertices,Split.edges,Split.faces,(1,1));nv=MapView(m);nt=next(f for f in nv.fs if Graph.pointInsideFace(Graph.Vector(*center),f));nc=len(set(nv.line(a,b)[0]));nn=len(nv.all_ns[nt])
    if nc<=7 and nn<=neighbors and nc>=len(oldcross) and nn>=oldns and (nc>len(oldcross) or nn>oldns or (nc==7 and nn==neighbors) or np.random.random()<.12) and min(nv.areas.values())>=(.02 if tier=='simple' else .008):
     trace.append(dict(B.last_successful_split,sampling_policy='targeted C057 seven-crossed growth'));V,target=nv,nt;n+=1;paths+=int(path);progress=True;break
   Split.vertices,Split.edges,Split.faces=snapshot;V=MapView(Graph.Map(*snapshot,(1,1)));target=next(f for f in V.fs if Graph.pointInsideFace(Graph.Vector(*center),f));oldcross=set(V.line(a,b)[0])
  if not progress:raise ValueError('Native growth stalled')
 m=Graph.Map(Split.vertices,Split.edges,Split.faces,(1,1));m.generation_trace=trace
 if tier=='complex' and paths<2:raise ValueError('Insufficient jagged background')
 return m

def main():
 docs=[json.load(open(DATA/n)) for n in ['dataset.json','global_candidates.json']];table=docs[0]['specifications'];found=json.load(open(OUT/'examples.json'));used={signature(json.load(open(DATA/x['graph_path']))) for d in docs for x in d['items']};report=[]
 def timeout(*a):raise TimeoutError()
 signal.signal(signal.SIGALRM,timeout)
 with tempfile.TemporaryDirectory() as td:
  prev=os.getcwd();os.chdir(td)
  try:
   for tier in ['simple','complex']:
    for f in [2,4,7]:
     if any(x['global_tier']==tier and (x['property_level'],x['feature_level'])==(7,f) for x in found):continue
     for i in range(60):
      seed=517000000+(10000 if tier=='complex' else 0)+f*1000+i
      try:
       signal.alarm(8)
       with contextlib.redirect_stdout(io.StringIO()),patch.object(DrawGraph,'DrawGraph',lambda*a:None),patch.object(Split,'MIN_AREA_THRESHOLD',.02 if tier=='simple' else .008),patch.object(Graph,'smallDist',.035):m=grow(seed,f,tier)
       V=MapView(m);V.seed=seed;x=next(iter(stream(V,table,{'C-057':[(7,f)]})),None)
       if x is None or not GraphCheck.GraphCheck(m.vertices,m.edges,m.faces):continue
       g={'bounds':[1,1],'vertices':[{'id':v.num,'x':v.p.x,'y':v.p.y} for v in m.vertices],'regions':[{'label':r.letter,'vertex_ids':[v.num for v in boundary(r)],'corner_vertex_ids':[v.num for v in V.cv[r]]} for r in V.fs],'generation_trace':m.generation_trace};sig=signature(g)
       if sig in used:continue
       signal.alarm(0)
       with contextlib.redirect_stdout(io.StringIO()):DrawGraph.DrawGraph(m.faces,1,1)
       stem=f'C057_7_{f}_{tier}_Dec04';(OUT/(stem+'.json')).write_text(json.dumps(g));shutil.copyfile('Attempt1_color.png',OUT/(stem+'.png'));used.add(sig);x.update(global_tier=tier,diagram_seed=seed,region_count=16,interior_vertex_count=sum(insideframe(v) for v in m.vertices),diagram_path=f'images/{stem}.png',graph_path=f'graphs/{stem}.json',generation_controls={'minimum_region_area':.02 if tier=='simple' else .008},item_id=f'C-057_p7_f{f}'+('_global_candidate' if tier=='complex' else ''));found.append(x);(OUT/'examples.json').write_text(json.dumps(found,ensure_ascii=False,indent=2));print('FOUND',tier,7,f,seed,flush=True);break
      except (ValueError,TimeoutError,AssertionError,ZeroDivisionError,StopIteration):pass
      finally:signal.alarm(0)
     else:print('NOT FOUND',tier,7,f,flush=True)
     report.append({'structure':tier,'crossed':7,'neighbors':f,'attempts':i+1,'found':any(x['global_tier']==tier and (x['property_level'],x['feature_level'])==(7,f) for x in found)});(OUT/'seven_search_report.json').write_text(json.dumps(report,indent=2))
  finally:os.chdir(prev)
if __name__=='__main__':main()
