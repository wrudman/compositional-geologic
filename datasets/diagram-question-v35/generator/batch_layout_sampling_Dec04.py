"""Geometry-based layout families and rotation/label-invariant diversity screens.
These describe candidates; none is a new global-complexity or validity cutoff.
"""
import collections,hashlib,math
from c038_edge_chain import assess_layout

def describe(graph,item):
 pts={v['id']:(v['x'],v['y']) for v in graph['vertices']};rs={r['label']:r['vertex_ids'] for r in graph['regions']};adj={v:set() for v in pts};owners=collections.defaultdict(set);polygons={};areas={};touches={};corner_lists={};raw={}
 def cross(a,b):return a[0]*b[1]-a[1]*b[0]
 def sub(a,b):return a[0]-b[0],a[1]-b[1]
 def frame(v):return any(abs(pts[v][axis]-side)<1e-8 for axis,lim in enumerate(graph.get('bounds',[1,1])) for side in (0,lim))
 concave=0
 for f,vs in rs.items():
  a2=sum(cross(pts[a],pts[b]) for a,b in zip(vs,vs[1:]+vs[:1]));areas[f]=abs(a2)/2;sign=1 if a2>0 else -1;cs=[];raw[f]=set()
  for i,v in enumerate(vs):
   a,b=vs[i-1],vs[(i+1)%len(vs)];adj[v].update((a,b));owners[v].add(f);raw[f].add((v,b));t=cross(sub(pts[v],pts[a]),sub(pts[b],pts[v]));concave+=sign*t< -1e-9
   if abs(t)>1e-9:cs.append(v)
  corner_lists[f]=cs;polygons[f]=[pts[v] for v in cs];touches[f]=any(frame(v) for v in vs)
 neighbors={f:{g for g in rs if f!=g and any((b,a) in raw[g] for a,b in raw[f])} for f in rs}
 bends=[]
 for v,ns in adj.items():
  if len(ns)==2 and not frame(v):
   a,b=sorted(ns)
   if abs(cross(sub(pts[v],pts[a]),sub(pts[b],pts[v])))>1e-9:bends.append(v)
 source=item.get('question_inputs',{}).get('source_regions',[]);target=item.get('question_inputs',{}).get('target_region');strip=bool(source) and len(source)>=4 and assess_layout([polygons[f] for f in source])['strip_like_layout']
 surrounding=False
 if target in rs:
  ns=neighbors[target];surrounding=not touches[target] and len(ns)>=4 and sum(touches[f] for f in ns)/len(ns)>=.8 and sum(len(polygons[f])==4 for f in ns)/len(ns)>=.6
 junction=max(map(len,owners.values()),default=0)
 # This is a coarse family screen. E.g. junctions required by the task remain valid.
 family='strip_like' if strip else 'central_surrounded' if surrounding else 'high_order_contacts' if junction>=6 else 'distributed_bends' if len({tuple(sorted(owners[v])) for v in bends})>=3 else 'irregular_path' if bends else 'straight_partition'
 trace=graph.get('generation_trace',[]);labels=' '.join(str(t.get('sampling_policy','')) for t in trace).lower();mode=item.get('construction_mode',item.get('sampling_policy','unknown'))
 if any(x in labels for x in ['contact','c100','c097','c121']):construction='directed_contacts'
 elif any(str(t.get('split_type','')).endswith('Path') or t.get('is_path_split') for t in trace):construction='native_path'
 elif trace:construction='native_straight'
 else:construction='unrecorded'
 colors={f:str(len(neighbors[f])) for f in rs}
 for _ in range(4):colors={f:hashlib.sha256((colors[f]+'|'+'|'.join(sorted(colors[n] for n in neighbors[f]))).encode()).hexdigest()[:16] for f in rs}
 topology=hashlib.sha256('|'.join(sorted(colors.values())).encode()).hexdigest()
 # Polygon shape fingerprint: cyclic normalized pairwise distances. Rotation,
 # scale, translation and reflection do not create another target shape bucket.
 shape=None
 if target in polygons:
  ps=polygons[target];scale=math.sqrt(areas[target]);n=len(ps);encodings=[]
  for order in (ps,list(reversed(ps))):
   for offset in range(n):
    seq=order[offset:]+order[:offset];encodings.append(tuple(round(math.dist(seq[i],seq[j])/scale,7) for i in range(n) for j in range(i+1,n)))
  shape=hashlib.sha256(repr((n,min(encodings))).encode()).hexdigest()
 return {'family':family,'construction_family':construction,'construction_mode':mode,'topology_screen':topology,'target_shape_screen':shape,'region_count':len(rs),'internal_vertices':sum(not frame(v) for v in pts),'internal_bends':len(bends),'concave_corners':int(concave),'bend_interfaces':len({tuple(sorted(owners[v])) for v in bends}),'target_area_fraction':areas.get(target),'target_location':None if target not in rs else 'frame' if touches[target] else 'interior'}

def choose_mode(modes,attempt_counts,accepted_family_counts,seed):
 """Explore every supplied mode, then favor underrepresented construction families.
 Passed candidates guide exploration; they do NOT increment final answer quotas.
 """
 import random
 rng=random.Random(seed)
 def family(m):
  return 'directed_contacts' if 'contact' in m else 'native_straight' if m in {'straight','protected','global_simple'} else 'native_path'
 unexplored=[m for m in modes if attempt_counts.get(m,0)==0]
 if unexplored:return rng.choice(unexplored)
 # Nonzero exploration probability prevents an infeasible family from starving
 # productive modes. Failed geometry never counts as an accepted family.
 weights=[1/((1+accepted_family_counts.get(family(m),0))*math.sqrt(1+attempt_counts.get(m,0))) for m in modes]
 return rng.choices(modes,weights=weights,k=1)[0]
