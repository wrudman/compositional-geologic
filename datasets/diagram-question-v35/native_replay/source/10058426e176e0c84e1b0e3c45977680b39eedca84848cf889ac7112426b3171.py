"""Recheck published batch accounting/geometry and its commit hashes; no generation."""
import argparse,contextlib,io,json,hashlib
from pathlib import Path
from unittest.mock import patch
from final_batch_selection_Dec04 import audit

def validate(out,check_commit=True):
 out=Path(out);plan=json.loads((out/'plan.json').read_text());data=json.loads((out/'dataset.json').read_text());issues=[]
 if data['plan_sha256']!=plan['plan_sha256']:issues.append('Dataset and plan provenance differ')
 if check_commit:
  commit=json.loads((out/'batch_commit.json').read_text())
  if commit['plan_sha256']!=plan['plan_sha256']:issues.append('Commit and plan provenance differ')
  for name,expected in commit['sha256'].items():
   if hashlib.sha256((out/name).read_bytes()).hexdigest()!=expected:issues.append('Committed artifact hash differs: '+name)
 accounting=audit(data['items'],plan['requests'],out,plan['config']['seed']);issues.extend(accounting['hard_violations'])
 import validate_five_region_HK_dataset_Nov27 as geometry_validator
 with patch.object(geometry_validator,'OUT',out),contextlib.redirect_stdout(io.StringIO()):geometry=geometry_validator.run()
 issues.extend(geometry['issues'])
 return {'issues':issues,'accepted_items':len(data['items']),'quota_complete':accounting['quota_complete'],'layout_warnings':accounting['layout_warnings'],'geometry_assertions':geometry['assertions'],'scope':geometry['scope']}
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args();r=validate(a.out);print(json.dumps(r,indent=2));raise SystemExit(bool(r['issues']))
if __name__=='__main__':main()
