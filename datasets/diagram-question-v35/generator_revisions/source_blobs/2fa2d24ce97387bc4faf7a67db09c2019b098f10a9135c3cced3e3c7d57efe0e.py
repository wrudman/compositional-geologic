"""New fixed-N geometry through native split and simple-boundary union operations.
All new paths pass the original native split checks; final task/global checks remain upstream.
"""
from pathlib import Path
import json,math,numpy as np
import Graph,Split,BuildRandomMap as B,FinalizeFaces,GraphCheck
from load_native_graph_Dec04 import load
from trial_native_transactions_Dec11 import transactions,snapshot,restore,validate_active

TOPOLOGICAL={'C-003','C-009','C-012','C-055','C-057','C-060','C-097','C-098','C-099','C-100','C-101','C-102','C-120','C-123'}
def merge_native(a,b):
 selected={a,b};boundary=[e for f in selected for e in f.edges if e.reverse.leftFace not in selected];outgoing={e.tail:e for e in boundary}
 if not boundary or len(outgoing)!=len(boundary):raise ValueError('reroute_union_pinched')
 ordered=[];edge=boundary[0]
 while edge not in ordered:
  ordered.append(edge);edge=outgoing.get(edge.head)
  if edge is None:raise ValueError('reroute_union_not_closed')
 if edge is not ordered[0] or len(ordered)!=len(boundary):raise ValueError('reroute_union_has_hole')
 merged=Graph.Face(ordered,True);merged._origin_label=getattr(b,'_origin_label',b.letter)
 if merged.area<.008-1e-9:raise ValueError('reroute_union_area')
 Split.faces[:]=[f for f in Split.faces if f not in selected]+[merged]
 if not validate_active():raise ValueError('reroute_union_native_graph_check')
 return merged

