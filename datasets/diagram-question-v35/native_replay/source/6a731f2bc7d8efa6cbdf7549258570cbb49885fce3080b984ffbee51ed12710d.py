"""Canonical batch entrypoint: valid candidates -> final quotas/mixing -> audited manifest.
Default is plan-only. Global eligibility is external and must be confirmed before
collection. Existing native split methods, renderer and stream filters are retained.
"""
import argparse,collections,contextlib,copy,hashlib,importlib,io,json,os,signal,tempfile,time
from pathlib import Path
from unittest.mock import patch
import DrawGraph,GraphCheck
from generate_all_simple_review_Nov26 import read_specs,stream,key,boundary,insideframe
from generate_five_region_HK_dataset_Nov27 import make_map,dump,OUT as REVIEW_DATA
from taxonomy_geometry_20261112 import MapView
from cross_local_levels_Dec04 import pairs
from final_batch_selection_Dec04 import select,prepare,request_key,setting,primary,plan_requests,write_report_html,accepted_ledger
from batch_candidate_guidance_Dec04 import targets_for_pool,apply_targets,guide_secondary_axes
from batch_layout_sampling_Dec04 import choose_mode
from native_batch_constructors_Dec04 import available_modes,build as build_native_candidate

ROOT=Path(__file__).resolve().parent
DEFAULT_MODES={'simple':['straight','protected','one_bend','two_bends'],'complex':['global_complex_early','global_complex','three_bends','one_bend','straight']}
def expand_requests(config,specs):
 if 'requests' in config:requests=copy.deepcopy(config['requests'])
 else:
  from generate_five_region_HK_dataset_Nov27 import levels
  counts=config['region_counts'];size=config['examples_per_setting'];requests=[]
  for cid in config.get('question_types',sorted(specs)):
   row=specs[cid];ps,fs=levels(row['I']),levels(row['K']);mid=lambda vs:None if vs[0] is None else (vs[0]+vs[-1]+1)//2
   slots=pairs(row) or [(ps[0],fs[0]),(row.get('_review_middle_property',mid(ps)),row.get('_review_middle_feature',mid(fs))),(ps[-1],fs[-1])]
   for p,f in slots:
    for n in counts:
     if cid=='C-002' and p!=n:continue
     for tier in config.get('global_tiers',['simple','complex']):requests.append(dict(condition_id=cid,property_level=p,feature_level=f,region_count=n,global_tier=tier,count=size))
 from generate_five_region_HK_dataset_Nov27 import levels
 for r in requests:
  c=r['condition_id'];row=specs[c]
  for field,axis in [('property_level','I'),('feature_level','K')]:
   vals=levels(row[axis]);v=r[field]
   if (vals[0] is None and v is not None) or (vals[0] is not None and (v is None or not vals[0]<=v<=vals[-1])):raise ValueError('Requested level outside adopted bounds: '+str(r))
  if r['region_count']<2:raise ValueError('Region count must be at least 2')
  if c=='C-002' and r['region_count']!=r['property_level']:raise ValueError('C002 local count must equal region count')
 if not requests:raise ValueError('No requested settings; fill the explicit region-count grid and per-setting counts before generation.')
 plan_requests(requests,config['seed']);return requests

def extra_controls(item,graph):
 """Preserve post-stream frame-reference restrictions in the current preview path."""
 from reference_label_numbering import internal
 x=internal(item);c=x['condition_id'];inp=x['question_inputs'];pts={v['id']:(v['x'],v['y']) for v in graph['vertices']}
 if c in {'C-036','C-106','C-113','C-120'}:
  es=inp.get('edges',inp.get('extension_edges',[inp.get('source_edge')]))
  for e in es:
   if e and any(abs(pts[e[0]][axis]-side)<1e-8 and abs(pts[e[1]][axis]-side)<1e-8 for axis,lim in enumerate(graph['bounds']) for side in (0,lim)):return False
 return True

def load_global_filter(config):
 policy=config.get('global_policy',{})
 if policy.get('status')!='confirmed':raise ValueError('Global complexity standard is pending William. Plan-only is available; collection requires a confirmed upstream eligibility rule.')
 name=policy.get('eligibility_callable')
 if not name or ':' not in name:raise ValueError('Confirmed policy must name an eligibility_callable module:function; no structural thresholds are guessed.')
 module,func=name.split(':',1);return getattr(importlib.import_module(module),func)

