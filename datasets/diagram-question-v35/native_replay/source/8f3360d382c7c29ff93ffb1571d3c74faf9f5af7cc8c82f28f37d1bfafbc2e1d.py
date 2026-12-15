"""New task-conditioned native partitions without retaining the old question references. The unchanged full task pipeline must identify and verify all new references.
All new paths pass the original native split checks; final task/global checks remain upstream.
"""
from pathlib import Path
import json,math,numpy as np
import Graph,Split,BuildRandomMap as B,FinalizeFaces,GraphCheck
from load_native_graph_Dec04 import load
from trial_native_transactions_Dec11 import transactions,snapshot,restore,validate_active

TOPOLOGICAL={'C-003','C-009','C-012','C-055','C-057','C-060','C-097','C-098','C-099','C-100','C-101','C-102','C-120','C-123'}
from constructive_native_straighten_v63_Dec14 import merge_cleanup
from native_collinear_cleanup_v73_Dec14 import collapse_collinear
from physical_geometry_signature_Dec14 import signature,native_graph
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
 if cid in {'C-009','C-097','C-098','C-099','C-100','C-101','C-102'}:
  from taxonomy_geometry_20261112 import MapView
  source_view=MapView(m);reference_labels=inputs.get('regions',[]) if cid=='C-102' else [inputs.get('target_region')]
  neighbor_sets=list(evidence.get('neighbor_sets',{}).values());same_category=cid!='C-102' or len(neighbor_sets)==2 and ('Yes' if set(neighbor_sets[0])==set(neighbor_sets[1]) else 'No')==json.loads(request['_target_category'])
  if same_category:
   for label in reference_labels:
    if label not in source_view.by:continue
    target_face=source_view.by[label]
    for neighbor in source_view.point_ns[target_face]:protected_vertices.update(v.num for v in set(source_view.bound[target_face])&set(source_view.bound[neighbor]))
 protected_faces=set() # The full task pipeline verifies metrics after changing any non-reference interface.
 source_segments=[];points_by_id={v.num:v.p for v in Split.vertices}
 def edge_hints(value,key=''):
  if isinstance(value,dict):
   for k,v in value.items():edge_hints(v,k)
  elif isinstance(value,(list,tuple)):
   if 'edge' in key and len(value)==2 and all(isinstance(v,int) and v in points_by_id for v in value):source_segments.append(tuple(points_by_id[v] for v in value))
   else:
    for v in value:edge_hints(v,key)
 edge_hints(inputs);source_segments=[];protected_vertices=set()
 def on_source(e):
  for a,b in source_segments:
   dx,dy=b.x-a.x,b.y-a.y;d2=dx*dx+dy*dy
   if all(abs(dx*(v.p.y-a.y)-dy*(v.p.x-a.x))<1e-9 and -1e-9<=(v.p.x-a.x)*dx+(v.p.y-a.y)*dy<=d2+1e-9 for v in (e.tail,e.head)):return True
  return False
 iv=lambda:sum(1e-8<v.p.x<1-1e-8 and 1e-8<v.p.y<1-1e-8 for v in Split.vertices)
 lower=max(math.ceil(2.5*n-1-1e-9),int(request.get('_complex_min_iv',0))) if tier=='complex' else 0;upper=math.floor(2.5*n+1+1e-9) if tier=='complex' else int(request.get('_simple_max_iv',math.floor(2.5*n+1)-math.ceil(.75*n)))
 changed=False;proposals=0;failed_interfaces=set()
 def interface_key(points):
  sequence=tuple((round(q.x,9),round(q.y,9)) for q in points);return min(sequence,tuple(reversed(sequence)))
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
     if len(ends)!=2 or any(v.num in protected_vertices for v in mids) or any(len(v.outarcs)!=2 for v in mids) or any(on_source(e) for e in shared):continue
     va,vb=ends;old_neighbors={v:[] for v in incidence}
     for e in shared:old_neighbors[e.tail].append(e.head);old_neighbors[e.head].append(e.tail)
     old_points=[va.p];previous=None;current=va
     while current is not vb:
      nxt=next(v for v in old_neighbors[current] if v is not previous);old_points.append(nxt.p);previous,current=current,nxt
     length=Graph.vecDist(va.p,vb.p)
     if interface_key(old_points) in failed_interfaces:continue
     if length<.12:continue
     score=(len(mids)*2 if tier=='simple' else -len(mids))+(a.area+b.area)*8+float(rng.random())*3.
     options.append((score,a,b,va,vb,mids,old_points))
   options.sort(key=lambda x:-x[0]);success=False
   for _,a,b,old_a,old_b,mids,old_points in options[:18]:
    saved=snapshot();old_iv=iv();origin_a=getattr(a,'_origin_label',a.letter);origin_b=getattr(b,'_origin_label',b.letter);center_a=np.array([sum(v.p.x for v in a.vertices[:-1])/max(1,len(a.vertices)-1),sum(v.p.y for v in a.vertices[:-1])/max(1,len(a.vertices)-1)]);center_b=np.array([sum(v.p.x for v in b.vertices[:-1])/max(1,len(b.vertices)-1),sum(v.p.y for v in b.vertices[:-1])/max(1,len(b.vertices)-1)])
    def representative(face,other,center):
     external=[e for e in face.edges if e.reverse.leftFace is not other]
     if not external:return Graph.Vector(*center)
     e=max(external,key=lambda e:Graph.vecDist(e.tail.p,e.head.p));dx,dy=e.head.p.x-e.tail.p.x,e.head.p.y-e.tail.p.y;length=math.hypot(dx,dy);return Graph.Vector((e.tail.p.x+e.head.p.x)/2-dy/length*.01,(e.tail.p.y+e.head.p.y)/2+dx/length*.01)
    rep_a,rep_b=representative(a,b,center_a),representative(b,a,center_b)
    try:merged=merge_cleanup(a,b);collapse_collinear(protected_vertices);FinalizeFaces.FinalizeFaces(Split.vertices,Split.edges,Split.faces)
    except (ValueError,AssertionError,IndexError,AttributeError,StopIteration,ZeroDivisionError):restore(saved);continue
    after_merge=snapshot();base=iv()
    # Prefer the original interface endpoints; small native endpoint shifts diversify geometry.
    for attempt in range(48):
     proposals+=1
     if proposals>3000:break
     restore(after_merge)
     def locate(p,jitter):
      vertex=next((v for v in merged.vertices if Graph.vecDist(v.p,p)<1e-8),None)
      if vertex is not None:
       if jitter and vertex.num not in protected_vertices and attempt>=10:
        incident=[e for e in merged.edges if vertex in (e.tail,e.head) and Graph.vecDist(e.tail.p,e.head.p)>.16]
        if incident:
         e=incident[int(rng.integers(len(incident)))];length=Graph.vecDist(e.tail.p,e.head.p);fraction=min(.4,float(rng.uniform(.075,.15))/length);t=fraction if e.tail is vertex else 1-fraction
         return None,e,Graph.Vector(e.tail.p.x+t*(e.head.p.x-e.tail.p.x),e.tail.p.y+t*(e.head.p.y-e.tail.p.y))
       return vertex,None,vertex.p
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
     possible=[]
     for k in range(7):
      proposed=base+new_ends+k
      if tier=='complex' and ((old_iv<lower and proposed>old_iv and proposed<=upper) or (old_iv>=lower and lower<=proposed<=upper)):possible.append(k)
      if tier=='simple' and proposed<=upper:possible.append(k)
     possible.sort(key=lambda k:(100 if tier=='complex' and lower==upper and lower-(base+new_ends+k)==1 else 0,abs(k-max(0,desired))))
     if not possible:continue
     count=possible[attempt%len(possible)]
     dx,dy=pb.x-pa.x,pb.y-pa.y;length=math.hypot(dx,dy)
     if count and (attempt//max(1,len(possible)))%2==1:
      phase=attempt//max(1,len(possible));amplitude=[.03,.05,.06,.08][(phase//2)%4]
      normal=sum(dx*(q.y-pa.y)-dy*(q.x-pa.x) for q in old_points[1:-1])
      amplitude*=1 if normal>=0 else -1
      fractions=[.5] if count==1 else np.linspace(.3,.7,count) if count==2 else np.linspace(.2,.8,count)
      heights=[1.,.58,1.] if count==3 else [1.]*count
      nodes=[Graph.Vector(pa.x+dx*t-dy/length*amplitude*h,pa.y+dy*t+dx/length*amplitude*h) for t,h in zip(fractions,heights)]
      if any(Graph.vecDist(x,y)<.06 for x,y in zip([pa]+nodes,nodes+[pb])):continue
     elif count:
      gap=.071 if va is not None and vb is not None else .061
      use_old=attempt>=12 and len(old_points)>2
      if use_old:
       lengths=[0.]
       for a0,b0 in zip(old_points,old_points[1:]):lengths.append(lengths[-1]+Graph.vecDist(a0,b0))
       def base_point(t):
        distance=t*lengths[-1];j=min(len(lengths)-2,max(0,int(np.searchsorted(lengths,distance))-1));fraction=(distance-lengths[j])/max(1e-9,lengths[j+1]-lengths[j]);a0,b0=old_points[j],old_points[j+1];return Graph.Vector(a0.x+(b0.x-a0.x)*fraction,a0.y+(b0.y-a0.y)*fraction)
      else:
       def base_point(t):return Graph.Vector(pa.x+dx*t,pa.y+dy*t)
      def clearance(p):return min([Graph.vecDist(p,v.p) for v in merged.vertices]+[Graph.distPointFromEdge(p,e.tail.p,e.head.p) for e in merged.edges])
      valid=[];runs=[]
      for t in np.linspace(.05,.95,37):
       q=base_point(float(t))
       if Graph.pointInsideFace(q,merged) and clearance(q)>=gap:
        valid.append(float(t))
       else:
        if valid:runs.append(valid);valid=[]
      if valid:runs.append(valid)
      if not runs:continue
      interval=max(runs,key=len);lo,hi=interval[0],interval[-1]
      if hi-lo<.025:continue
      first_anchor=va is not None and va.num in protected_vertices;last_anchor=vb is not None and vb.num in protected_vertices
      span=hi-lo;compression=[.55,.75,1.][(attempt//3)%3];mid=(lo+hi)/2;start=lo if first_anchor else mid-span*compression/2;stop=hi if last_anchor else mid+span*compression/2
      fractions=[(lo+hi)/2] if count==1 else np.linspace(start,stop,count)
      amp=[.018,.028,.04,.06][(attempt//max(1,len(possible)))%4]*(1 if attempt%2 else -1);nodes=[]
      for j,t in enumerate(fractions):
       q=base_point(float(t));offset=0. if count>1 and ((j==0 and first_anchor) or (j==count-1 and last_anchor)) else amp*(-1)**j;nodes.append(Graph.Vector(q.x-dy/length*offset,q.y+dx/length*offset))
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
      if Graph.pointInsideFace(rep_a,children[1]) and Graph.pointInsideFace(rep_b,children[0]):children.reverse()
      elif not (Graph.pointInsideFace(rep_a,children[0]) and Graph.pointInsideFace(rep_b,children[1])) and np.linalg.norm(cs[0]-center_a)+np.linalg.norm(cs[1]-center_b)>np.linalg.norm(cs[1]-center_a)+np.linalg.norm(cs[0]-center_b):children.reverse()
      children[0]._origin_label=origin_a;children[1]._origin_label=origin_b
      FinalizeFaces.FinalizeFaces(Split.vertices,Split.edges,Split.faces);new_iv=iv()
      progress=(new_iv>old_iv and new_iv<=upper) if tier=='complex' and old_iv<lower else (lower<=new_iv<=upper) if tier=='complex' else new_iv<=upper
      if not progress or len([f for f in Split.faces if f.bounded])!=n or not GraphCheck.GraphCheck(Split.vertices,Split.edges,Split.faces):continue
      if lower<=new_iv<=upper:
       from certify_native_task_proposal_v95_Dec14 import certify
       candidate=Graph.Map(Split.vertices,Split.edges,Split.faces,(1,1));candidate.generation_trace=list(B.generation_trace);candidate.source_face_origins={f._origin_label:f for f in Split.faces if f.bounded};candidate.source_inputs=inputs
       if not certify(candidate,seed,request):continue
      B.generation_trace.append(dict(split_type='native_union_then_resplit',sampling_policy='fixed-N native local retessellation',old_IV=old_iv,new_IV=new_iv,new_path_bends=count,source_endpoints=[[old_a.p.x,old_a.p.y],[old_b.p.x,old_b.p.y]],new_endpoints=[[pa.x,pa.y],[pb.x,pb.y]]));success=True;changed=True;break
     except (ValueError,AssertionError,IndexError,AttributeError,StopIteration,ZeroDivisionError):continue
    if success:break
    failed_interfaces.add(interface_key(old_points))
    restore(saved)
    if proposals>3000:break
   if not success:break
  if not changed or not lower<=iv()<=upper:raise ValueError('native_retessellation_target_not_reached')
 result=Graph.Map(Split.vertices,Split.edges,Split.faces,(1,1));result.generation_trace=list(B.generation_trace);result.source_face_origins={f._origin_label:f for f in Split.faces if f.bounded};result.source_inputs=inputs
 if signature(native_graph(result))==signature(graph):raise ValueError('retessellation_did_not_change_physical_geometry')
 return result
