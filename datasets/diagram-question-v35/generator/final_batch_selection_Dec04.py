"""Final accepted-only answer quotas and soft family mixing over valid candidates.
No diagram generation, task geometry filtering or global-structure classification.
Strict primary-category capacities prevent filling a missing answer with its opposite.
Sparse integer selection enforces one distinct geometry across the whole batch.
"""
import collections,copy,hashlib,json,math,random
from pathlib import Path
import numpy as np
from scipy.optimize import Bounds,LinearConstraint,milp
from scipy.sparse import coo_matrix
from shared_edge_wording import clarify_shared_edges
from reference_label_numbering import internal
from review_answer_sampling import categories,classify,category_weights
from unique_diagram_policy_Dec03 import signature
from batch_layout_sampling_Dec04 import describe

VERSION=1
POLICY='Count only final selected items. Apply feasible per-setting answer quotas after all task filters. Never reuse diagram geometry across settings. Mix available layout and construction families with soft selection penalties; report missing categories and family/topology concentration. Geometry validity, adopted local bounds and global policy are never relaxed.'
def token(value):return json.dumps(value,sort_keys=True,separators=(',',':'))
def setting(item):
 return (item['condition_id'],item['property_level'],item['feature_level'],item['region_count'],item.get('global_tier',item.get('global_condition','unspecified')))
def grouped_setting(item,grouping='exact'):
 k=setting(item)
 if grouping=='exact':return k
 if grouping=='local_feasibility':return k[:3]+('any',k[4])
 raise ValueError('Unknown selection grouping '+grouping)
def request_key(request):return (request['condition_id'],request['property_level'],request['feature_level'],request['region_count'],request['global_tier'])
def definition(cid,p,f):
 if cid in {'C-057','C-120'}:
  from intersection_answer_sampling import feasible_categories
  allowed=feasible_categories(p,f);weights=dict.fromkeys(allowed,1)
 elif cid=='C-099':allowed=tuple(range(min(3,int(p),int(f))+1));weights=dict.fromkeys(allowed,1)
 elif cid=='C-060':allowed=tuple(range(int(p)));weights=dict.fromkeys(allowed,1)
 elif cid in {'C-014','C-028','C-091'}:allowed=('Clockwise','Counterclockwise');weights=dict.fromkeys(allowed,1)
 elif cid in {'C-074','C-095','C-116'}:allowed=('Yes','No');weights=dict.fromkeys(allowed,1)
 elif cid=='C-081':allowed=('v1','v2');weights=dict.fromkeys(allowed,1)
 else:
  allowed=categories(cid,p);weights=category_weights(cid,p,allowed) if allowed else {}
 return {token(a):float(weights[a]) for a in allowed}
def primary(item):
 x=internal(item);cid=x['condition_id'];e=x.get('evidence',{});p=x['property_level']
 if cid in {'C-057','C-120'}:
  from intersection_answer_sampling import classify as intersection_category
  ns=set(e['candidate_neighbors']);return token(intersection_category(ns,ns&set(e['crossed_regions'])))
 if cid=='C-099':return token(len(set(e['candidate_neighbors'])&set(e['crossed_regions'])))
 if cid=='C-060':return token(x['question_inputs']['candidate_regions'].index(x['answer']))
 if cid in {'C-014','C-028','C-091','C-074','C-095','C-116','C-081'}:return token(x['answer'])
 return token(classify(cid,item)) if categories(cid,p) else None

def apportion(weights,count,seed):
 """Largest-remainder rounding with seeded tie order; targets never use pool yield."""
 if not weights:return {}
 total=sum(weights.values());raw={k:count*v/total for k,v in weights.items()};out={k:math.floor(v) for k,v in raw.items()};rng=random.Random(seed);tie={k:rng.random() for k in weights}
 order=sorted(weights,key=lambda k:(raw[k]-out[k],tie[k]),reverse=True)
 for k in order[:count-sum(out.values())]:out[k]+=1
 return out

def prepare(item,root,graph=None):
 x=copy.deepcopy(item)
 if graph is None:graph=json.loads((Path(root)/x['graph_path']).read_text())
 if x['condition_id']=='C-106':
  from c106_edge_locators import apply_edge_descriptions
  apply_edge_descriptions(x,graph)
 clarify_shared_edges(x,graph)
 x['diagram_signature']=signature(graph);x['layout_metadata']=describe(graph,x)
 if x['layout_metadata']['region_count']!=x['region_count']:raise ValueError('Recorded region count does not match graph')
 x['answer_quota_category']=primary(x)
 from rotation_direction_sampling import INSTRUCTION_TYPES,instruction
 x['rotation_quota_category']=x['question_inputs'].get('traversal_direction',instruction(x.get('question',''))) if x['condition_id'] in INSTRUCTION_TYPES else None
 from extension_direction_sampling import EXTENSION_TYPES,source_edges,direction_bin
 es=source_edges(internal(x)['question_inputs'])
 pts={v['id']:(v['x'],v['y']) for v in graph['vertices']}
 x['extension_orientation_bin']=direction_bin(pts[es[0][0]],pts[es[0][1]]) if x['condition_id'] in EXTENSION_TYPES and es else None
 return x

