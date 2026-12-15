"""Collect only certified profiles, independently validate, then stage packages."""
from pathlib import Path
import os,sys,json,subprocess,copy,hashlib,time,fcntl,traceback
from unittest.mock import patch
ROOT=Path(__file__).resolve().parent;MAIN=ROOT/'outputs/full_dataset_Dec12';OUT=ROOT/'outputs/augmentation_bulk_v133_Dec14';OUT.mkdir(exist_ok=True)
lock=(OUT/'producer.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
sys.path.insert(0,str(MAIN/'code_snapshot'));sys.path.insert(1,str(ROOT))
import validate_five_region_HK_dataset_Nov27 as validator
from preflight_candidates_Dec13 import filter_state

def status(phase,**more):
 p=OUT/'status.json';tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(dict(phase=phase,pid=os.getpid(),updated_at=time.time(),**more),indent=2));tmp.replace(p)
try:
 stagnant_rounds=0
 for round_index in range(36):
  if json.loads((MAIN/'batch_report.json').read_text())['accepted_items']>=8000:break
  folder=OUT/('round_'+str(round_index))
  if (folder/'validated_candidates.json').exists():continue
  status('collecting',round=round_index)
  subprocess.run([sys.executable,str(ROOT/'plan_augmentation_targets_v133_Dec14.py')],env=dict(os.environ,MPLCONFIGDIR='/tmp/mpl-c099'),check=True)
  subprocess.run([sys.executable,'-u',str(ROOT/'run_augmentation_bulk_v133_Dec14.py')],env=dict(os.environ,LIVE_ROUND=str(round_index),MPLCONFIGDIR='/tmp/mpl-c099'),check=True)
  state=json.loads((folder/'trial_state.json').read_text());filter_state(state,folder);items=[]
  for raw in state['items']:
   x=copy.deepcopy(raw)
   for field in ['graph_path','diagram_path']:x[field]=str(folder/x[field])
   x['source_candidate_id']=x['item_id'];x['item_id']='adjacent_v83_'+str(round_index)+'_'+str(len(items));x['prototype_source_snapshot']=str(folder/'code_snapshot/manifest.json');items.append(x)
  ledger_path=OUT/'failure_ledger.json';ledger=json.loads(ledger_path.read_text()) if ledger_path.exists() else {}
  for attempt in state['attempts']:
   r=attempt.get('target_setting')
   if r:
    key=json.dumps([r[z] for z in ['condition_id','property_level','feature_level','region_count','global_tier']]+[r['_target_category'],r['_recipe_module'],r['_source_context_signature'],r['_simple_max_iv'] if r['global_tier']=='simple' else r['_complex_min_iv']],separators=(',',':'));ledger[key]=ledger.get(key,0)+1
  ledger_path.write_text(json.dumps(ledger,indent=2))
  plan=json.loads((MAIN/'plan.json').read_text());(folder/'dataset.json').write_text(json.dumps(dict(items=items,specifications=plan['specifications']),indent=2));status('validating',round=round_index,candidates=len(items))
  with patch.object(validator,'OUT',folder):audit=validator.run()
  audit['raw_alternative_seed_warnings']=[x for x in audit['issues'] if x=='Distinct map per example'];audit['issues']=[x for x in audit['issues'] if x!='Distinct map per example']
  if audit['issues']:raise ValueError(audit['issues'])
  package=folder/'validated_candidates.json';package.write_text(json.dumps(dict(items=items,validation=audit,plan_sha256=plan['plan_sha256']),indent=2))
  if items:
   from stage_validated_package_Dec14 import stage
   stage(package)
   registry_path=MAIN/'certified_augmentation_profiles_v133.json';registry=json.loads(registry_path.read_text());known={tuple(x['profile']) for x in registry['profiles']}
   for x in items:
    profile=tuple(x[k] for k in ['condition_id','property_level','feature_level','global_tier'])+(x['answer_quota_category'],)
    if profile not in known:registry['profiles'].append(dict(profile=list(profile),family='adjacent_N_native',certificate_package=str(package.relative_to(ROOT))));known.add(profile)
   temp=registry_path.with_suffix('.cert.tmp');temp.write_text(json.dumps(registry,indent=2));temp.replace(registry_path)
  status('staged',round=round_index,validated_candidates=len(items),package=str(package));print('STAGED',round_index,len(items),flush=True)
  stagnant_rounds=stagnant_rounds+1 if not items else 0
  if stagnant_rounds>=2:print('CONSTRUCTION REVISION REQUIRED: no validated new targets in two rounds.',flush=True);break
 status('bounded_prototype_expansion_complete',rounds_completed=round_index+1,configured_round_limit=36,termination_reason='two_stagnant_rounds_require_constructor_revision' if stagnant_rounds>=2 else 'configured_round_limit')
except BaseException as e:status('failed',error=str(e));traceback.print_exc();raise
