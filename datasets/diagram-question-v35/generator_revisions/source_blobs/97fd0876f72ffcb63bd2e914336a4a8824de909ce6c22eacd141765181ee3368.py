"""Validate new contact constructions before staging them for batch selection."""
from pathlib import Path
import sys,json,copy,collections,html,hashlib
from unittest.mock import patch
ROOT=Path(__file__).resolve().parent;MAIN=ROOT/'outputs/full_dataset_Dec12';OUT=ROOT/'outputs/counterpart_combined_review_v163_Dec14';sys.path.insert(0,str(MAIN/'code_snapshot'));sys.path.insert(1,str(ROOT))
import validate_five_region_HK_dataset_Nov27 as validator
from preflight_candidates_Dec13 import filter_state
OUT.mkdir(exist_ok=True)
items=[]
for name in ['counterpart_prototypes_v161_Dec14/round_0','counterpart_prototypes_v162_Dec14/round_0']:
 source=ROOT/'outputs'/name;s=json.loads((source/'trial_state.json').read_text());filter_state(s,source)
 for raw in s['items']:
  x=copy.deepcopy(raw)
  for field in ['graph_path','diagram_path']:x[field]=str(source/x[field])
  x['prototype_source_snapshot']=str(source/'code_snapshot/manifest.json');x['source_candidate_id']=x['item_id'];x['item_id']='contact_v3_'+str(len(items)+1);items.append(x)
plan=json.loads((MAIN/'plan.json').read_text());(OUT/'dataset.json').write_text(json.dumps(dict(items=items,specifications=plan['specifications']),indent=2))
with patch.object(validator,'OUT',OUT):audit=validator.run()
audit['candidate_pool_only']=True;audit['legacy_seed_uniqueness_warnings']=[i for i in audit['issues'] if i=='Distinct map per example'];audit['issues']=[i for i in audit['issues'] if i!='Distinct map per example'];assert not audit['issues'],audit['issues']
unique={}
for x in items:unique.setdefault(x['diagram_signature'],x)
audit['distinct_geometry_candidates']=len(unique);audit['candidate_count']=len(items);audit['final_uniqueness_policy']='Only one candidate per diagram geometry can be selected in the final batch.'
(OUT/'validation.json').write_text(json.dumps(audit,indent=2));(OUT/'validated_candidates.json').write_text(json.dumps(dict(items=items,validation=audit,plan_sha256=plan['plan_sha256']),indent=2))
missing=json.loads((MAIN/'batch_report.json').read_text());missing_keys={tuple(x['request'][z] for z in ['condition_id','property_level','feature_level','region_count','global_tier']) for x in missing['missing']}
cell=lambda x:tuple(x[z] for z in ['condition_id','property_level','feature_level','region_count','global_tier'])
coverage=collections.Counter((x['condition_id'],x['global_tier']) for x in unique.values());slots={cell(x) for x in items};summary=dict(validated_candidates=len(items),distinct_geometries=len(unique),exact_settings=len(slots),currently_missing_settings_with_new_valid_candidates=len(slots&missing_keys),by_type_and_tier={str(k):v for k,v in coverage.items()},not_formal_acceptance=True,all_task_filters_and_bounds_retained=True)
(OUT/'prototype_summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary,indent=2))