def plan_requests(requests,seed):
 plans={}
 for r in sorted(requests,key=lambda r:token(request_key(r))):
  key=request_key(r)
  if key in plans:raise ValueError('Duplicate requested setting '+str(key))
  if not isinstance(r['count'],int) or r['count']<1:raise ValueError('count must be a positive integer')
  weights=definition(*key[:3]);salt=int(hashlib.sha256(token(key).encode()).hexdigest()[:12],16)
  plans[key]={'request':dict(r),'weights':weights,'quota':apportion(weights,r['count'],seed+salt)}
 return plans

def select(candidates,requests,root,seed=0,time_limit=60,forbidden_signatures=(),grouping='exact'):
 plans=plan_requests(requests,seed);prepared=[];rejected=collections.Counter();seen=set()
 for item in candidates:
  if grouped_setting(item,grouping) not in plans:rejected['outside_requested_setting']+=1;continue
  x=prepare(item,root)
  if x.get('diagram_path') and not (Path(root)/x['diagram_path']).is_file():rejected['missing_rendered_image']+=1;continue
  key=grouped_setting(x,grouping);cat=x['answer_quota_category'];weights=plans[key]['weights']
  if weights and cat not in weights:raise ValueError('Candidate category contradicts task policy: '+str((key,cat)))
  if x['diagram_signature'] in forbidden_signatures:rejected['reserved_geometry']+=1;continue
  identity=(key,x['diagram_signature'],x.get('question'),x.get('answer'))
  if identity in seen:rejected['duplicate_candidate']+=1;continue
  seen.add(identity);prepared.append(x)
 prepared.sort(key=lambda x:token((grouped_setting(x,grouping),x['diagram_signature'],x.get('question',''),x['answer'])))
 groups=collections.defaultdict(list);geometries=collections.defaultdict(list)
 for i,x in enumerate(prepared):groups[grouped_setting(x,grouping)].append(i);geometries[x['diagram_signature']].append(i)
 costs=[];integrality=[];lb=[];ub=[];constraints=[]
 for x in prepared:
  # Readability/background preference only breaks ties after quota and diversity.
  score=float(x.get('_range_score',x.get('selection_score',0))) if isinstance(x.get('_range_score',x.get('selection_score',0)),(int,float)) else 0
  costs.append(-10000-.01*math.tanh(score));integrality.append(1);lb.append(0);ub.append(1)
 def constraint(indices,upper):constraints.append((dict.fromkeys(indices,1.),-np.inf,float(upper)))
 def soft_cap(indices,cap,penalty):
  j=len(costs);costs.append(penalty);integrality.append(0);lb.append(0);ub.append(np.inf);row=dict.fromkeys(indices,1.);row[j]=-1.;constraints.append((row,-np.inf,float(cap)))
 for key,plan in plans.items():
  inds=groups[key];n=plan['request']['count'];constraint(inds,n)
  if plan['quota']:
   for cat,cap in plan['quota'].items():constraint([i for i in inds if prepared[i]['answer_quota_category']==cat],cap)
  rotations={prepared[i]['rotation_quota_category'] for i in inds}-{None}
  if rotations:
   for rotation in ('Clockwise','Counterclockwise'):constraint([i for i in inds if prepared[i]['rotation_quota_category']==rotation],math.ceil(n/2))
  for field,penalty in [('family',3.),('construction_family',2.)]:
   bins=collections.defaultdict(list)
   for i in inds:bins[prepared[i]['layout_metadata'][field]].append(i)
   if bins:
    cap=math.ceil(n/len(bins))
    for values in bins.values():soft_cap(values,cap,penalty)
  orientations=collections.defaultdict(list)
  for i in inds:
   v=prepared[i]['extension_orientation_bin']
   if v is not None:orientations[v].append(i)
  for values in orientations.values():soft_cap(values,math.ceil(n/6),1.)
 # Preserve the existing whole-batch C008 bare-frame-corner ceiling.
 c008=[i for i,x in enumerate(prepared) if x['condition_id']=='C-008']
 if c008:
  row={i:(3. if prepared[i]['question_inputs'].get('target_kind')=='bare_frame_corner' else -1.) for i in c008};constraints.append((row,-np.inf,0.))
 for inds in geometries.values():constraint(inds,1)
 # Avoid selecting the same target template in both structural variants; coarse
 # fingerprints are soft only and may recur where the task requires that shape.
 screens=collections.defaultdict(list)
 for i,x in enumerate(prepared):
  m=x['layout_metadata'];key=grouped_setting(x,grouping)
  if m['target_shape_screen']:screens[('shape',key[:4],m['target_shape_screen'])].append(i)
  screens[('topology',key[:4],m['topology_screen'])].append(i)
 for inds in screens.values():
  if len(inds)>1:soft_cap(inds,1,.5)
 if prepared:
  rr=[];cc=[];vv=[];lower=[];upper=[]
  for r,(row,a,b) in enumerate(constraints):
   for c,v in row.items():rr.append(r);cc.append(c);vv.append(v)
   lower.append(a);upper.append(b)
  matrix=coo_matrix((vv,(rr,cc)),shape=(len(constraints),len(costs))).tocsc()
  result=milp(np.array(costs),integrality=np.array(integrality),bounds=Bounds(lb,ub),constraints=LinearConstraint(matrix,lower,upper),options={'time_limit':time_limit})
  if result.x is None:chosen=[]
  else:chosen=[prepared[i] for i,v in enumerate(result.x[:len(prepared)]) if v>.5]
  solver={'status':int(result.status),'message':result.message,'optimal':result.status==0,'mip_gap':float(result.mip_gap) if getattr(result,'mip_gap',None) is not None else None}
 else:chosen=[];solver={'status':None,'message':'No eligible candidates','optimal':False}
 report=audit(chosen,requests,root,seed,prepared=prepared,grouping=grouping);report.update(solver=solver,candidate_rejections=dict(rejected),selection_policy=POLICY)
 # Audit hard invariants independently from solver output; never publish a bad batch.
 if report['hard_violations']:raise ValueError('Final batch invariants failed: '+str(report['hard_violations']))
 return chosen,report

