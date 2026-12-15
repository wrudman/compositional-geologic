"""New fixed-N geometry through native split and simple-boundary union operations.
All new paths pass the original native split checks; final task/global checks remain upstream.
"""
from pathlib import Path
import json,math,numpy as np
import Graph,Split,BuildRandomMap as B,FinalizeFaces,GraphCheck
from load_native_graph_Dec04 import load
from trial_native_transactions_Dec11 import transactions,snapshot,restore,validate_active

TOPOLOGICAL={'C-003','C-009','C-012','C-055','C-057','C-060','C-097','C-098','C-099','C-100','C-101','C-102','C-120','C-123'}
from constructive_native_straighten_v63_Dec14 import merge_cleanup,collapse_collinear
def make_map(seed,n,tier,request,variant=0):
 np.random.seed(seed);rng=np.random.default_rng(seed);graph=json.loads(Path(request['_source_graph']).read_text());m=load(graph);Split.vertices,Split.edges,Split.faces=m.vertices,m.edges,m.faces;Graph.vertexNum=max(v.num for v in m.vertices)+1;Graph.faceNum=max(f.num for f in m.faces)+1
 if len([f for f in m.faces if f.bounded])!=n:raise ValueError('reroute_source_N_mismatch')
 B.generation_trace=list(graph.get('generation_trace',[]));B.generation_trace.append(dict(split_type='source_native_graph',source_graph=request['_source_graph'],source_item=request.get('_source_item_id')))
 for f in Split.faces:f._origin_label=f.letter
 inputs=request['_source_inputs'];evidence=request.get('_source_evidence',{});cid=request['condition_id'];protected_vertices=set();labels=set()
 def visit(value,key=''):
  if isinstance(value,dict):
   for k,v in value.items():visit(v,k)
  elif isinstance(value,(list,tuple)):
   for v in value:visit(v,key)
  elif isinstance(value,int) and ('edge' in key or 'vert' in key):protected_vertices.add(value)
  elif isinstance(value,str) and any(f.letter==value for f in Split.faces if f.bounded):labels.add(value)
 visit(inputs)
 if cid=='C-113':labels.update(evidence.get('edge_counts',{}))
 protected_faces={f for f in Split.faces if f.letter in labels} if cid not in TOPOLOGICAL else set()
 source_segments=[];points_by_id={v.num:v.p for v in Split.vertices}
 def edge_hints(value,key=''):
  if isinstance(value,dict):
   for k,v in value.items():edge_hints(v,k)
  elif isinstance(value,(list,tuple)):
   if 'edge' in key and len(value)==2 and all(isinstance(v,int) and v in points_by_id for v in value):source_segments.append(tuple(points_by_id[v] for v in value))
   else:
    for v in value:edge_hints(v,key)
 edge_hints(inputs)
 def on_source(e):
  for a,b in source_segments:
   dx,dy=b.x-a.x,b.y-a.y;d2=dx*dx+dy*dy
   if all(abs(dx*(v.p.y-a.y)-dy*(v.p.x-a.x))<1e-9 and -1e-9<=(v.p.x-a.x)*dx+(v.p.y-a.y)*dy<=d2+1e-9 for v in (e.tail,e.head)):return True
  return False
 iv=lambda:sum(1e-8<v.p.x<1-1e-8 and 1e-8<v.p.y<1-1e-8 for v in Split.vertices)
 lower=max(math.ceil(2.5*n-1-1e-9),int(request.get('_complex_min_iv',0))) if tier=='complex' else 0;upper=math.floor(2.5*n+1+1e-9) if tier=='complex' else int(request.get('_simple_max_iv',math.floor(2.5*n+1)-math.ceil(.75*n)))
 changed=False;proposals=0
 with transactions():
  for iteration in range(25):
   current=iv()
   if changed and lower<=current<=upper:break
   options=[];seen=set()
   for a in Split.faces:
    if not a.bounded or a in protected_faces:continue
    for edge in a.edges:
     b=edge.reverse.leftFace
     if not b.bounded or b in protected_faces or frozenset((id(a),id(b))) in seen:continue
     seen.add(frozenset((id(a),id(b))));shared=[e for e in a.edges if e.reverse.leftFace is b];incidence={}
     for e in shared:
      for v in (e.tail,e.head):incidence[v]=incidence.get(v,0)+1
     ends=[v for v,count in incidence.items() if count==1];mids=[v for v,count in incidence.items() if count==2]
     if len(ends)!=2 or any(v.num in protected_vertices for v in incidence) or any(len(v.outarcs)!=2 for v in mids) or any(on_source(e) for e in shared):continue
     va,vb=ends;length=Graph.vecDist(va.p,vb.p)
     if length<.12:continue
     score=(len(mids)*2 if tier=='simple' else -len(mids))+(a.area+b.area)*8+float(rng.random())*.5
     options.append((score,a,b,va,vb,mids))
   options.sort(key=lambda x:-x[0]);success=False
   for _,a,b,old_a,old_b,mids in options[:18]:
    saved=snapshot();old_iv=iv();origin_a=getattr(a,'_origin_label',a.letter);origin_b=getattr(b,'_origin_label',b.letter);center_a=np.array([sum(v.p.x for v in a.vertices[:-1])/max(1,len(a.vertices)-1),sum(v.p.y for v in a.vertices[:-1])/max(1,len(a.vertices)-1)]);center_b=np.array([sum(v.p.x for v in b.vertices[:-1])/max(1,len(b.vertices)-1),sum(v.p.y for v in b.vertices[:-1])/max(1,len(b.vertices)-1)])
    try:merged=merge_cleanup(a,b);collapse_collinear(protected_vertices);FinalizeFaces.FinalizeFaces(Split.vertices,Split.edges,Split.faces)
    except (ValueError,AssertionError,IndexError,AttributeError,StopIteration,ZeroDivisionError):restore(saved);continue
    after_merge=snapshot();base=iv()
    # Prefer the original interface endpoints; small native endpoint shifts diversify geometry.
    for attempt in range(24):
     proposals+=1
     if proposals>220:break
     restore(after_merge)
     def locate(p,jitter):
      vertex=next((v for v in merged.vertices if Graph.vecDist(v.p,p)<1e-8),None)
      if vertex is not None:return vertex,None,vertex.p
      for e in merged.edges:
       dx,dy=e.head.p.x-e.tail.p.x,e.head.p.y-e.tail.p.y;d2=dx*dx+dy*dy
       if d2<=1e-10:continue
       t=((p.x-e.tail.p.x)*dx+(p.y-e.tail.p.y)*dy)/d2
       if abs(dx*(p.y-e.tail.p.y)-dy*(p.x-e.tail.p.x))<1e-8 and 1e-6<t<1-1e-6:
        if jitter:t=float(np.clip(t+float(rng.uniform(-.13,.13)),.12,.88))
        return None,e,Graph.Vector(e.tail.p.x+t*dx,e.tail.p.y+t*dy)
      return None,None,None
     va,ea,pa=locate(old_a.p,attempt>=2);vb,eb,pb=locate(old_b.p,attempt>=2)
     if pa is None or pb is None or Graph.vecDist(pa,pb)<.1:continue
     new_ends=sum(vertex is None and 1e-8<p.x<1-1e-8 and 1e-8<p.y<1-1e-8 for vertex,p in ((va,pa),(vb,pb)))
     goal=(max(lower,old_iv) if lower<=old_iv<=upper else lower) if tier=='complex' else min(upper,old_iv-1)
     desired=goal-base-new_ends
     if tier=='simple':count=max(0,min(4,desired))
     else:count=max(0,min(6,desired))
     if attempt%6==5 and count>0:count-=1
     if tier=='simple' and base+new_ends+count>old_iv:continue
     if tier=='complex' and base+new_ends+count>upper:continue
     dx,dy=pb.x-pa.x,pb.y-pa.y;length=math.hypot(dx,dy)
     if count:
      fractions=np.linspace(1/(count+1),count/(count+1),count);amplitude=[.018,.025,.04,.06,.085,.11][attempt%6]*float(rng.uniform(.95,1.05))*(1 if attempt%2 else -1);nodes=[Graph.Vector(pa.x+dx*t-dy/length*amplitude*(-1)**j,pa.y+dy*t+dx/length*amplitude*(-1)**j) for j,t in enumerate(fractions)]
      if any(Graph.vecDist(x,y)<.06 for x,y in zip([pa]+nodes,nodes+[pb])):continue
     else:nodes=[]
     # An unchanged straight interface is not a new diagram.
     if not mids and not nodes and Graph.vecDist(pa,old_a.p)<1e-8 and Graph.vecDist(pb,old_b.p)<1e-8:continue
     before_faces=set(Split.faces)
     try:
      if va is not None and vb is not None:ok=Split.SplitFaceVVPath(merged,va,vb,nodes) if nodes else Split.SplitFaceVV(merged,va,vb)
      elif va is not None:ok=Split.SplitFaceVEPath(merged,va,eb,pb,nodes) if nodes else Split.SplitFaceVE(merged,va,eb,pb)
      elif vb is not None:ok=Split.SplitFaceVEPath(merged,vb,ea,pa,list(reversed(nodes))) if nodes else Split.SplitFaceVE(merged,vb,ea,pa)
      elif ea is eb:ok=Split.SplitFaceSameEdgePath(merged,ea,pa,pb,nodes) if nodes else False
      else:ok=Split.SplitFaceEEPath(merged,ea,eb,pa,pb,nodes) if nodes else Split.SplitFaceEE(merged,ea,pa,eb,pb)
      if not ok:continue
      children=list(set(Split.faces)-before_faces)
      if len(children)!=2:continue
      cs=[np.array([sum(v.p.x for v in f.vertices[:-1])/(len(f.vertices)-1),sum(v.p.y for v in f.vertices[:-1])/(len(f.vertices)-1)]) for f in children]
      if np.linalg.norm(cs[0]-center_a)+np.linalg.norm(cs[1]-center_b)>np.linalg.norm(cs[1]-center_a)+np.linalg.norm(cs[0]-center_b):children.reverse()
      children[0]._origin_label=origin_a;children[1]._origin_label=origin_b
      FinalizeFaces.FinalizeFaces(Split.vertices,Split.edges,Split.faces);new_iv=iv()
      progress=(new_iv>old_iv and new_iv<=upper) if tier=='complex' and old_iv<lower else (lower<=new_iv<=upper) if tier=='complex' else (new_iv<old_iv if old_iv>upper else new_iv<=old_iv)
      if not progress or len([f for f in Split.faces if f.bounded])!=n or not GraphCheck.GraphCheck(Split.vertices,Split.edges,Split.faces):continue
      B.generation_trace.append(dict(split_type='native_union_then_resplit',sampling_policy='fixed-N native local retessellation',old_IV=old_iv,new_IV=new_iv,new_path_bends=count,source_endpoints=[[old_a.p.x,old_a.p.y],[old_b.p.x,old_b.p.y]],new_endpoints=[[pa.x,pa.y],[pb.x,pb.y]]));success=True;changed=True;break
     except (ValueError,AssertionError,IndexError,AttributeError,StopIteration,ZeroDivisionError):continue
    if success:break
    restore(saved)
    if proposals>220:break
   if not success:break
  if not changed or not lower<=iv()<=upper:raise ValueError('native_retessellation_target_not_reached')
 result=Graph.Map(Split.vertices,Split.edges,Split.faces,(1,1));result.generation_trace=list(B.generation_trace);result.source_face_origins={f._origin_label:f for f in Split.faces if f.bounded};result.source_inputs=inputs;return result
