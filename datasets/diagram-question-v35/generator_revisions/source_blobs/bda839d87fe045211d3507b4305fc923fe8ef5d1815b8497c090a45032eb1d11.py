"""Discover missing tasks on unused native geometries, without changing diagrams or filters."""
from pathlib import Path
import sys,json,collections,copy,hashlib,signal,time,os
from unittest.mock import patch
ROOT=Path(__file__).resolve().parent;MAIN=ROOT/'outputs/full_dataset_Dec12';OUT=ROOT/'outputs/selected_mining_v96_Dec14';OUT.mkdir(exist_ok=True)
sys.path.insert(0,str(MAIN/'code_snapshot'));sys.path.insert(1,str(ROOT))
import generate_full_dataset_Dec12 as G
import validate_five_region_HK_dataset_Nov27 as validator
from load_native_graph_Dec04 import load
from stage_validated_package_Dec14 import stage
G.ROOT=ROOT
plan=json.loads((MAIN/'plan.json').read_text());pool=json.loads((MAIN/'candidate_pool.json').read_text())['items'];sources={x['diagram_signature']:x for x in pool};existing={(G.cell(x),x['diagram_signature'],x['answer_quota_category']) for x in pool}
ledger_path=OUT/'examined.json';examined=set(json.loads(ledger_path.read_text())) if ledger_path.exists() else set()
def status(**kw):(OUT/'status.json').write_text(json.dumps(dict(pid=os.getpid(),updated_at=G.utc(),**kw),indent=2))
def timeout(*a):raise TimeoutError()
signal.signal(signal.SIGALRM,timeout)
start_batch=len(list(OUT.glob('round_*/validated_candidates.json')))
for batch in range(start_batch,start_batch+20):
 report=json.loads((MAIN/'batch_report.json').read_text())
 if report['accepted_items']>=8000:break
 selected=json.loads((MAIN/'dataset.json').read_text())['items'];used={x['diagram_signature'] for x in selected};partners={G.cell(x):x for x in selected};missing={G.cell(x['request']):x['request'] for x in report['missing']};quota={tuple(x['group']):x['answer_shortfalls'] for x in report['distributions']}
 needs=collections.defaultdict(list)
 for k,r in missing.items():needs[(k[3],k[4])].append(r)
 candidates=[]
 for sig,source in sources.items():
  if sig not in used or sig in examined:continue
  context=(source['region_count'],source['global_tier'])
  reqs=needs[context]
  if not reqs:continue
  candidates.append((len(reqs)+(3 if source['layout_macro_family']=='oblique_irregular' else 0),sig,source))
 candidates.sort(key=lambda z:-z[0]);chosen=candidates[:150]
 if not chosen:break
 folder=OUT/('round_'+str(batch));folder.mkdir(exist_ok=True);G.OUT=folder;items=[];failures=collections.Counter()
 for index,(_,sig,source) in enumerate(chosen):
  examined.add(sig);n,tier=source['region_count'],source['global_tier'];reqs=needs[n,tier];need=collections.defaultdict(list)
  for r in reqs:need[r['condition_id']].append((r['property_level'],r['feature_level']))
  try:
   signal.alarm(6);graph=json.loads((MAIN/source['graph_path']).read_text());m=load(graph);V=G.MapView(m);V.seed=source.get('diagram_seed',source.get('batch_seed',202612120));V.global_condition='unclassified';V.c042_preserve_lower=True
   targets={G.cell(r):max(quota[G.group(G.cell(r))],key=quota[G.group(G.cell(r))].get) for r in reqs if quota.get(G.group(G.cell(r)))}
   G.apply_targets(V,reqs,targets)
   for r in reqs:
    cid,p,f=[r[z] for z in ('condition_id','property_level','feature_level')]
    if cid in {'C-057','C-120'}:V.intersection_answer_category_targets[cid,p,f]=None
    if cid=='C-099':V.c099_answer_count_targets[p,f]=None
   found=set()
   for raw in G.stream(V,plan['specifications'],need):
    if not G.extra_controls(raw,graph):continue
    x=copy.deepcopy(raw);x.update(global_tier=tier,region_count=n,diagram_seed=source.get('diagram_seed'),interior_vertex_count=source['interior_vertex_count'],construction_mode=source.get('construction_mode','native_existing'),generation_controls=plan['config']['generation_controls'])
    x=G.prepare(x,MAIN,graph);k=G.cell(x);category=x['answer_quota_category'];identity=k,sig,category
    if identity in existing or identity in found or k not in missing:continue
    if quota.get(G.group(k)) and quota[G.group(k)].get(category,0)<=0:continue
    partner=partners.get(k[:4]+(('simple' if tier=='complex' else 'complex'),));gap=G.math.ceil(.75*n)
    if partner and (x['interior_vertex_count']-partner['interior_vertex_count'] if tier=='complex' else partner['interior_vertex_count']-x['interior_vertex_count'])<gap:continue
    x.update(item_id='selected96_'+hashlib.sha256(repr(identity).encode()).hexdigest()[:24],batch_seed=source.get('batch_seed',202612120),render_seed=source.get('render_seed'),graph_path=str((MAIN/source['graph_path']).resolve()),diagram_path=str((MAIN/source['diagram_path']).resolve()),layout_macro_family=source['layout_macro_family'],generated_at=G.utc(),source_provenance=dict(kind='alternative_task_on_existing_native_graph',source_candidate_id=source['item_id'],original_provenance=source.get('source_provenance'),source_graph=source['graph_path'],diagram_seed=source.get('diagram_seed'),render_seed=source.get('render_seed')))
    items.append(x);found.add(identity);existing.add(identity)
  except (ValueError,AssertionError,IndexError,AttributeError,KeyError,StopIteration,ZeroDivisionError,TimeoutError) as e:failures[type(e).__name__]+=1
  finally:signal.alarm(0)
  if index%20==0:status(phase='mining',batch=batch,examined=len(examined),new_candidates=len(items),failures=dict(failures));print('MINE',batch,index,len(items),flush=True)
 ledger_path.write_text(json.dumps(sorted(examined)));(folder/'dataset.json').write_text(json.dumps(dict(items=items,specifications=plan['specifications']),indent=2))
 with patch.object(validator,'OUT',folder):audit=validator.run()
 audit['raw_alternative_seed_warnings']=[x for x in audit['issues'] if x=='Distinct map per example'];audit['issues']=[x for x in audit['issues'] if x!='Distinct map per example']
 if audit['issues']:raise ValueError(audit['issues'])
 package=folder/'validated_candidates.json';package.write_text(json.dumps(dict(items=items,validation=audit,plan_sha256=plan['plan_sha256']),indent=2));stage(package)
 status(phase='staged',batch=batch,validated_candidates=len(items),examined=len(examined));print('STAGED',batch,len(items),flush=True)
status(phase='bounded_unused_mining_complete',examined=len(examined))