def audit(items,requests,root,seed=0,prepared=None,grouping='exact'):
 plans=plan_requests(requests,seed);xs=[prepare(x,root) for x in items];pool=prepared or [];groups=collections.defaultdict(list);available=collections.defaultdict(list);violations=[]
 for x in xs:
  k=grouped_setting(x,grouping)
  if k not in plans:violations.append('Unrequested selected setting '+str(k))
  groups[k].append(x)
 for x in pool:available[grouped_setting(x,grouping)].append(x)
 signatures=[x['diagram_signature'] for x in xs]
 if len(signatures)!=len(set(signatures)):violations.append('Repeated diagram geometry in final batch')
 c008=[x for x in xs if x['condition_id']=='C-008']
 if c008 and 4*sum(x['question_inputs'].get('target_kind')=='bare_frame_corner' for x in c008)>len(c008):violations.append('C008 bare frame-corner ceiling exceeded')
 settings=[];layout_warnings=[]
 for key,plan in plans.items():
  ys=groups[key];candidates=available[key];n=plan['request']['count'];counts=collections.Counter(x['answer_quota_category'] for x in ys);wanted=plan['quota'];observed=dict(counts);deficits={c:t-counts[c] for c,t in wanted.items() if counts[c]<t}
  if len(ys)>n:violations.append('Too many accepted items '+str(key))
  if any(c not in wanted or counts[c]>wanted[c] for c in counts) and wanted:violations.append('Answer quota exceeded '+str(key))
  rotation=collections.Counter(x['rotation_quota_category'] for x in ys if x['rotation_quota_category'])
  if any(v>math.ceil(n/2) for v in rotation.values()):violations.append('Rotation balance capacity exceeded '+str(key))
  family=collections.Counter(x['layout_metadata']['family'] for x in ys);construction=collections.Counter(x['layout_metadata']['construction_family'] for x in ys);shapes=collections.Counter(x['layout_metadata']['target_shape_screen'] for x in ys if x['layout_metadata']['target_shape_screen']);topologies=collections.Counter(x['layout_metadata']['topology_screen'] for x in ys);available_families=sorted({x['layout_metadata']['family'] for x in candidates});orient=collections.Counter(x['extension_orientation_bin'] for x in ys if x['extension_orientation_bin'] is not None)
  if len(ys)>=2 and len(family)<2:layout_warnings.append({'setting':list(key),'warning':'One observed layout family; pool cannot establish varied layouts.' if len(available_families)<2 else 'One observed layout family despite alternatives; inspect joint quota/geometry limitations.'})
  if any(v>1 for v in shapes.values()):layout_warnings.append({'setting':list(key),'warning':'Repeated target-shape screen; inspect whether construction templates dominate.'})
  settings.append({'setting':list(key),'requested':n,'accepted':len(ys),'missing_items':n-len(ys),'answer_targets':wanted,'answer_counts':observed,'answer_shortfalls':deficits,'candidate_answer_counts':dict(collections.Counter(x['answer_quota_category'] for x in candidates)),'region_count_counts':dict(collections.Counter(x['region_count'] for x in ys)),'rotation_counts':dict(rotation),'target_location_counts':dict(collections.Counter(x.get('evidence',{}).get('target_location','unrecorded') for x in ys)),'start_location_counts':dict(collections.Counter(x.get('evidence',{}).get('start_location','unrecorded') for x in ys)),'reference_location_counts':dict(collections.Counter(x.get('evidence',{}).get('reference_location','unrecorded') for x in ys)),'extension_bin_counts':dict(orient),'raw_answer_counts':dict(collections.Counter(x['answer'] for x in ys)),'layout_family_counts':dict(family),'construction_family_counts':dict(construction),'available_layout_families':available_families,'target_shape_screens':dict(shapes),'topology_screens':dict(topologies),'answer_by_layout':{c:dict(collections.Counter(x['layout_metadata']['family'] for x in ys if x['answer_quota_category']==c)) for c in counts},'rounding_omits_categories':[c for c in wanted if plan['weights'][c]>0 and wanted[c]==0],'quota_note':'No primary-category target was previously specified for this task; raw distribution reported.' if not wanted else 'Integer targets use existing weights; small batches may not represent every category.'})
 return {'grouping_mode':grouping,'version':VERSION,'accepted_items':len(xs),'requested_items':sum(r['count'] for r in requests),'hard_violations':violations,'quota_complete':not violations and all(not s['missing_items'] and not s['answer_shortfalls'] for s in settings),'global_standard_status':'Not decided by this selector; eligibility must be established upstream after William confirms the policy.','layout_warnings':layout_warnings,'settings':settings,'limitations':['Layouts/topology/shape screens are soft proxies, not global-complexity thresholds or isomorphism proofs.','A quota deficit records finite candidate-pool coverage, not geometric impossibility.','One preview per setting cannot establish within-setting balance.','No new quotas are invented for numerical/ranking answers without a declared policy; their observed answers are reported.']}

