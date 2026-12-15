"""Balance instructed traversal direction separately from direction-valued answers."""
import re
INSTRUCTION_TYPES={'C-056','C-063','C-070','C-079','C-098','C-105','C-112','C-119'}
ANSWER_TYPES={'C-014','C-028','C-091'}
DIRECTIONS=('Clockwise','Counterclockwise')
POLICY='Balance clockwise/counterclockwise instructions within each local × global condition where feasible. For direction-answer tasks, balance the correct direction separately. Recompute order/path answers; preserve all workload bounds and geometric filters.'
class RotationQuotaSampler:
 def __init__(self):self.counts={}
 def target(self,key,rng):
  counts=self.counts.setdefault(key,dict.fromkeys(DIRECTIONS,0));least=min(counts.values())
  return rng.choice([d for d,n in counts.items() if n==least])
 def record_selected(self,key,item):
  d=item['answer'] if item['condition_id'] in ANSWER_TYPES else item['question_inputs']['traversal_direction']
  counts=self.counts.setdefault(key,dict.fromkeys(DIRECTIONS,0));counts[d]+=1

def instruction(question):
 return 'Counterclockwise' if re.search(r'\bcounterclockwise\b',question,re.I) else 'Clockwise'
def swap_vertex_definitions(question):
 explicit=re.match(r'Let v1 be (.*?)\. Let v2 be (.*?)\.',question)
 if explicit:a,b=explicit.groups();end=explicit.end()
 else:
  legacy=re.match(r'Let v1 be (.*?) and v2 (?:be )?(.*?)\.',question)
  if not legacy:raise ValueError('Cannot locate two reference definitions')
  a,b=legacy.groups();end=legacy.end()
 return f'Let v1 be {b}. Let v2 be {a}.'+question[end:]

def adapt(item,graph,target):
 """Adapt reversible tasks on fixed geometry; reject nonreversible workload changes."""
 import copy
 from boundary_encounter_sequence import from_graph
 x=copy.deepcopy(item);cid=x['condition_id'];q=x['question'];inp=x['question_inputs'];ev=x['evidence']
 if cid in ANSWER_TYPES:
  if x['answer']!=target:
   if cid=='C-091':
    x['question']=swap_vertex_definitions(q);inp['start_vertex_id'],inp['end_vertex_id']=inp['end_vertex_id'],inp['start_vertex_id'];ev['clockwise_intermediate'],ev['counterclockwise_intermediate']=ev['counterclockwise_intermediate'],ev['clockwise_intermediate']
   elif cid=='C-014':
    values=inp['cycle_regions'];values=values[:1]+values[:0:-1];inp['cycle_regions']=values
    cycle=' → '.join('center of '+r for r in values+[values[0]]);x['question']=re.sub(r'Following the cycle .*?, is the direction',lambda m:'Following the cycle '+cycle+', is the direction',q)
    if 'centers' in ev:ev['centers']=ev['centers'][:1]+ev['centers'][:0:-1]
   elif cid=='C-028':
    old=inp['vertex_ids'];order=[0]+list(range(len(old)-1,0,-1));definitions=dict(re.findall(r'Let (v\d+) be (.*?)\.',q))
    if len(definitions)<len(old):raise ValueError('Incomplete vertex definitions')
    x['question']=re.sub(r'Let (v\d+) be (.*?)\.',lambda m:f"Let {m[1]} be {definitions['v'+str(order[int(m[1][1:])-1]+1)]}.",q)
    inp['vertex_ids']=[old[i] for i in order]
    if 'points' in ev:ev['points']=[ev['points'][i] for i in order]
   x['answer']=target
  ev['balanced_answer_direction']=target
  return x
 if cid not in INSTRUCTION_TYPES:return x
 old=inp.get('traversal_direction',instruction(q))
 if old!=target:
  if cid in {'C-056','C-119','C-098'}:
   ccw=target=='Counterclockwise';sequence=from_graph(graph,inp['target_region'],inp['start_vertex_id'],cid!='C-119',ccw,first_edge_start=cid=='C-056')
   if cid=='C-098':
    names={r['region'] for r in ev['encounters']};sequence=[r for r in sequence if r in names]
    regions={r['label']:r['vertex_ids'] for r in graph['regions']};vs=regions[inp['target_region']];i=vs.index(inp['start_vertex_id']);walk=[vs[(i+(1 if ccw else -1)*j)%len(vs)] for j in range(len(vs))];coords={v['id']:(v['x'],v['y']) for v in graph['vertices']};records={r['region']:r for r in ev['encounters']}
    ev['encounters']=[{'region':r,'point':records[r]['point'],'boundary_index':next(j for j,v in enumerate(walk) if tuple(coords[v])==tuple(records[r]['point']))} for r in sequence]
   else:ev['encounter_sequence']=sequence
   if cid in {'C-056','C-119'} and len(sequence)!=x['property_level']:return None
   x['answer']=', '.join(sequence) or 'None'
  elif cid=='C-079':
   values=x['answer'].split(', ');values=values[:1]+values[:0:-1];x['answer']=', '.join(values);ev['ordered_regions']=values
  elif cid=='C-112':
   x['question']=swap_vertex_definitions(q);inp['start_vertex_id'],inp['end_vertex_id']=inp['end_vertex_id'],inp['start_vertex_id'];path=ev.get('clockwise_vertex_path',ev.get('vertex_path'));ev['vertex_path']=list(reversed(path));ev.pop('clockwise_vertex_path',None);ev['intermediate_turn_degrees']=list(reversed(ev.get('intermediate_turn_degrees',[])))
  else:return None
  x['question']=re.sub(r'\b'+old.lower()+r'\b',target.lower(),x['question'],flags=re.I)
 if cid=='C-056':
  from c056_starting_region_wording import apply as specify_first_region
  x['question']=specify_first_region(x['question'],ev['encounter_sequence']);inp['starting_region']=ev['encounter_sequence'][0]
 inp['traversal_direction']=target;ev['traversal_direction']=target
 x['checks']=list(dict.fromkeys(x.get('checks',[])+[POLICY]))
 return x