def generate(config,out,collect=False,select_only=False,resume=False):
 out=Path(out).resolve()
 if out==REVIEW_DATA.resolve() or REVIEW_DATA.resolve() in out.parents:raise ValueError('Use a separate batch output directory, not the active review dataset.')
 specs=read_specs();requests=expand_requests(config,specs);out.mkdir(parents=True,exist_ok=True)
 program_files=sorted(p.name for p in ROOT.glob('*.py'))+['local_review_decisions_Dec03.json','geo_bench_question_taxonomy_final (Nov 26th).xlsx']
 hashes={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in program_files}
 digest=hashlib.sha256(json.dumps({'config':config,'specs':specs,'code':hashes},sort_keys=True).encode()).hexdigest()
 manifest={'config':config,'requests':requests,'request_count':len(requests),'requested_items':sum(r['count'] for r in requests),'specifications':specs,'code_sha256':hashes,'plan_sha256':digest,'global_standard_status':config.get('global_policy',{}).get('status','pending'),'no_generation':not collect}
 existing=out/'plan.json'
 if (collect or select_only) and ((out/'candidate_pool.json').exists() or (out/'dataset.json').exists()) and existing.exists() and json.loads(existing.read_text())['plan_sha256']!=digest:raise ValueError('Existing output has a different config/spec/code plan. Use a new output directory.')
 dump(out/'plan.json',manifest)
 if not collect and not select_only:return manifest
 candidates=[];attempts=[]
 if (resume or select_only) and (out/'candidate_pool.json').exists():
  saved=json.loads((out/'candidate_pool.json').read_text())
  if saved['plan_sha256']!=digest:raise ValueError('Candidate checkpoint provenance mismatch')
  candidates=saved['items'];attempts=saved['attempts']
 if collect:
  eligibility=load_global_filter(config);(out/'graphs').mkdir(exist_ok=True);(out/'images').mkdir(exist_ok=True)
  controls=config.get('generation_controls',{})
  contexts=collections.defaultdict(list)
  for r in requests:contexts[r['region_count'],r['global_tier']].append(r)
  old=os.getcwd()
  def timeout(*_):raise TimeoutError('Per-map candidate-search time limit')
  oldhandler=signal.signal(signal.SIGALRM,timeout)
  try:
   with tempfile.TemporaryDirectory(prefix='balanced-native-') as tmp:
    os.chdir(tmp)
    for context_index,((n,tier),reqs) in enumerate(sorted(contexts.items())):
     if tier not in controls or 'minimum_region_area' not in controls[tier]:raise ValueError('Specify the unchanged minimum_region_area control for '+tier)
     modes=available_modes(tier,[r['condition_id'] for r in reqs],n,config.get('construction_modes',{}).get(tier));ctx_attempts=[a for a in attempts if (a['region_count'],a['global_tier'])==(n,tier)];mode_counts=collections.Counter(a['mode'] for a in ctx_attempts)
     for i in range(len(ctx_attempts),config.get('max_maps_per_context',300)):
      # Reserve stable disjoint seed intervals across N/tier contexts and attempts.
      seed=config['seed']+context_index*1000000+i
      eligible_pool=[x for x in candidates if setting(x)[3:]==(n,tier)]
      targets,pending=targets_for_pool(eligible_pool,reqs,config['seed'],config.get('pool_multiplier',4),exploration_seed=seed)
      if not pending:pending=reqs # Extra exploration can still resolve uniqueness/layout conflicts.
      accepted_families=collections.Counter(x['layout_metadata']['construction_family'] for x in eligible_pool)
      mode=choose_mode(modes,mode_counts,accepted_families,seed);mode_counts[mode]+=1
      attempt={'region_count':n,'global_tier':tier,'index':i,'seed':seed,'mode':mode,'pool_candidates_added':0};start=time.monotonic()
      try:
       signal.alarm(config.get('seconds_per_map',5))
       with contextlib.redirect_stdout(io.StringIO()),patch.object(DrawGraph,'DrawGraph',lambda *a:None):m=build_native_candidate(seed,mode,n,tier)
       if not GraphCheck.GraphCheck(m.vertices,m.edges,m.faces):raise ValueError('Native graph check failed')
       V=MapView(m)
       if len(V.fs)!=n:raise ValueError('Constructor region count differs from the requested fixed N')
       V.seed=seed;V.global_condition=tier;V.c042_preserve_lower=True
       if min(V.areas.values())<controls[tier]['minimum_region_area']:raise ValueError('Existing minimum region area control')
       graph={'bounds':[1,1],'coordinate_system':'origin_bottom_left','vertices':[{'id':v.num,'x':v.p.x,'y':v.p.y} for v in m.vertices],'regions':[{'label':f.letter,'vertex_ids':[v.num for v in boundary(f)],'corner_vertex_ids':[v.num for v in V.cv[f]]} for f in V.fs],'generation_trace':m.generation_trace}
       # Eligibility is upstream of quota counting; the selector does not invent a global label.
       if not eligibility(graph,tier,n,config['global_policy']):raise ValueError('Confirmed global eligibility rule not met')
       apply_targets(V,pending,targets);guide_secondary_axes(V,eligible_pool,pending,seed);need={}
       for r in pending:need.setdefault(r['condition_id'],[]).append((r['property_level'],r['feature_level']))
       per_map=[];buckets=set()
       for x in stream(V,specs,need):
        if not extra_controls(x,graph):continue
        x.update(global_tier=tier,region_count=n,diagram_seed=seed,interior_vertex_count=sum(insideframe(v) for v in m.vertices),construction_mode=mode,sampling_policy=mode,generation_controls=controls[tier],graph_path=f'graphs/map_{seed}.json',diagram_path=f'images/map_{seed}.png')
        x=prepare(x,out,graph);k=setting(x);target=targets.get(k)
        if target is not None and x['answer_quota_category']!=target:continue
        identity=(k,x['answer_quota_category'],x['rotation_quota_category'],x['extension_orientation_bin'])
        if identity in buckets:continue
        buckets.add(identity);per_map.append(x)
       if per_map:
        signal.alarm(0)
        with contextlib.redirect_stdout(io.StringIO()):DrawGraph.DrawGraph(m.faces,1,1)
        dump(out/f'graphs/map_{seed}.json',graph);(out/f'images/map_{seed}.png').write_bytes(Path('Attempt1_color.png').read_bytes());candidates.extend(per_map);attempt['pool_candidates_added']=len(per_map)
      except (ValueError,AssertionError,StopIteration,ZeroDivisionError,TimeoutError) as e:attempt['error']=str(e)
      finally:signal.alarm(0)
      attempt['seconds']=round(time.monotonic()-start,3);attempts.append(attempt)
      if (i+1)%20==0:
       dump(out/'candidate_pool.json',dict(plan_sha256=digest,items=candidates,attempts=attempts));print(n,tier,i+1,'candidate pool',len(candidates),flush=True)
  finally:os.chdir(old);signal.signal(signal.SIGALRM,oldhandler)
  dump(out/'candidate_pool.json',dict(plan_sha256=digest,items=candidates,attempts=attempts))
 chosen,report=select(candidates,requests,out,config['seed'],config.get('selection_time_limit',60))
 report['global_standard_status']=manifest['global_standard_status'];report['release_ready']=report['quota_complete'] and not report['layout_warnings'] and not any(s['rounding_omits_categories'] for s in report['settings']) and manifest['global_standard_status']=='confirmed'
 for i,x in enumerate(chosen):x['item_id']=f"{x['condition_id']}_N{x['region_count']}_{x['global_tier']}_p{x['property_level']}_f{x['feature_level']}_{i+1:05d}"
 dump(out/'batch_report.json',report);write_report_html(report,out/'batch_report.html');dump(out/'accepted_ledger.json',accepted_ledger(chosen));dump(out/'dataset.json',dict(plan_sha256=digest,config=config,specifications=specs,items=chosen,report_path='batch_report.json',release_ready=report['release_ready'],selection_stage='final accepted only'))
 from validate_final_batch_Dec04 import validate as validate_final
 validation=validate_final(out,check_commit=False);report['validation']=validation
 if validation['issues']:report['release_ready']=False
 dataset=json.loads((out/'dataset.json').read_text());dataset['release_ready']=report['release_ready'];dump(out/'dataset.json',dataset)
 dump(out/'batch_report.json',report);write_report_html(report,out/'batch_report.html')
 dump(out/'batch_commit.json',{'plan_sha256':digest,'sha256':{name:hashlib.sha256((out/name).read_bytes()).hexdigest() for name in ['dataset.json','batch_report.json','accepted_ledger.json']}})
 print(json.dumps({'accepted':len(chosen),'requested':report['requested_items'],'quota_complete':report['quota_complete'],'layout_warnings':len(report['layout_warnings']),'release_ready':report['release_ready']}),flush=True);return report

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--config',type=Path,required=True);p.add_argument('--out',type=Path,required=True);mode=p.add_mutually_exclusive_group();mode.add_argument('--plan-only',action='store_true');mode.add_argument('--collect',action='store_true');mode.add_argument('--select-only',action='store_true');p.add_argument('--resume',action='store_true');a=p.parse_args();result=generate(json.loads(a.config.read_text()),a.out,a.collect,a.select_only,a.resume)
 if not a.collect and not a.select_only:print(json.dumps({'plan_only':True,'settings':result['request_count'],'requested_items':result['requested_items'],'global_standard_status':result['global_standard_status']}))
if __name__=='__main__':main()