def write_report_html(report,path):
 import html
 esc=html.escape
 rows=[]
 for s in report['settings']:
  rows.append('<tr><td>'+esc(str(s['setting']))+'</td><td>'+str(s['accepted'])+' / '+str(s['requested'])+'</td><td><pre>'+esc(json.dumps(s['answer_counts'],indent=2))+'</pre></td><td><pre>'+esc(json.dumps(s['answer_shortfalls'],indent=2))+'</pre></td><td><pre>'+esc(json.dumps(s['layout_family_counts'],indent=2))+'</pre></td><td><pre>'+esc(json.dumps(s['construction_family_counts'],indent=2))+'</pre></td></tr>')
 text='<!doctype html><html lang="en"><meta charset="utf-8"><title>Final batch distribution report</title><style>body{font:16px/1.5 system-ui;margin:25px;color:#20384a}table{border-collapse:collapse}td,th{border:1px solid #ccd;padding:8px;vertical-align:top}pre{white-space:pre-wrap;max-width:280px}</style><h1>Final accepted batch report</h1><p>Accepted '+str(report['accepted_items'])+' / '+str(report['requested_items'])+'. Quotas complete: '+str(report['quota_complete'])+'.</p><p>'+esc(report['global_standard_status'])+'</p><p>Only the final selected list is counted. Candidate search successes are not final acceptances. Missing quotas are reported without changing task filters.</p><h2>Final checks</h2><pre>'+esc(json.dumps({'hard_violations':report['hard_violations'],'layout_warnings':report['layout_warnings'],'solver':report.get('solver')},indent=2))+'</pre><h2>Actual distributions by setting</h2><table><tr><th>Type / local / N / structure</th><th>Accepted / requested</th><th>Answers</th><th>Missing answer quotas</th><th>Layouts</th><th>Construction families</th></tr>'+''.join(rows)+'</table><h2>Interpretation</h2><p>'+esc(' '.join(report['limitations']))+'</p></html>'
 Path(path).write_text(text)

def accepted_ledger(items):
 return [dict(item_id=x.get('item_id'),setting=list(setting(x)),diagram_seed=x.get('diagram_seed'),diagram_signature=x['diagram_signature'],answer=x['answer'],answer_category=x['answer_quota_category'],rotation=x['rotation_quota_category'],layout_family=x['layout_metadata']['family'],construction_family=x['layout_metadata']['construction_family']) for x in items]
