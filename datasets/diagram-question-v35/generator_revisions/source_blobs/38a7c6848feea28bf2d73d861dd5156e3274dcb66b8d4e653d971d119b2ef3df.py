"""Archive used native-construction source snapshots without modifying the frozen baseline."""
from pathlib import Path
import json,hashlib,ast,re,shutil
ROOT=Path(__file__).resolve().parent;MAIN=ROOT/'outputs/full_dataset_Dec12';OUT=MAIN/'code_revisions/Dec14_full_native_expansion';OUT.mkdir(exist_ok=True)
blobs=OUT/'source_blobs';blobs.mkdir(exist_ok=True);snapshots={};files={};seeds=set()
for p in ROOT.glob('*.py'):
 match=re.search(r'_v(\d+)_Dec14',p.stem)
 if match and int(match[1])>=60:seeds.add(p)
for name in ['verify_legacy_render_replay_Dec14.py','recover_legacy_render_Dec14.py','replay_glyph_search_Dec14.py','trial_selection_by_type_Dec14.py','verify_selection_trial_Dec14.py','stage_validated_package_Dec14.py','physical_geometry_signature_Dec14.py','audit_physical_unique_Dec14.py','archive_native_expansion_Dec14.py','quota_augmentation_targets_v115_Dec14.py','quota_augmentation_targets_v116_Dec14.py']:
 if (ROOT/name).exists():seeds.add(ROOT/name)
pending=list(seeds);seen=set()
while pending:
 p=pending.pop()
 if p in seen:continue
 seen.add(p);data=p.read_bytes();digest=hashlib.sha256(data).hexdigest();(blobs/(digest+'.py')).write_bytes(data);files[p.name]=dict(sha256=digest,blob='source_blobs/'+digest+'.py')
 try:tree=ast.parse(data)
 except SyntaxError:continue
 for node in ast.walk(tree):
  names=[x.name.split('.')[0] for x in node.names] if isinstance(node,ast.Import) else [node.module.split('.')[0]] if isinstance(node,ast.ImportFrom) and node.module else []
  for name in names:
   dep=ROOT/(name+'.py')
   if dep.exists():pending.append(dep)
control=json.loads((MAIN/'adaptive_sampling_control.json').read_text())
for package in control.get('validated_review_packages',[]):
 pp=ROOT/package
 if not pp.exists():continue
 data=json.loads(pp.read_text());folders={pp.parent/'code_snapshot'}
 for x in data.get('items',[]):
  if x.get('prototype_source_snapshot'):folders.add(Path(x['prototype_source_snapshot']).parent)
  gp=Path(x['graph_path']);folders.add(gp.parent.parent/'code_snapshot')
 for folder in folders:
  manifest=folder/'manifest.json'
  if not manifest.exists() or str(folder) in snapshots:continue
  entries={}
  for p in folder.glob('*.py'):
   raw=p.read_bytes();digest=hashlib.sha256(raw).hexdigest();dest=blobs/(digest+'.py')
   if not dest.exists():dest.write_bytes(raw)
   entries[p.name]=dict(sha256=digest,blob='source_blobs/'+digest+'.py')
  snapshots[str(folder)]=dict(original_manifest=json.loads(manifest.read_text()),files=entries)
result=dict(plan_sha256=json.loads((MAIN/'plan.json').read_text())['plan_sha256'],bounds_changed=False,filters_changed=False,canonical_source_files=files,prototype_snapshots=snapshots,import_precedence=['outputs/full_dataset_Dec12/code_snapshot','repository data directory'],notes=['The original frozen snapshot remains intact.','Content-addressed source blobs preserve different historical versions without overwriting them.','Native geometry and final selection use the adopted bounds, quotas, pair gap and physical uniqueness rules.'])
(OUT/'manifest.json').write_text(json.dumps(result,indent=2));print(json.dumps(dict(canonical_source_files=len(files),prototype_snapshots=len(snapshots),distinct_source_blobs=len(list(blobs.glob('*.py'))))))
