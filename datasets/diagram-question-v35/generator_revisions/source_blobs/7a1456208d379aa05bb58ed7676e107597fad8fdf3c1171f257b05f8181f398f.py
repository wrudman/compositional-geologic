"""Accepted-only factorial selection with cross-N quotas and pair-gap constraints."""
from pathlib import Path
import collections,json,math,hashlib
import numpy as np
from scipy.optimize import milp,Bounds,LinearConstraint
from scipy.sparse import coo_matrix
from final_batch_selection_Dec04 import definition,apportion,setting,primary,prepare

def cell(x):return setting(x)
def group(k):return k[:3]+(k[4],)
def tok(k):return json.dumps(k,separators=(',',':'))
def select(items,requests,root,seed,time_limit=90,infeasible=(),required_cells=()):
 root=Path(root);forbidden=set(infeasible);req={tuple(r[k] for k in ['condition_id','property_level','feature_level','region_count','global_tier']):r for r in requests};xs=[];seen=set()
 for x in items:
  k=cell(x)
  if k not in req or tok(k) in forbidden:continue
  ident=(k,x['diagram_signature'],x.get('answer_quota_category'),x.get('rotation_quota_category'),x.get('extension_orientation_bin'))
  if ident in seen:continue
  seen.add(ident);xs.append(x)
 # Simplicity is optimized jointly under quotas, geometry uniqueness and pair gaps.
 # Do not prune higher-IV valid alternatives before applying those global constraints.
 exact=collections.defaultdict(list);geoms=collections.defaultdict(list);groups=collections.defaultdict(list);plans=collections.defaultdict(list)
 for k in req:
  if tok(k) not in forbidden:plans[group(k)].append(k)
 for i,x in enumerate(xs):exact[cell(x)].append(i);geoms[x['diagram_signature']].append(i);groups[group(cell(x))].append(i)
 costs=[-100000.0 for x in xs];lb=[0.]*len(xs);ub=[1.]*len(xs);integrality=[1]*len(xs);rows=[]
 def add(row,upper):rows.append((row,float(upper)))
 def cap(inds,upper):add(dict.fromkeys(inds,1.),upper)
 def soft(inds,upper,weight):
  j=len(costs);costs.append(weight);lb.append(0.);ub.append(np.inf);integrality.append(0);r=dict.fromkeys(inds,1.);r[j]=-1.;add(r,upper)
 for k in required_cells:
  if not exact.get(k):raise ValueError("Missing required candidates for "+tok(k))
  add(dict.fromkeys(exact[k],-1.),-1)
 for inds in exact.values():cap(inds,1)
 for inds in geoms.values():cap(inds,1)
 quotas={}
 for g,keys in plans.items():
  inds=groups[g];weights=definition(*g[:3]);salt=int(hashlib.sha256(tok(g).encode()).hexdigest()[:10],16);q=apportion(weights,len(keys),seed+salt);quotas[g]=q
  for category,count in q.items():cap([i for i in inds if xs[i]['answer_quota_category']==category],count)
  if any(xs[i].get('rotation_quota_category') for i in inds):
   for rotation in ['Clockwise','Counterclockwise']:cap([i for i in inds if xs[i].get('rotation_quota_category')==rotation],math.ceil(len(keys)/2))
  for field,weight in [('family',3.),('construction_family',2.)]:
   bins=collections.defaultdict(list)
   for i in inds:bins[xs[i]['layout_metadata'][field]].append(i)
   for ids in bins.values():soft(ids,math.ceil(len(keys)/max(1,len(bins))),weight)
  bins=collections.defaultdict(list)
  for i in inds:bins[xs[i].get('layout_macro_family',xs[i].get('construction_mode','unknown'))].append(i)
  for ids in bins.values():soft(ids,max(1,math.ceil(len(keys)*.6)),4.)
  bins=collections.defaultdict(list)
  for i in inds:
   if xs[i].get('extension_orientation_bin') is not None:bins[xs[i]['extension_orientation_bin']].append(i)
  for ids in bins.values():soft(ids,math.ceil(len(keys)/6),1.)
 # Each selected pair must meet the confirmed minimum difference. Singles are explicit.
 pairkeys={k[:4] for k in req}
 for p in pairkeys:
  si=exact.get(p+('simple',),[]);ci=exact.get(p+('complex',),[]);gap=math.ceil(.75*p[3])
  for v in {xs[i]['layout_metadata']['internal_vertices'] for i in si}:
   a=[i for i in si if xs[i]['layout_metadata']['internal_vertices']>=v];b=[i for i in ci if xs[i]['layout_metadata']['internal_vertices']<v+gap]
   if a and b:cap(a+b,1)
  # Prefer distinct region-adjacency patterns within each matched setting.
  # One item per tier is already enforced, so excess one means a repeated pattern.
  by_pattern=collections.defaultdict(list)
  for i in si+ci:
   pattern=xs[i]['layout_metadata'].get('topology_screen')
   if pattern:by_pattern[pattern].append(i)
  for ids in by_pattern.values():
   if len({xs[i]['global_tier'] for i in ids})==2:soft(ids,1,12.)
  if si and ci:
   j=len(costs);costs.append(-2.);lb.append(0.);ub.append(1.);integrality.append(1);add({j:1.,**dict.fromkeys(si,-1.)},0);add({j:1.,**dict.fromkeys(ci,-1.)},0)
 c008=[i for i,x in enumerate(xs) if x['condition_id']=='C-008']
 if c008:add({i:(3. if xs[i]['question_inputs'].get('target_kind')=='bare_frame_corner' else -1.) for i in c008},0)
 if xs:
  rr=[];cc=[];vv=[];upper=[]
  for j,(row,u) in enumerate(rows):
   for k,v in row.items():rr.append(j);cc.append(k);vv.append(v)
   upper.append(u)
  A=coo_matrix((vv,(rr,cc)),shape=(len(rows),len(costs))).tocsc()
  result=milp(np.array(costs),integrality=np.array(integrality),bounds=Bounds(lb,ub),constraints=LinearConstraint(A,-np.inf,upper),options={'time_limit':time_limit})
  chosen=[xs[i] for i,v in enumerate(result.x[:len(xs)]) if v>.5] if result.x is not None else []
  primary_status=int(result.status);secondary=None
  if result.x is not None:
   from scipy.sparse import vstack
   n=len(xs);count=len(chosen);cardinality=coo_matrix(([1.]*n,([0]*n,list(range(n)))),shape=(1,len(costs))).tocsc();A2=vstack([A,cardinality]).tocsc()
   lower2=np.r_[np.full(len(upper),-np.inf),count];upper2=np.r_[np.asarray(upper),count]
   objective=np.array(costs)*1e-5
   for i,x in enumerate(xs):objective[i]=float(x['layout_metadata']['internal_vertices']) if x['global_tier']=='simple' else abs(x['layout_metadata']['internal_vertices']-2.5*x['region_count'])*1e-5
   secondary=milp(objective,integrality=np.array(integrality),bounds=Bounds(lb,ub),constraints=LinearConstraint(A2,lower2,upper2),options={'time_limit':time_limit})
   if secondary.x is not None:chosen=[xs[i] for i,v in enumerate(secondary.x[:len(xs)]) if v>.5]
  solver={'status':int(result.status),'message':result.message,'optimal':result.status==0,'secondary_status':int(secondary.status) if secondary is not None else None,'secondary_message':secondary.message if secondary is not None else None}
 else:chosen=[];solver={'status':None,'message':'No candidates'}
 # Independent accounting of the final list, not search successes.
 obs=collections.defaultdict(list);actual=collections.defaultdict(list);pairs=collections.defaultdict(dict);violations=[]
 for x in chosen:obs[cell(x)].append(x);actual[group(cell(x))].append(x);pairs[cell(x)[:4]][x['global_tier']]=x
 if len({x['diagram_signature'] for x in chosen})!=len(chosen):violations.append('Repeated diagram')
 for k,a in obs.items():
  if len(a)>1:violations.append('Repeated exact setting '+tok(k))
 for k,p in pairs.items():
  if len(p)==2 and p['complex']['layout_metadata']['internal_vertices']-p['simple']['layout_metadata']['internal_vertices']<math.ceil(.75*k[3]):violations.append('Pair gap '+tok(k))
 distributions=[]
 for g,keys in plans.items():
  a=actual[g];counts=collections.Counter(x['answer_quota_category'] for x in a);q=quotas[g]
  if q and any(c not in q or v>q[c] for c,v in counts.items()):violations.append('Answer quota exceeded '+tok(g))
  rot=collections.Counter(x['rotation_quota_category'] for x in a if x.get('rotation_quota_category'))
  if any(v>math.ceil(len(keys)/2) for v in rot.values()):violations.append('Rotation quota exceeded '+tok(g))
  distributions.append(dict(group=list(g),requested=len(keys),accepted=len(a),answer_targets=q,answer_counts=dict(counts),answer_shortfalls={c:v-counts[c] for c,v in q.items() if counts[c]<v},raw_answers=dict(collections.Counter(x['answer'] for x in a)),region_counts=dict(collections.Counter(x['region_count'] for x in a)),layouts=dict(collections.Counter(x['layout_metadata']['family'] for x in a)),macro_layouts=dict(collections.Counter(x.get('layout_macro_family','unknown') for x in a)),rotation_counts=dict(rot)))
 if violations:raise ValueError(violations)
 missing=[dict(request=req[k],reason='infeasible_under_retained_filters' if tok(k) in forbidden else 'not_selected_with_current_pool_and_quotas') for k in req if k not in obs]
 matching_layouts=[list(k) for k,p in pairs.items() if len(p)==2 and p['simple']['layout_metadata'].get('topology_screen') and p['simple']['layout_metadata']['topology_screen']==p['complex']['layout_metadata'].get('topology_screen')]
 return chosen,dict(layout_pairs_for_review=matching_layouts,requested_items=len(req),accepted_items=len(chosen),complete_pairs=sum(len(v)==2 for v in pairs.values()),missing_items=len(missing),missing=missing,distributions=distributions,hard_violations=violations,solver=solver,quota_grouping='question type + local variable(s) + global tier, across N; exact N cells still have capacity one',simple_policy='jointly minimize simple internal vertices after maximizing accepted coverage, subject to unchanged final quotas, unique geometry and pair-gap constraints',expected_unavailable=len(forbidden),release_ready=all(x['reason']=='infeasible_under_retained_filters' for x in missing) and all(not x['answer_shortfalls'] for x in distributions))
