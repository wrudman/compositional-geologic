"""Atomically stage independently validated packages from concurrent producers."""
from pathlib import Path
import json,os,fcntl
ROOT=Path(__file__).resolve().parent;MAIN=ROOT/'outputs/full_dataset_Dec12'
def stage(package):
 path=Path(package).resolve();data=json.loads(path.read_text());plan=json.loads((MAIN/'plan.json').read_text())
 if data.get('plan_sha256')!=plan['plan_sha256'] or data['validation']['issues']:raise ValueError('Unvalidated or mismatched candidate package')
 if not data['items']:return False
 relative=str(path.relative_to(ROOT));lock=(MAIN/'package_staging.lock').open('a')
 with lock:
  fcntl.flock(lock,fcntl.LOCK_EX);p=MAIN/'adaptive_sampling_control.json';control=json.loads(p.read_text());packages=control.setdefault('validated_review_packages',[])
  if relative in packages:return False
  packages.append(relative);temporary=p.with_suffix('.stage_'+str(os.getpid())+'.tmp');temporary.write_text(json.dumps(control,indent=2));temporary.replace(p)
 return True
