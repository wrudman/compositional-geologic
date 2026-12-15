"""Add native background regions only while preserving an exact task instance."""
from unittest.mock import patch
import numpy as np
import math,json
import BuildRandomMap as B,Split,FinalizeFaces,GraphCheck,Graph
from trial_native_transactions_Dec11 import transactions,guarded,snapshot,restore
from contact_background_proposals_Dec11 import split_background
from taxonomy_geometry_20261112 import MapView
from generate_all_simple_review_Nov26 import read_specs,stream
from generate_balanced_dataset_Dec04 import extra_controls

def fixed_n(builder,n,seed,tier,request):
 rng=np.random.default_rng(seed);original=B.BuildRandomMap;specs=read_specs();cid=request['condition_id'];p=request['property_level'];f=request['feature_level']
 def refresh():
  FinalizeFaces.vertices=Split.vertices;FinalizeFaces.edges=Split.edges;FinalizeFaces.faces=Split.faces;FinalizeFaces.FinalizeFaces(Split.vertices,Split.edges,Split.faces)
  m=Graph.Map(Split.vertices,Split.edges,Split.faces,(1,1))
  V=MapView(m);V.seed=seed;V.global_condition='unclassified'
  V.intersection_answer_category_targets={(cid,p,f):None};V.c099_answer_count_targets={(p,f):None}
  if request.get('_target_category') is not None:
   value=json.loads(request['_target_category'])
   if cid in {'C-057','C-120'}:V.intersection_answer_category_targets[cid,p,f]=value
   if cid=='C-099':V.c099_answer_count_targets[p,f]=value
  return V
 guide_line=None;guide_origin=None;witness=None
 def valid_task():
  nonlocal guide_line,guide_origin,witness
  witness=None
  V=refresh()
  if witness is None:
   graph={'bounds':[1,1],'vertices':[{'id':v.num,'x':v.p.x,'y':v.p.y} for v in V.m.vertices]}
   value=json.loads(request['_target_category']) if request.get('_target_category') is not None else None
   if cid in {'C-036','C-038','C-105'}:
    # Start with the edge owners from the independently validated source.
    if cid=='C-036':
     owners={label for group in request['_source_evidence']['crossed_regions'] for label in group}
    elif cid=='C-038':
     owners=set(request['_source_inputs']['source_regions'])
    else:
     owners={request['_source_inputs']['target_region']}
    faces=[face for face in V.fs if getattr(face,'_origin_label',face.letter) in owners]
    if len(faces)!=len(owners):return False
    witness=dict(targets=faces,source=[],reference=None,value=value)
    return True
   if cid=='C-102':
    import itertools
    pairs=[]
    for a,b in itertools.combinations(V.fs,2):
     sa=V.point_ns[a]-{a,b};sb=V.point_ns[b]-{a,b}
     answer='Yes' if sa==sb else 'No'
     if sa and sb and V.all_ns[a]&V.all_ns[b] and len(sa)+len(sb)==int(p) and (value is None or answer==value):pairs.append((a,b))
    if not pairs:return False
    witness=dict(targets=list(pairs[0]),source=[],reference=None,value=value)
    return True
   from final_batch_selection_Dec04 import primary
   import candidate_subset_sampling_Dec04 as subset
   fallback=subset.choose;hints=[];origin={getattr(face,'_origin_label',face.letter):face for face in V.fs}
   for key in ('regions','candidate_regions','source_regions'):
    named=request.get('_source_inputs',{}).get(key,[])
    if named and all(z in origin for z in named):hints.append(tuple(origin[z] for z in named))
   def guided(seq,count,limit,rng):
    if len(seq)==len(V.fs) and all(hasattr(z,'bounded') for z in seq) and set(seq)==set(V.fs):
     selected=[z for z in hints if len(z)==count]
     if selected:return selected+list(fallback(seq,count,max(0,limit-len(selected)),rng))
    return fallback(seq,count,limit,rng)
   with patch.object(subset,'choose',guided):item=next((x for x in stream(V,specs,{cid:[(p,f)]}) if extra_controls(x,graph) and (request.get('_target_category') is None or primary(x)==request['_target_category'])),None)
   if item is None:return False
   inp=item['question_inputs']
   labels=set()
   def scan(value):
    if isinstance(value,str) and value in V.by:labels.add(value)
    elif isinstance(value,dict):
     for v in value.values():scan(v)
    elif isinstance(value,(list,tuple)):
     for v in value:scan(v)
   scan(inp);scan(item.get('evidence',{}).get('crossed_regions',[]));scan(item.get('evidence',{}).get('neighbor_sets',{}));targets=[V.by[z] for z in sorted(labels)]
   if cid=='C-079' and 'vertex_id' in inp:
    targets=[face for face in V.fs if any(v.num==inp['vertex_id'] for v in V.bound[face])]
   if not targets and inp.get('edges'):
    wanted={frozenset(e) for e in inp['edges']}
    targets=[face for face in V.fs if wanted <= {frozenset((e['start'],e['end'])) for e in V.edges[face]}] if False else []
    ids={z for edge in inp['edges'] for z in edge};targets=[face for face in V.fs if ids<= {v.num for v in V.bound[face]}]
   if inp.get('source_edge'):
    vertices_by_id={v.num:v for v in V.m.vertices};a,b=[vertices_by_id[z].p for z in inp['source_edge']];crossed,_=V.line((a.x,a.y),(b.x,b.y));targets=list(set(targets)|set(crossed))
   if not targets:raise ValueError('generic_witness_has_no_protected_faces')
   vertices={v.num:v for v in V.m.vertices};source=[vertices[z] for z in inp.get('source_edge',[])];ref=vertices.get(inp.get('reference_vertex_id'))
   witness=dict(targets=targets,source=source,reference=ref,value=value)
   if source:
    a,b=[v.p for v in source];guide_line=(b.x-a.x,b.y-a.y);guide_origin=(a.x,a.y)
   return True
  targets=witness['targets']
  if any(target not in V.fs for target in targets):return False
  target=targets[0];value=witness['value']
  if cid in {'C-009','C-097','C-100'}:
   ns=V.point_ns[target]
   if len(ns)!=int(p):return False
   contacts=[]
   for neighbor in ns:
    common=set(V.bound[target])&set(V.bound[neighbor])
    if len(common)!=1:return False
    contacts.append(next(iter(common)))
   if cid=='C-100':
    ys=sorted(v.p.y for v in contacts)
    if any(b-a<.08-1e-9 for a,b in zip(ys,ys[1:])):return False
   if cid=='C-097':
    ref=witness['reference']
    if ref is None or any(ref in V.bound[g] for g in ns):return False
    ds=sorted(math.hypot(v.p.x-ref.p.x,v.p.y-ref.p.y) for v in contacts)
    if not ds or ds[0]<=1e-9 or ds[1]/ds[0]<1.2-1e-9:return False
   return True
  if cid=='C-059':
   constituents=set(targets);neighbors=set().union(*(V.all_ns[g] for g in constituents))-constituents
   return len(constituents)==int(p) and len(neighbors)==int(f)
  if cid=='C-121':
   ns=V.edge_ns[target]
   if len(ns)!=int(p):return False
   lengths=[]
   for g in ns:
    edges=[e for e in V.edges[target] if e['meets']=={g}]
    if len(edges)!=1:return False
    lengths.append(edges[0]['length'])
   lengths.sort();return bool(lengths) and all(b/a>=1.2-1e-9 for a,b in zip(lengths,lengths[1:]))
  if cid=='C-102':
   a,b=targets;sa=V.point_ns[a]-{b};sb=V.point_ns[b]-{a}
   return bool(sa) and bool(sb) and bool(V.all_ns[a]&V.all_ns[b]) and len(sa)+len(sb)==int(p) and ('Yes' if sa==sb else 'No')==value
  if cid in {'C-057','C-099','C-120'}:
   from line_crossing_quality import assess_crossed_regions,assess_extra_contacts
   a,b=[(v.p.x,v.p.y) for v in witness['source']];seq,intervals=V.line(a,b);crossed=set(seq)
   if len(crossed)!=int(p):return False
   ns=V.point_ns[target] if cid=='C-099' else V.edge_ns[target] if cid=='C-120' else V.all_ns[target]
   if len(ns)!=int(f):return False
   answer=crossed&ns;category='none' if not answer else 'all' if answer==ns else 'partial'
   if value is not None and (len(answer) if cid=='C-099' else category)!=value:return False
   if not all(0<x<1 and 0<y<1 for x,y in (a,b)):return False
   if not any(min(r,0)-l>1e-8 for l,r,g in intervals) or not any(r-max(l,1)>1e-8 for l,r,g in intervals):return False
   if not assess_crossed_regions({g.letter:V.points[g] for g in crossed},a,b,1)['acceptable']:return False
   if cid=='C-120':
    points={v.num:(v.p.x,v.p.y) for v in V.m.vertices};edges=[(e.tail.num,e.head.num) for e in V.m.edges]
    if not assess_extra_contacts(points,edges,[v.num for v in witness['source']])['acceptable']:return False
   return True
  return True # Only the core faces are protected during padding; the completed map still runs all original task filters.
 def parallel_proposal(face,path=False,bends=2):
  if guide_line is None:return split_background(face,path=path,bends=bends)
  dx,dy=guide_line;length=math.hypot(dx,dy);dx/=length;dy/=length;nx,ny=-dy,dx
  projections=[nx*v.p.x+ny*v.p.y for v in face.vertices];c=float(rng.uniform(min(projections)+.12*(max(projections)-min(projections)),max(projections)-.12*(max(projections)-min(projections))))
  hits=[]
  for edge in face.edges:
   a,b=edge.tail.p,edge.head.p;u0=nx*a.x+ny*a.y;u1=nx*b.x+ny*b.y
   if abs(u1-u0)<1e-10:continue
   t=(c-u0)/(u1-u0)
   if .05<t<.95:
    point=Graph.Vector(a.x+t*(b.x-a.x),a.y+t*(b.y-a.y));hits.append((dx*point.x+dy*point.y,edge,point))
  hits.sort(key=lambda z:z[0])
  if len(hits)<2:return False
  j=int(rng.integers(len(hits)-1));_,ea,pa=hits[j];_,eb,pb=hits[j+1]
  if not path:return Split.SplitFaceEE(face,ea,pa,eb,pb)
  amp=.02+.01*float(rng.random());nodes=[Graph.Vector(pa.x+(pb.x-pa.x)*j/(bends+1)+nx*amp*(-1)**j,pa.y+(pb.y-pa.y)*j/(bends+1)+ny*amp*(-1)**j) for j in range(1,bends+1)]
  return Split.SplitFaceEEPath(face,ea,eb,pa,pb,nodes)
 def build(core_n,*args,**kwargs):
  if core_n>n:raise ValueError('protected_core_exceeds_N')
  core_add=B.AddRandomFace;steps=0;checked=False
  def add(*a,**kw):
   nonlocal steps,checked
   if steps<core_n-1:core_add(*a,**kw);steps+=1;return
   if not checked:
    if not valid_task():raise ValueError('core_has_no_matching_task')
    checked=True
   native_successes=0
   for attempt in range(70):
    if witness is None and not valid_task():raise ValueError('source_witness_lost_after_restore')
    fs=sorted([face for face in Split.faces if face.bounded and face not in witness['targets']],key=lambda z:-z.area)[:8];face=fs[0] if attempt<8 else fs[int(rng.integers(len(fs)))];iv=sum(1e-8<v.p.x<1-1e-8 and 1e-8<v.p.y<1-1e-8 for v in Split.vertices);remaining=n-1-steps;budget=max(round(2.5*n),int(request.get('_complex_min_iv',0)))-iv
    bends=max(1,min(5,round(budget/max(1,remaining))-1));path=tier=='complex' and budget>remaining*1.4
    saved=snapshot()
    def proposal(face,path=False):
     # Budget actual new endpoints, rather than assuming one per split.
     ps=[v.p for v in face.vertices];xmin,xmax=min(v.x for v in ps),max(v.x for v in ps);ymin,ymax=min(v.y for v in ps),max(v.y for v in ps)
     for proposal_index in range(12):
      cx=(xmin+xmax)/2+float(rng.uniform(-.20,.20))*(xmax-xmin);cy=(ymin+ymax)/2+float(rng.uniform(-.20,.20))*(ymax-ymin)
      angle=float(rng.uniform(0,math.pi));dx,dy=math.cos(angle),math.sin(angle)
      if guide_line is not None and proposal_index%3==0:
       dx,dy=guide_line;length=math.hypot(dx,dy);dx/=length;dy/=length
      hits=[]
      for edge in face.edges:
       a,b=edge.tail.p,edge.head.p;ex,ey=b.x-a.x,b.y-a.y;den=ex*dy-ey*dx
       if abs(den)<1e-10:continue
       t=((cx-a.x)*dy-(cy-a.y)*dx)/den
       if .05<t<.95:
        q=Graph.Vector(a.x+t*ex,a.y+t*ey);hits.append(((q.x-cx)*dx+(q.y-cy)*dy,edge,q))
      hits.sort(key=lambda z:z[0])
      intervals=[(a,b) for a,b in zip(hits,hits[1:]) if Graph.pointInsideFace(Graph.Vector((a[2].x+b[2].x)/2,(a[2].y+b[2].y)/2),face)]
      if not intervals:continue
      a,b=intervals[int(rng.integers(len(intervals)))];
      # The unchanged task pipeline verifies new references after each native split.
      pa,pb=a[2],b[2];length=math.hypot(pb.x-pa.x,pb.y-pa.y);ends=sum(1e-8<q.x<1-1e-8 and 1e-8<q.y<1-1e-8 for q in (pa,pb));desired_gain=max(round(budget/max(1,remaining)),min(8,budget-2*max(0,remaining-1)));nodes_needed=max(0,min(12,desired_gain-ends)) if tier=='complex' else 0
      nodes_needed=min(nodes_needed,max(0,int(length/.07)-1))
      if not nodes_needed:return Split.SplitFaceEE(face,a[1],pa,b[1],pb)
      vx,vy=pb.x-pa.x,pb.y-pa.y
      baseline=min(nodes_needed,max(0,min(12,round(budget/max(1,remaining))-ends))) if tier=='complex' else 0
      for count_nodes in range(nodes_needed,baseline-1,-1):
       if count_nodes==0:return Split.SplitFaceEE(face,a[1],pa,b[1],pb)
       for factor in (.10,.16,.24,.34):
        amp=length/(count_nodes+1)*factor
        compression=float(rng.choice([.5,.7,1.]));fractions=.5+(np.linspace(1/(count_nodes+1),count_nodes/(count_nodes+1),count_nodes)-.5)*compression
        nodes=[Graph.Vector(pa.x+vx*t-vy/length*amp*(-1)**j,pa.y+vy*t+vx/length*amp*(-1)**j) for j,t in enumerate(fractions)]
        saved_path=snapshot()
        if Split.SplitFaceEEPath(face,a[1],b[1],pa,pb,nodes):return True
        restore(saved_path)

     return False
    if guarded(proposal,face,path):
     native_successes+=1
     new_iv=sum(1e-8<v.p.x<1-1e-8 and 1e-8<v.p.y<1-1e-8 for v in Split.vertices)
     eligible=(new_iv<=int(request.get('_simple_max_iv',math.floor(2.5*n+1)-math.ceil(.75*n)))) if tier=='simple' else new_iv<=math.floor(2.5*n+1) and (remaining!=1 or abs(new_iv-2.5*n)<=1 and new_iv>=int(request.get('_complex_min_iv',0)))
     if eligible and valid_task():
      B.generation_trace.append({'split_type':'EEPath' if path else 'EE','sampling_policy':'native front-loaded vertex budget with exact task preservation'});steps+=1;return
    restore(saved)
   raise ValueError(f'no_task_preserving_background_split:{steps+1}/{n}:native={native_successes}')
  with patch.object(B,'AddRandomFace',add):return original(n,*args,**kwargs)
 with transactions(),patch.object(B,'BuildRandomMap',build):return builder()
