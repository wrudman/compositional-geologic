"""Candidate-pool coverage guidance, separate from final accepted quotas."""
import collections,hashlib,random
from final_batch_selection_Dec04 import plan_requests,request_key,setting,primary,definition

def primary_target_to_generator(cid,category):
 import json
 value=json.loads(category)
 if cid=='C-024':return tuple(value)
 return value

def targets_for_pool(candidates,requests,seed=0,multiplier=4,exploration_seed=None):
 plans=plan_requests(requests,seed);counts=collections.defaultdict(collections.Counter)
 for x in candidates:
  if setting(x) in plans:counts[setting(x)][primary(x)]+=1
 targets={};pending=[]
 for key,plan in plans.items():
  goals={a:n*multiplier for a,n in plan['quota'].items() if n}
  if goals:
   deficient=[a for a,n in goals.items() if counts[key][a]<n]
   if not deficient:continue
   rng=random.Random((seed if exploration_seed is None else exploration_seed)+int(hashlib.sha256(repr(key).encode()).hexdigest()[:10],16))
   best=min(counts[key][a]/goals[a] for a in deficient);choices=[a for a in deficient if counts[key][a]/goals[a]==best];targets[key]=rng.choice(choices)
  elif sum(counts[key].values())>=plan['request']['count']*multiplier:continue
  pending.append(plan['request'])
 return targets,pending

def apply_targets(V,requests,targets):
 """Only requests candidate categories; never records a final acceptance."""
 V.c092_answer_targets={}
 V.review_answer_targets={};V.intersection_answer_category_targets={};V.c099_answer_count_targets={};V.c060_answer_position_targets={};V.c091_answer_target=None
 for request in requests:
  key=request_key(request);cat=targets.get(key)
  if cat is None:continue
  cid,p,f=key[:3];value=primary_target_to_generator(cid,cat)
  if cid in {'C-057','C-120'}:V.intersection_answer_category_targets[cid,p,f]=value
  elif cid=='C-092':V.c092_answer_targets[p]=value
  elif cid=='C-099':V.c099_answer_count_targets[p,f]=value
  elif cid=='C-060':V.c060_answer_position_targets[p,f]=value
  elif cid in {'C-014','C-028','C-091'}:
   if not hasattr(V,'rotation_direction_targets'):V.rotation_direction_targets={}
   V.rotation_direction_targets[cid,p,f]=value
  elif definition(cid,p,f):V.review_answer_targets[cid,p,f]=value

def guide_secondary_axes(V,candidates,requests,seed=0,multiplier=4):
 """Guide existing instruction-direction and extension-bin policies, without counting acceptance."""
 from rotation_direction_sampling import INSTRUCTION_TYPES
 from extension_direction_sampling import EXTENSION_TYPES
 by=collections.defaultdict(list)
 for x in candidates:by[setting(x)].append(x)
 if not hasattr(V,'rotation_direction_targets'):V.rotation_direction_targets={}
 if not hasattr(V,'extension_direction_targets'):V.extension_direction_targets={}
 for r in requests:
  k=request_key(r);cid,p,f=k[:3];xs=by[k];salt=int(hashlib.sha256(repr(k).encode()).hexdigest()[:10],16);rng=random.Random(seed+salt)
  if cid in INSTRUCTION_TYPES:
   counts=collections.Counter(x.get('rotation_quota_category',x.get('question_inputs',{}).get('traversal_direction')) for x in xs);least=min(counts[d] for d in ('Clockwise','Counterclockwise'));V.rotation_direction_targets[cid,p,f]=rng.choice([d for d in ('Clockwise','Counterclockwise') if counts[d]==least])
  if cid in EXTENSION_TYPES:
   counts=collections.Counter(x.get('extension_orientation_bin') for x in xs);least=min(counts[d] for d in range(6));V.extension_direction_targets[cid,p,f]=rng.choice([d for d in range(6) if counts[d]==least])
