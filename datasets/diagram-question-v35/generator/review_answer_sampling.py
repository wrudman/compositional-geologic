"""Persistent answer quotas for the remaining question-review batch."""
import random
BOOLEAN_IDS={'C-017','C-024','C-025','C-038','C-102','C-108','C-123'}
POSITION_IDS={'C-042','C-021','C-032','C-046','C-067','C-104','C-106','C-109'}
SET_IDS={'C-031','C-039','C-066','C-101','C-122'}
POLICY='For full generation, balance feasible correct-answer positions or answer categories within each local × global setting. Choose quotas before geometric filtering, record only final accepted items, and report unfilled categories; do not relax bounds or geometric filters.'
def category_weights(cid,p,allowed):
 """Shared existing weights for candidate guidance and final accepted batches."""
 weights={'none':1,'partial':6,'all':3} if cid=='C-039' and 'partial' in allowed else {'none':1,'one':4.5,'multiple':4.5} if cid=='C-101' else {'none':1,'found':9} if cid in {'C-063','C-105'} else dict.fromkeys(allowed,1)
 if cid=='C-066':
  total=int(p);weights={a:(.1 if a in (0,total) else .8/(total-1)) for a in allowed}
 return weights

class AnswerQuotaSampler:
 def __init__(self):self.counts={}
 def target(self,key,rng,allowed):
  allowed=tuple(allowed)
  if not allowed:raise ValueError('No feasible answer categories')
  counts=self.counts.setdefault(key,{a:0 for a in allowed})
  if set(allowed)!=set(counts):raise ValueError('Feasible categories changed within setting')
  weights=category_weights(key[0],key[1],allowed)
  n=min(counts[a]/weights[a] for a in allowed)
  return rng.choice([a for a in allowed if abs(counts[a]/weights[a]-n)<1e-9])
 def record_selected(self,key,category):
  if key not in self.counts or category not in self.counts[key]:raise ValueError('Choose a category before recording an acceptance')
  self.counts[key][category]+=1
 def report(self):return [{'setting':list(k),'accepted':v,'unfilled':[a for a,n in v.items() if n==0]} for k,v in self.counts.items()]

def categories(cid,p):
 if cid=='C-092':return tuple(range(min(int(p),3)+1))
 if cid in {'C-101','C-122'}:return ('one',) if int(p)==1 else ('multiple',)
 if cid=='C-042':return ('start','last') if int(p)==2 else ('start','middle','last')
 if cid=='C-066':return tuple(range(int(p)+1))
 if cid=='C-024':return tuple((a,e) for a in ('Yes','No') for e in ('topmost','bottommost','leftmost','rightmost'))
 if cid=='C-039':return ('Yes','No') if p==2 else ('none','partial','all')
 if cid=='C-035':return ('Left','Right')
 if cid=='C-031':return tuple((a,l) for a in ('Yes','No') for l in ('interior','frame')) if p==1 else tuple(range(int(p)+1))
 if cid in {'C-102','C-123'} and int(p)%2:return ('No',)
 if cid in BOOLEAN_IDS:return ('Yes','No')
 if cid in {'C-063','C-105'}:return ('none','found')
 if cid=='C-045':return ('smallest','middle','largest')
 if cid=='C-021':return ('Up','Down','Left','Right')
 if cid in {'C-032','C-067','C-109','C-046'}:return tuple(range(int(p)))
 if cid=='C-104':return ('edge','vertex_pair')
 if cid=='C-106':return ('original_edge','added_segment')
 if cid in SET_IDS:return ('none','one') if (cid=='C-031' and p==1) or (cid=='C-039' and p==2) else ('none','one','multiple')
 return ()
def classify(cid,item):
 from reference_label_numbering import internal as internal_labels
 item=internal_labels(item)
 a=item['answer'];inp=item['question_inputs']
 if cid=='C-092':return int(a)
 if cid=='C-042':
  from c042_path_sampling import category
  return category(item['evidence']['crossed_regions'],a)
 if cid=='C-066':return 0 if a=='None' else len(a.split(', '))
 if cid=='C-024':return (a,inp['extremum'])
 if cid=='C-039':return a if len(inp['edges'])==2 else 'none' if a=='None' else 'all' if len(a.split(', '))==len(inp['edges'])-1 else 'partial'
 if cid=='C-035':return inp['initial_direction']
 if cid=='C-031':return (a,'interior' if item['evidence']['meeting_point_locations'][0]=='interior' else 'frame') if len(inp['input_vertex_ids'])==1 else (0 if a=='None' else len(a.split(', ')))
 if cid in BOOLEAN_IDS or cid=='C-021':return a
 if cid in {'C-063','C-105'}:return 'none' if a=='None' else 'found'
 if cid=='C-045':
  rank=next(i for i,label in enumerate(a.split(', ')) if label in ('U','U1'));return 'smallest' if rank==0 else 'largest' if rank==len(a.split(', '))-1 else 'middle'
 if cid=='C-104':return 'edge' if a=='e1' else 'vertex_pair'
 if cid=='C-106':return 'original_edge' if a=='e1' else 'added_segment'
 if cid in SET_IDS:return 'none' if a=='None' else 'one' if len(a.split(', '))==1 else 'multiple'
 if cid in {'C-032','C-067','C-109'}:return int(a[1:])-1
 if cid=='C-046':return inp['candidate_regions'].index(a)
 return None

C101_POLICY='C-101 local complexity fixes the number of distinct vertex-only neighbors at 2 / 4 / 6. Positive-count settings have nonempty answers of that size, so None and answer-size quotas do not apply. Preserve whole-union contact checks and other filters.'