def make_map(seed,n,tier,request,variant=0):
 if tier!='simple':raise ValueError('simple_variation_requires_simple')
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
 lower=sum(1e-8<v.p.x<1-1e-8 and 1e-8<v.p.y<1-1e-8 for v in Split.vertices)+1;upper=int(request.get('_simple_max_iv',math.floor(2.5*n+1)-math.ceil(.75*n)))
 iv=lambda:sum(1e-8<v.p.x<1-1e-8 and 1e-8<v.p.y<1-1e-8 for v in Split.vertices)
 with transactions():
  for iteration in range(25):
   current=iv()
   if lower<=current<=upper:break
   if current>upper:raise ValueError('reroute_source_over_target')
   options=[];seen=set()
   for e in Split.edges:
    if not e.leftFace.bounded or not e.reverse.leftFace.bounded:continue
    key=frozenset((e.tail.num,e.head.num))
    if key in seen:continue
    seen.add(key)
    if on_source(e):continue
    if e.leftFace in protected_faces or e.reverse.leftFace in protected_faces:continue
    length=math.hypot(e.head.p.x-e.tail.p.x,e.head.p.y-e.tail.p.y)
    if length<.24:continue
    options.append((length*(.8+.4*float(rng.random())),e))
   options.sort(key=lambda x:-x[0]);success=False
   for _,edge in options[:25]:
    for e in (edge,edge.reverse):
     owner,neighbor=e.leftFace,e.reverse.leftFace;va,vb=e.tail,e.head;dx,dy=vb.p.x-va.p.x,vb.p.y-va.p.y;length=math.hypot(dx,dy)
     # Interior endpoints leave every original junction and source vertex unchanged.
     if upper-current>=3 and length>=.32:
      count=min(3,max(1,lower-current-2),upper-current-2)
      margin=max(.06/length,.24);pa=Graph.Vector(va.p.x+margin*dx,va.p.y+margin*dy);pb=Graph.Vector(vb.p.x-margin*dx,vb.p.y-margin*dy);span=1-2*margin
      for k in range(count,0,-1):
       for amplitude in (.075,.095,.12):
        fractions=np.linspace(1/(k+1),k/(k+1),k);heights=[amplitude]*(k) if k<=2 else [amplitude+.03,amplitude,amplitude+.03]
        nodes=[Graph.Vector(pa.x+span*dx*t-dy/length*h,pa.y+span*dy*t+dx/length*h) for t,h in zip(fractions,heights)]
        if not all(Split.is_geometrically_clean(p,owner,min_gap=.06) for p in nodes):continue
        saved=snapshot();before_faces=set(Split.faces)
        try:
         if not Split.SplitFaceSameEdgePath(owner,e,pa,pb,nodes):restore(saved);continue
         newfaces=set(Split.faces)-before_faces;sliver=next(f for f in newfaces if va not in f.vertices and vb not in f.vertices)
         for kept in newfaces-{sliver}:kept._origin_label=getattr(owner,'_origin_label',owner.letter)
         merge_native(sliver,neighbor);FinalizeFaces.FinalizeFaces(Split.vertices,Split.edges,Split.faces)
         if len([f for f in Split.faces if f.bounded])!=n or not GraphCheck.GraphCheck(Split.vertices,Split.edges,Split.faces):raise ValueError('same_edge_reroute_native_graph_check')
         B.generation_trace.append(dict(split_type='native_SameEdgePath_then_union',sampling_policy='fixed-N native boundary rerouting with preserved junctions',old_edge=[va.num,vb.num],new_bends=k+2,path=[[p.x,p.y] for p in nodes]));success=True;break
        except (ValueError,AssertionError,IndexError,AttributeError,StopIteration,ZeroDivisionError):restore(saved)
       if success:break
     if success:break
     if va.num in protected_vertices or vb.num in protected_vertices:continue
     limit=min(3 if length<.65 else 5,upper-current,max(1,int(length/.05)-1));wanted=min(limit,lower-current)
     for count in range(wanted,0,-1):
      if count==1:fractions=[.5];amplitudes=[max(.08,.20*length)]
      else:
       lo=max(1/(count+1),.075/length);fractions=np.linspace(lo,1-lo,count)
       amplitudes=[.13 if j%2==0 else .075 for j in range(count)];amplitudes[-1]=.13
       if count==2:amplitudes=[max(.08,.16*length)]*2
      for scale in (.83,1.,1.15):
       adjusted=[max(.072,a*scale) for a in amplitudes];nodes=[Graph.Vector(va.p.x+dx*t-dy/length*a,va.p.y+dy*t+dx/length*a) for t,a in zip(fractions,adjusted)]
       if any(Graph.vecDist(a,b)<.06 for a,b in zip([va.p]+nodes,nodes+[vb.p])):continue
       saved=snapshot()
       try:
        before_faces=set(Split.faces)
        if not Split.SplitFaceVVPath(owner,va,vb,nodes):restore(saved);continue
        sliver=e.leftFace
        if sliver is owner or sliver is neighbor or sliver not in Split.faces:raise ValueError('reroute_sliver_not_found')
        for kept in set(Split.faces)-before_faces-{sliver}:kept._origin_label=getattr(owner,'_origin_label',owner.letter)
        merge_native(sliver,neighbor)
        if len([f for f in Split.faces if f.bounded])!=n:raise ValueError('reroute_changed_N')
        FinalizeFaces.FinalizeFaces(Split.vertices,Split.edges,Split.faces)
        if not GraphCheck.GraphCheck(Split.vertices,Split.edges,Split.faces):raise ValueError('reroute_final_native_graph_check')
        if min(f.area for f in Split.faces if f.bounded)<.008-1e-9:raise ValueError('reroute_final_area')
        B.generation_trace.append(dict(split_type='native_VVPath_then_union',sampling_policy='fixed-N native boundary rerouting',old_edge=[va.num,vb.num],new_bends=count,path=[[p.x,p.y] for p in nodes]));success=True;break
       except (ValueError,AssertionError,IndexError,AttributeError,ZeroDivisionError):restore(saved)
      if success:break
     if success:break
    if success:break
   if not success:raise ValueError('no_native_reroute_remaining')
  if not lower<=iv()<=upper:raise ValueError('native_reroute_target_not_reached')
 result=Graph.Map(Split.vertices,Split.edges,Split.faces,(1,1));result.generation_trace=list(B.generation_trace);result.source_face_origins={f._origin_label:f for f in Split.faces if f.bounded};result.source_inputs=inputs;return result
