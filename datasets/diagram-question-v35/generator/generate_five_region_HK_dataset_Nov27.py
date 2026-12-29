from participant_wording_Dec03 import format_question
from display_variable_labels import format_variables
"""Five-region, full integer local-bound review. Original split algorithms retained.
No model runs, workbook edits, or changes to default generator behavior.
"""
from pathlib import Path
from unittest.mock import patch
import argparse,base64,collections,contextlib,hashlib,html,io,itertools,json,math,os,random,re,tempfile,time
import numpy as np
import BuildRandomMap as B,Split,GraphCheck
from taxonomy_geometry_20261112 import MapView,xy
from generate_all_simple_review_Nov26 import read_specs,stream,key,insideframe,boundary
ROOT=Path(__file__).resolve().parent;OUT=ROOT/'outputs/five_region_HK_dataset_Nov27';HTML=ROOT/'dataset_review_Nov27.html'
SOURCE=ROOT/'geo_bench_question_taxonomy_final (Nov 26th).xlsx'

def levels(text):
 n=[int(t) for t in re.findall(r'\d+',text)]
 return list(range(n[0],n[1]+1)) if len(n)>=2 else [None]
def slots(row):
 from cross_local_levels_Dec04 import pairs as cross_pairs
 if cross_pairs(row) is not None:return cross_pairs(row)
 return list(itertools.product(levels(row['I']),levels(row['K'])))
def infeasible(cid,p,f):
 if cid=='C-002':return 'This level requires '+str(p)+' regions, but this version fixes every diagram at five regions.'
 if cid=='C-049' and p>3:return 'At the starting region’s bottommost height, the ray cannot enter that region’s interior. Four regions before a separate stop region would require six regions in total.'
 if cid=='C-013' and p>4:return 'Five candidates plus a separate reference region require six regions.'
 if cid=='C-055' and p>4:return 'Five neighbors plus the target require at least six regions.'
 if cid=='C-045' and p>4:return 'A two-region union plus four other regions require six original regions.'
 if cid=='C-121' and p>4:return 'Five listed candidates plus a separate target region require six regions.'
 if cid=='C-121' and f is not None and p is not None and f>p:return 'The number of qualifying neighbors cannot exceed the number of candidates.'
 if cid=='C-060' and f==4:return 'With five regions, every target has at most four neighbors. A mean of four forces all target counts to tie, contradicting the required unique maximum.'
 if cid in {'C-097','C-099','C-100'} and f==4:return 'The target needs at least one edge neighbor, leaving at most three vertex-only neighbors among the other four regions.'
 return None

def make_map(seed,mode,region_count=5):
 rng=np.random.default_rng(seed+719);step=0;protected=None;focus=[]
 # Preserve one side of an initial straight cut for C043 candidates. Other modes
 # add native bend splits only in the last steps, preferentially within one lineage.
 budgets={'straight':0,'protected':0,'one_bend':1,'two_bends':2,'three_bends':3,'high_path':1,'global_simple':0,'global_complex':7,'global_complex_early':7}
 budget=min(budgets[mode],region_count-2)
 def add(structure_complexity='current'):
  nonlocal step,protected,focus
  for attempt in range(100):
   available=[f for f in Split.faces if f.bounded and f.area>(.065 if region_count<=8 else .04) and (step==0 or mode!='protected' or f is not protected)]
   if not available:raise ValueError('No adequately sized eligible face')
   active_path=(0<step<=budget) if mode=='global_complex_early' else step>=(region_count-1)-budget and budget>0
   lineage=[f for f in available if f in focus]
   faces=lineage if active_path and lineage and mode!='global_complex_early' else available
   weights=np.array([f.area for f in faces]);face=faces[int(rng.choice(len(faces),p=weights/weights.sum()))]
   before=set(Split.faces)
   if step==0:kind='EE';fn=B.RandomlySplitEE;args=(face,)
   elif active_path:
    kind=str(rng.choice(['VVPath','VEPath','EEPath','SameEdgePath'],p=[.2,.3,.4,.1]));fn={'VVPath':B.RandomlySplitVVPath,'VEPath':B.RandomlySplitVEPath,'EEPath':B.RandomlySplitEEPath,'SameEdgePath':B.RandomlySplitSameEdgePath}[kind];args=(face,'high' if mode in {'high_path','global_complex','global_complex_early'} else 'current')
   else:
    kind=str(rng.choice(['VV','VE','EE'],p=[.20,.55,.25]));fn={'VV':B.RandomlySplitVV,'VE':B.RandomlySplitVE,'EE':B.RandomlySplitEE}[kind];args=(face,)
   if fn(*args):
    children=[f for f in Split.faces if f not in before]
    B.generation_trace.append(dict(B.last_successful_split,sampling_policy=mode,phase='local path' if active_path else 'straight background'))
    if step==0:protected=max(children,key=lambda f:f.area)
    if active_path:focus=children
    step+=1;return
  raise ValueError('Native split-attempt limit reached')
 with patch.object(B,'AddRandomFace',add):m=B.BuildRandomMap(region_count,1,1,seed,structure_complexity='current')
 return m

def dump(path,value):
 tmp=path.with_suffix(path.suffix+'.tmp');tmp.write_text(json.dumps(value,indent=2,ensure_ascii=False,default=lambda x:float(x) if hasattr(x,'item') else str(x)));tmp.replace(path)

def warnings(cid):
 w=[]
 if cid=='C-049':w.append('Review decision: prefer no repeated entry; repeated visits are allowed and each distinct region is counted once.')
 if cid=='C-112':w.append('Source conflict: column M still describes a ray. Examples follow the new clockwise boundary-walk question.')

 if cid in {'C-093','C-094'}:w.append('These two questions include triple junctions as vertices. Their stated definition is used here; shared tool semantics still need review.')
 if cid=='C-106':w.append('The generated question explicitly treats each extension length as the newly added segment. Confirm this interpretation against the workbook wording.')
 if cid in {'C-024','C-094'}:w.append('Union-related wording still needs review in light of William’s request to locate elements on the merged shape. These examples retain the current G template; no alternate task was invented.')
 if cid=='C-043':w.append('Xiaohui’s note: Think about how to describe the answer format more clearly. This adapter currently searches convex target regions only. It follows the current simultaneous-cut template; William’s separate-cut interpretation remains to be clarified.')
 if cid=='C-039':w.append('The adapter uses non-overlapping vertical ranges so “entirely above” is unambiguous; it does not search every possible slanted-edge configuration.')
 if cid=='C-032':w.append('The adapter uses interior points only to avoid answers being given away by frame descriptions; this is stricter than the source requirement.')
 if cid in {'C-063','C-105'}:w.append('Local workload counts comparisons up to the first match; None trials check all remaining objects. Formal generation targets a minority of None answers.')
 return w

def answer_format(cid,item=None):
 from reference_label_numbering import internal,replace
 text=_answer_format_internal(cid,internal(item) if item is not None else None)
 return replace(text,item.get('reference_label_map',{})) if item is not None else text
def _answer_format_internal(cid,item=None):
 if cid=='C-043' and item is not None:
  from c043_partition_identifiers import answer_format as partition_answer_format
  return partition_answer_format(item)
 if cid=='C-058':return 'List region labels from top to bottom.'
 if cid=='C-039' and item is not None and item['property_level']==2:return 'Enter Yes or No.'
 if cid=='C-031' and item is not None and item['property_level']==1:return 'Enter Yes or No.'
 if cid=='C-106' and item is not None:
  names=['e1']+[f's{i+2}' for i in range(len(item['question_inputs']['extension_edges']))]
  return 'Enter '+(' or '.join(names) if len(names)==2 else ', '.join(names[:-1])+', or '+names[-1])+'.'
 groups={
  'Enter one whole number.':'C-002 C-005 C-008 C-011 C-048 C-049 C-050 C-070 C-073 C-090 C-092 C-094 C-111 C-112 C-115',
  'Enter Yes or No.':'C-074 C-095 C-116 C-102 C-123 C-017 C-024 C-025 C-038 C-108',
  'Enter Clockwise or Counterclockwise.':'C-091 C-014 C-028',
  'Enter Up, Down, Left, or Right.':'C-021',
  'List region labels in the requested order.':'C-072 C-093 C-114 C-055 C-079 C-100 C-044 C-013 C-016',
  'List region labels in encounter order, including Outside and repeated encounters.':'C-056 C-119',
  'List region labels in encounter order. Exclude Outside.':'C-098',
  'List the qualifying region labels in the requested order, or None.':'C-121',
  'List U₁ and the region labels in the requested order.':'C-045',
  'List the region labels. Enter “None” if there are none.':'C-003 C-006 C-009 C-012 C-057 C-058 C-059 C-099 C-101 C-120 C-122',
  'List the qualifying region labels, including U₁ if applicable, or None.':'C-080',
  'Enter one region label.':'C-113 C-060 C-097 C-118 C-042 C-046',
  'Enter one region label, Outside, or None.':'C-105',
  'Enter v1 or v2.':'C-081',
  'Enter one vertex label.':'C-032',
  'List vertex labels in the requested order.':'C-027 C-030',
  'List the qualifying vertex labels, or None.':'C-031 C-066',
  'Enter one angle label, or None.':'C-063',
  'Enter one angle label.':'C-067',
  'List angle labels in the requested order.':'C-065',
  'Enter e1 or a distance label (d1, d2, …).':'C-104',
  'Enter e1 or one extension-segment label (s2, s3, ...).':'C-106',
  'List edge labels from shortest to longest.':'C-107 C-037',
  'Enter one edge label.':'C-109',
  'List the qualifying edge labels, or None.':'C-039',
  'For each reference edge, list the vertex labels from closest to farthest.':'C-034',
  'List Left or Right for each traversed edge, in traversal order.':'C-035',
  'List each qualifying region label once.':'C-036',
  'Describe which side of each specified line contains the piece.':'C-043',
 }
 mapping={c:text for text,ids in groups.items() for c in ids.split()}
 return mapping[cid]

def bound_meanings(cid,row,p,f):
 # Labels describe the same H/J quantities; only presentation changes.
 labels={
  'C-031':'Number of specified meeting points checked after the union (using one more constituent region than points)',
  'C-072':'Total number of interior angles across the 3 ranked regions',
  'C-074':'Total number of interior angles across the 2 compared regions',
  'C-093':'Total number of frame vertices across the 3 ranked regions',
  'C-095':'Total number of frame vertices across the 2 compared regions',
  'C-094':'Number of distinct original vertices checked for survival in U',
  'C-091':'Total number of intermediate vertices across both paths (excluding endpoints)',
  'C-070':'Number of intermediate non-straight angles on the walk (excluding endpoints)',
  'C-113':'Total number of edges across the regions crossed by the line',
  'C-114':'Total number of edges across the 3 ranked regions',
  'C-116':'Total number of edges across the 2 compared regions',
  'C-034':'Number of reference edges (3 candidate vertices fixed)',
  'C-039':'Total number of edges (including 1 fixed reference edge)',
  'C-104':'Number of vertex-pair distances (1 reference edge fixed)',
  'C-106':'Total number of compared lengths (including 1 fixed reference edge)',
  'C-043':'Number of resulting pieces compared by area',
  'C-066':'Number of angles (1 angle per two-region union)',
  'C-038':'Number of specified edges (1 per region in the union)',
  'C-063':'Number of angle comparisons up to the first larger angle (excluding the reference angle)',
  'C-105':'Number of edge comparisons up to the first longer edge (excluding the reference edge)',
  'C-036':'Number of extended edges (1 line per edge)',
  'C-045':'Total number of ranked objects (including 1 union)',
  'C-092':'Number of candidate vertices for the L1 test',
  'C-055':'Number of touching regions ranked by distance',
  'C-056':'Number of neighbor encounters along the boundary',
  'C-060':'Number of target regions compared',
  'C-079':'Number of incident angles',
  'C-080':'Number of incident angles before the union',
  'C-081':'Total number of non-straight incident angles across the 2 reference vertices',
  'C-121':'Number of edge-neighbors ranked by shared-edge length',
 }
 feature_labels={
  'C-008':'Number of incident edges (including frame edges)',
  'C-003':'Number of touching regions',
  'C-006':'Number of other incident angles',
  'C-057':'Number of touching neighbors tested for crossing',
  'C-058':'Number of touching neighbors ordered by centroid height',
  'C-059':'Number of touching neighbors of U to identify',
  'C-060':'Average number of neighbors per target region',
  'C-097':'Number of vertex-only neighbor candidates',
  'C-099':'Number of vertex-only neighbor candidates for the L1 test',
  'C-100':'Number of vertex-only neighbors ranked',
  'C-121':'Number of qualifying neighbors ranked by shared-edge length',
 }
 def named_quantity(text):
  text=text.replace('across D and C','across the two compared regions').replace('of A and B','of the two compared regions')
  text=re.sub(r'\bof [A-H]\b','of the target region',text)
  text=re.sub(r'\bwith [A-H]\b','with the target region',text)
  text=re.sub(r'\b(to count|to enumerate|examined|enumerated|evaluated)\b','',text)
  text=re.sub(r'\s+',' ',text).strip()
  if text.startswith('Total '):return 'Total number of '+text[6:7].lower()+text[7:]
  if text.startswith('Mean number of '):return 'Average number of '+text[15:]
  return 'Number of '+text[:1].lower()+text[1:]
 meanings=[]
 if p is not None:meanings.append(f'{labels.get(cid,named_quantity(row["H"]))}: {p:g}')
 if f is not None:meanings.append(f'{feature_labels.get(cid,named_quantity(row["J"]))}: {f:g}')
 return meanings

def render(table,items,status,stats):
 esc=lambda v:html.escape(format_variables(v));selected={key(x['condition_id'],x['property_level'],x['feature_level']):x for x in items};sections=[]
 global_data=json.loads((OUT/'global_candidates.json').read_text()) if (OUT/'global_candidates.json').exists() else None
 from unique_diagram_policy_Dec03 import check as check_unique_diagrams
 check_unique_diagrams(items+(global_data['items'] if global_data else []),OUT)
 global_selected={key(x['condition_id'],x['property_level'],x['feature_level']):x for x in global_data['items']} if global_data else {}
 def complexity_lines(example,global_level,local_level,meanings):
  counts=f'{example["region_count"]} regions, {example["interior_vertex_count"]} internal vertices' if example else 'No example generated'
  quantities=[]
  for text in meanings:
   name,value=text.rsplit(': ',1)
   average=name.startswith('Average number of ')
   name=re.sub(r'^(?:Total number of|Average number of|Number of) ','',name)
   name=name.replace(' (global count)','')
   if value=='1':
    singular={'regions':'region','vertices':'vertex','edges':'edge','angles':'angle','points':'point','distances':'distance','lengths':'length','objects':'object','pieces':'piece','comparisons':'comparison','encounters':'encounter','neighbors':'neighbor'}
    name=re.sub(r'\b('+ '|'.join(singular)+r')\b',lambda m:singular[m[0]],name,count=1)
   quantities.append(f'{value} {name}'+(' on average' if average else ''))
  return f'<p class="bound-meaning"><b>Global complexity ({global_level}):</b> {esc(counts)}<br><b>Local complexity ({local_level}):</b> {esc("; ".join(quantities))}</p>'
 for cid,row in table.items():
  from question_combination_labels import combination_html
  combination_label=combination_html(row)
  property_values=levels(row['I']);feature_values=levels(row['K']);cards=[]
  mid=lambda values: None if values[0] is None else (values[0]+values[-1]+1)//2
  endpoints=[('Lower bound',property_values[0],feature_values[0]),('Midpoint',row.get('_review_middle_property',mid(property_values)),row.get('_review_middle_feature',mid(feature_values))),('Upper bound',property_values[-1],feature_values[-1])]
  from cross_local_levels_Dec04 import pairs as cross_pairs
  if cross_pairs(row) is not None:
   endpoints=[(f'Crossed condition: {p} / {f}',p,f) for p,f in cross_pairs(row)]
  for label,p,f in endpoints:
   kk=key(cid,p,f);x=selected.get(kk);heading=label;meaning=''.join(f'<p class="bound-meaning">{esc(text)}</p>' for text in bound_meanings(cid,row,p,f))
   if x:
    image='data:image/png;base64,'+base64.b64encode((OUT/x['diagram_path']).read_bytes()).decode();body=f'<p>{esc(format_question(x["question"]))}</p><img loading="lazy" src="{image}" alt="{esc(cid)} {esc(label)}"><p class="map-size">Regions: {x["region_count"]} · Interior vertices: {x["interior_vertex_count"]}</p><p class="answer-format"><b>Answer format:</b> {esc(answer_format(cid,x))}</p><details><summary>Correct answer</summary><p>{esc(x["answer"])}</p></details>'
   else:
    entry=status[kk];body=f'<p><b>Question template:</b> {esc(format_question(row["G"]))}</p><p><b>No example generated.</b> {esc(entry["reason"])}</p><p class="answer-format"><b>Answer format:</b> {esc(answer_format(cid))}</p>'
   note_id='notes-'+kk
   notes=f'<label class="notes-label" for="{esc(note_id)}">Notes</label><textarea id="{esc(note_id)}" data-note="{esc(kk)}" data-condition="{esc(cid)}" data-bound="{esc(label)}" placeholder="Changes or comments…"></textarea>'
   if global_data:
    meanings=bound_meanings(cid,row,p,f);local_level=('crossed condition' if cross_pairs(row) is not None else 'low' if label=='Lower bound' else 'middle' if label=='Midpoint' else 'high')
    body=re.sub(r'<p class="map-size">.*?</p>','',body)
    body=complexity_lines(x,'low',local_level,meanings)+body
    gx=global_selected.get(kk)
    if gx:
     image='data:image/png;base64,'+base64.b64encode((OUT/gx['diagram_path']).read_bytes()).decode()
     more=f'<p>{esc(format_question(gx["question"]))}</p><img loading="lazy" src="{image}" alt="{esc(cid)} more complex global candidate"><p class="answer-format"><b>Answer format:</b> {esc(answer_format(cid,gx))}</p><details><summary>Correct answer</summary><p>{esc(gx["answer"])}</p></details>'
    else:more=f'<p><b>No example generated.</b> {esc(global_data["status"].get(kk,{}).get("reason","Not searched."))}</p><p><b>Question template:</b> {esc(format_question(row["G"]))}</p>'
    gk=kk+':global-more'
    notes+=f'<hr>{complexity_lines(gx,"high",local_level,meanings)}{more}<label class="notes-label" for="notes-{esc(gk)}">Notes</label><textarea id="notes-{esc(gk)}" data-note="{esc(gk)}" data-condition="{esc(cid)}" data-bound="{esc(label)} · more complex global" placeholder="Changes or comments…"></textarea>'
    meaning=''
   title='' if global_data else f'<h3>{esc(heading)}</h3>'
   cards.append(f'<article>{title}{meaning}{body}{notes}</article>')
  applied=list(dict.fromkeys(t for x in items+(global_data['items'] if global_data else []) if x['condition_id']==cid for t in x['checks']))
  if cid=='C-102':applied.append('Both vertex-only neighbor sets are nonempty.')
  applied=list(dict.fromkeys(applied))
  applied_html=''.join('<li>'+esc(t)+'</li>' for t in applied)
  requirement='Region count fixes the local counting workload. For C-002, compare simple and jagged structures at the same count; the usual global region-count ranges do not apply.' if cid=='C-002' else row['L']
  trial_note=('<p><a href="'+esc(row['_review_trial_preview'])+'">Validated feasibility examples — separate preview</a></p>') if row.get('_review_trial_preview') else ''
  bounds_note=('<p class="bounds-rationale"><b>Bounds rationale:</b> '+esc(row['_review_bounds_rationale'])+'</p>') if row.get('_review_bounds_rationale') else ''
  bounds_note+=trial_note
  constraint_html=f'<details class="constraints"><summary>Constraints used</summary><ul>{applied_html}</ul><p><b>Excel requirements:</b> {esc(requirement)}</p>'+('<p><b>'+('Legacy condition not applied (conflicts with the current task): ' if cid in {'C-049','C-112'} else 'Applied condition (distance ratio updated to 1.2): ' if cid in {'C-097','C-027'} else 'Additional Excel condition: ')+esc(row['M'].replace('1.3','1.2') if cid in {'C-097','C-027'} else row['M'])+'</b></p>' if row.get('M') else '')+''+''.join('<p>'+esc(t)+'</p>' for t in warnings(cid))+'</details>'
  extra='<p><b>C-002 exception:</b> Total region count is the local variable, so the simple/complex region ranges cannot be crossed independently. Adopted levels are 5 / 12 / 20 regions. At each count, compare simpler straight boundaries with more internal structure and zigzags.</p>' if cid=='C-002' else ''
  if cid=='C-057':extra='<p><b>Crossed local design:</b> 2 / 4 / 7 interior-crossed regions × 2 / 4 / 7 touching-neighbor candidates. All nine pairs are shown. Validated answer-category trials are linked above; actual map counts are shown for each example. Full matched-N structural sampling remains a separate generation step. Missing cells are finite-search gaps, not proofs of impossibility. Other question types still show the previous global preview pending matched-N regeneration.</p>'
  if cid=='C-056' and (OUT/'C056_return_point_contact_example_Dec03.json').exists():
   example=json.loads((OUT/'C056_return_point_contact_example_Dec03.json').read_text());picture='data:image/png;base64,'+base64.b64encode((OUT/example['diagram_path']).read_bytes()).decode()
   extra='<details><summary>Additional example: include D when returning to the start (8 encounters)</summary><p>'+esc(example['question'])+'</p><img src="'+picture+'" alt="Return-point contact example"><p><b>Correct answer:</b> '+esc(example['answer'])+'</p><p>D is encountered at the starting vertex on return. This additional illustration has eight encounters and is outside the formal 3 / 5 / 7 levels.</p></details>'
  if cid=='C-094':
   example=next((x for x in items if x['condition_id']==cid and str(x['answer'])=='4'),None)
   if example:
    image='data:image/png;base64,'+base64.b64encode((OUT/example['diagram_path']).read_bytes()).decode()
    extra=f'<h3>Additional example: 4 disappearing vertices</h3><article><p class="bound-meaning">{example["region_count"]} regions, {example["interior_vertex_count"]} internal vertices; {example["property_level"]} constituent vertices examined.</p><p>{esc(format_question(example["question"]))}</p><img loading="lazy" src="{image}" alt="C-094 answer 4"><p><b>Answer format:</b> Enter one whole number.</p><details><summary>Correct answer</summary><p>4</p></details><label class="notes-label" for="notes-C094-answer4">Notes</label><textarea id="notes-C094-answer4" data-note="C-094:answer4" data-condition="C-094" data-bound="Additional answer 4" placeholder="Changes or comments…"></textarea></article>'
  if False and cid=='C-043' and (OUT/'C043_extension_levels_Nov30/examples.json').exists():
   comparisons=json.loads((OUT/'C043_extension_levels_Nov30/examples.json').read_text());new_cards=[]
   for example in comparisons:
    count=example['number_of_extensions'];level={1:'Lower',2:'Intermediate',3:'Upper'}[count];picture=OUT/f'C043_extension_levels_Nov30/map_{count}.png';image='data:image/png;base64,'+base64.b64encode(picture.read_bytes()).decode();note_key=f'C-043:extension-count:{count}'
    new_cards.append(f'<article><h3>{level}: {count} extended edge'+('s' if count>1 else '')+f'</h3><p class="bound-meaning"><b>Extended lines:</b> {count} extended edge'+('s' if count>1 else '')+f' · {count+1} resulting pieces</p><p class="map-size">{example["region_count"]} regions · {example["interior_vertex_count"]} internal vertices</p><p>{esc(format_question(example["question"]))}</p><img loading="lazy" src="{image}" alt="C-043: {count} extensions"><p class="answer-format"><b>Answer format:</b> {esc(answer_format(cid,example))}</p><details><summary>Correct answer</summary><p>{esc(example["answer"])}</p></details><label class="notes-label" for="notes-{note_key}">Notes</label><textarea id="notes-{note_key}" data-note="{note_key}" data-condition="C-043" data-bound="{count} extended edges" placeholder="Changes or comments…"></textarea></article>')
   intro='<p>Local complexity counts the resulting pieces: 2/3/4, produced by 1/2/3 extended lines respectively. Their lines do not cross inside the target region, and every piece is at least 5% of its area. The largest piece must have at least 1.2 times the area of the second largest. Single-line answers use Left/Right or Above/Below according to line slope. Multi-line answers use a unique set of boundary lines.</p>'
   legacy='<details><summary>Earlier examples — legacy piece-count labels</summary><div class="grid">'+''.join(cards)+'</div>'+extra+'</details>'
   sections.append(f'<section id="{cid}"><h2>{cid}</h2>{combination_label}{intro}{constraint_html}<div class="grid">'+''.join(new_cards)+'</div>'+legacy+'</section>')
  else:
   sections.append(f'<section id="{cid}"><h2>{cid}</h2>{combination_label}{constraint_html}<div class="grid">'+''.join(cards)+'</div>'+extra+'</section>')
 css='body{font:18px/1.6 system-ui;color:#182d3e;background:#f2f5f8;max-width:1400px;margin:28px auto;padding:0 24px}h1{font-size:28px}h2{font-size:24px}h3{font-size:20px;margin-top:0}section{background:white;padding:25px;margin:24px 0;border-radius:12px}.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:25px}article{border:1px solid #d7e1e9;border-radius:10px;padding:20px}img{display:block;width:100%;max-width:420px;height:auto;margin:12px auto 20px}.bound-meaning{font-size:16px;line-height:1.5;color:#285c7a;margin:4px 0 10px}.map-size{font-size:14px;color:#526a7c}.constraints{font-size:16px;margin-bottom:16px}.answer-format{font-size:16px}summary{cursor:pointer;color:#175c8e;font-weight:600}details p{margin-top:8px}.notes-label{display:block;font-size:16px;font-weight:600;margin-top:20px}textarea{display:block;box-sizing:border-box;width:100%;min-height:105px;margin-top:6px;padding:10px;border:1px solid #b9cbd8;border-radius:6px;font:16px/1.5 system-ui;resize:vertical}.toolbar{position:sticky;top:12px;text-align:right;z-index:5}.toolbar button{padding:10px 16px;background:#175c8e;color:white;border:0;border-radius:6px;font:16px system-ui;cursor:pointer}.notes-help{font-size:14px;color:#526a7c}@media(max-width:800px){.grid{grid-template-columns:1fr}}'
 js=" const prefix='five-HK-Nov27:';\n document.querySelectorAll('textarea[data-note]').forEach(t=>{\n  try{t.value=localStorage.getItem(prefix+t.dataset.note)||'';}catch(e){}\n  t.addEventListener('input',()=>{try{localStorage.setItem(prefix+t.dataset.note,t.value);}catch(e){}});\n });\n document.getElementById('export-notes').addEventListener('click',()=>{\n  const notes={},examples={};\n  document.querySelectorAll('textarea[data-note]').forEach(t=>{\n   if(t.value.trim()){\n    notes[t.dataset.note]=t.value;\n    examples[t.dataset.note]={condition_id:t.dataset.condition,bound:t.dataset.bound};\n   }\n  });\n  const payload={report:'five_region_HK_dataset_Nov27',exported_at:new Date().toISOString(),notes,examples};\n  const url=URL.createObjectURL(new Blob([JSON.stringify(payload,null,2)],{type:'application/json'}));\n  const a=document.createElement('a');a.href=url;a.download='five_region_HK_review_notes_Nov27.json';document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);\n });\n"
 page=f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>H–K lower and upper examples</title><style>{css}</style><div class="toolbar"><button type="button" id="export-notes">Export notes</button></div><h1>H–K lower and upper examples</h1><p class="notes-help">Region counts and interior vertices are shown for each map. Missing endpoints may use a different number of regions. Notes save in this browser; export them to share.</p>'+''.join(sections)+f'<script>{js}</script></html>'
 if global_data:
  page=page.replace('<h1>H–K lower and upper examples</h1>',f'<h1>Local and global complexity examples</h1><p>{len(table)} question types, each shown at three local levels (lower, midpoint, upper), each with simple and complex global examples where available. C-057, C-059, C-060, C-099 and C-120 show all nine crossed local combinations.</p><p>For full generation, cover region counts across the lower-to-upper range; at each fixed count compare a simpler and a more jagged structural variant, with no middle structural level. Existing examples show their actual region counts and are not yet a fully matched set. C-002 fixes region count through its local variable. Missing combinations are explicitly marked.</p>')
  page=page.replace('Region counts and interior vertices are shown for each map. Missing endpoints may use a different number of regions. Notes save in this browser; export them to share.','Notes save in this browser. Export them to share.')
  page=page.replace('</style>','h4{font-size:17px;color:#285c7a;margin:20px 0 8px}hr{border:0;border-top:1px solid #d7e1e9;margin:26px 0}</style>')
 page=page.replace(' Count each outgoing edge once, including frame edges.','')
 from review_definitions_Dec03 import definitions_html
 page=page.replace('</h1>','</h1>'+definitions_html(),1)
 HTML.write_text(page);(OUT/'review.html').write_text(page)
 from refresh_participant_wording_Dec03 import main as refresh_participant_export
 refresh_participant_export()

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--maps',type=int,default=2600);parser.add_argument('--resume',action='store_true');parser.add_argument('--render-only',action='store_true');parser.add_argument('--legacy-five-region',action='store_true',help='Explicitly run the historical five-region preview, not full dataset generation');args=parser.parse_args()
 OUT.mkdir(parents=True,exist_ok=True);(OUT/'images').mkdir(exist_ok=True);(OUT/'graphs').mkdir(exist_ok=True);table=read_specs();requested={c:[(p,f) for p,f in slots(r) if not infeasible(c,p,f)] for c,r in table.items()};pools={};attempts=[];used_shapes={}
 if args.render_only:
  d=json.loads((OUT/'dataset.json').read_text());render(table,d['items'],d['status'],d['stats']);return
 if not args.legacy_five_region:parser.error('Generation through this historical entrypoint requires --legacy-five-region. It uses fixed-five feasibility checks and is not a full-dataset generator. Rendering remains available with --render-only. Use the adopted region-count/structure generation plan for full generation.')
 if args.resume and (OUT/'candidate_pools.json').exists():pools=json.loads((OUT/'candidate_pools.json').read_text());attempts=json.loads((OUT/'attempts.json').read_text())
 start=time.monotonic();done={x['index'] for x in attempts}
 with tempfile.TemporaryDirectory(prefix='five_region_full_Nov27_') as tmp:
  old=os.getcwd();os.chdir(tmp)
  try:
   for i in range(args.maps):
    if i in done:continue
    # Repeated sequence continues to sample simple maps while adding only as many
    # native local bend splits as may be required by harder targets.
    mode=['straight']*8+['protected']*3+['one_bend']*3+['two_bends']*2+['three_bends','high_path']
    mode=mode[i%len(mode)];seed=271140000+i;record={'index':i,'seed':seed,'mode':mode}
    try:
     with contextlib.redirect_stdout(io.StringIO()):m=make_map(seed,mode)
     if sum(f.bounded for f in m.faces)!=5 or not GraphCheck.GraphCheck(m.vertices,m.edges,m.faces):raise ValueError('Map failed five-region/topology checks')
     V=MapView(m);V.seed=seed;V.global_condition='low'
     if min(V.areas.values())<.025:raise ValueError('Region area below 2.5% of map')
     iv=[v.num for v in m.vertices if insideframe(v)];widths=[]
     for f in V.fs:
      pts=V.points[f];xs=[p[0] for p in pts];ys=[p[1] for p in pts];widths.append(max(max(xs)-min(xs),max(ys)-min(ys))/min(max(xs)-min(xs),max(ys)-min(ys)))
     record.update(valid=True,interior_vertices=len(iv));saved=False
     graph={'bounds':[1,1],'coordinate_system':'origin_bottom_left','vertices':[{'id':v.num,'x':v.p.x,'y':v.p.y} for v in m.vertices],'regions':[{'label':f.letter,'vertex_ids':[v.num for v in boundary(f)],'corner_vertex_ids':[v.num for v in V.cv[f]]} for f in V.fs],'generation_trace':m.generation_trace}
     # Each seed contributes at most one item per exact setting, never an
     # approximate level. Errors in adapters are logged separately from maps.
     try:
      for x in stream(V,table,requested):
       cid=x['condition_id'];inputs=x['question_inputs']
       if cid in {'C-036','C-043'}:
        edge_count=len(inputs['edges'] if cid=='C-036' else inputs['cut_edges'])
        human=lambda names: names[0] if len(names)==1 else ', '.join(names[:-1])+' and '+names[-1]
        en=human([f'e{j+1}' for j in range(edge_count)]);ln=human([f'L{j+1}' for j in range(edge_count)])
        precise=f'Extend {en} in both directions to form '+('line ' if edge_count==1 else 'lines ')+ln+(', respectively.' if edge_count>1 else '.')
        x['question']=x['question'].replace('Extend each edge in both directions to form lines L1, L2, … .',precise)
        if cid=='C-036':x['checks'].append('Each line crosses two region interiors in this preview; only the number of extended edges varies.')
       if cid=='C-036' and any(len(set(regions))!=2 for regions in x['evidence']['crossed_regions']):continue
       if cid=='C-102' and any(not group for group in x['evidence']['neighbor_sets'].values()):continue
       if cid=='C-049' and inputs['stop_region'] in x['evidence']['traversed_regions']:continue
       if cid in {'C-097','C-118'} and inputs['reference_region']==inputs['target_region']:continue
       native_vertices={v.num:v for v in m.vertices}
       def frame_edge(pair):
        a,b=[xy(native_vertices[v]) for v in pair]
        return any(abs(a[k]-side)<1e-8 and abs(b[k]-side)<1e-8 for k in [0,1] for side in [0,1])
       if cid in {'C-092','C-104','C-105','C-120'} and frame_edge(inputs['source_edge']):continue
       if cid=='C-106' and any(frame_edge(edge) for edge in inputs['extension_edges']):continue
       if x['condition_id']=='C-042':
        from taxonomy_geometry_20261112 import inside
        start_face=V.by[x['question_inputs']['start_region']]
        if not inside(V.centers[start_face],V.points[start_face]) or not x['evidence']['crossed_regions'] or x['evidence']['crossed_regions'][0]!=start_face.letter:continue
       kk=key(x['condition_id'],x['property_level'],x['feature_level']);bg=[len(V.cv[f]) for f in V.fs if f.letter not in x['target_regions']];score=(len(iv),sum(max(0,v-3) for v in bg)/max(1,len(bg)),max(widths),sum(len(V.cv[f]) for f in V.fs))
       if cid=='C-008':
        penalty={'interior':0,'frame_boundary':5,'frame_corner':10,'bare_frame_corner':100}[inputs['target_kind']]
        score=(score[0]+penalty,)+score[1:]
       pool=pools.setdefault(kk,[]);prior=next((a for a in pool if a['diagram_seed']==seed),None)
       if prior and tuple(prior['selection_score'])<=score:continue
       x.update(diagram_seed=seed,region_count=5,interior_vertex_count=len(iv),interior_vertex_ids=iv,selection_score=list(score),sampling_policy=mode,spec_source_cells={c:c+str(table[cid]['row']) for c in ('H','I','J','K')},region_corner_counts={f.letter:len(V.cv[f]) for f in V.fs},diagram_path=f'images/map_{seed}.png',graph_path=f'graphs/map_{seed}.json')
       if prior:pool.remove(prior)
       pool.append(x);pool.sort(key=lambda a:tuple(a['selection_score']))
       if len(pool)>56:
        # Retain both simple maps and diverse alternatives for a distinct map
        # per version. Alternatives are scored again before final selection.
        top=pool[:20];rest=sorted(pool[20:],key=lambda a:hashlib.sha256((kk+':'+str(a['diagram_seed'])).encode()).hexdigest())[:36];pool[:]=sorted(top+rest,key=lambda a:tuple(a['selection_score']))
       if not saved:
        (OUT/x['diagram_path']).write_bytes(Path('Attempt1_color.png').read_bytes());dump(OUT/x['graph_path'],graph);saved=True
     except Exception as e:
      import traceback
      record.update(adapter_error=repr(e),traceback=traceback.format_exc())
    except Exception as e:record.update(valid=False,map_error=repr(e))
    attempts.append(record)
    if (i+1)%100==0:
     dump(OUT/'candidate_pools.json',pools);dump(OUT/'attempts.json',attempts)
     print(json.dumps({'maps':i+1,'valid':sum(x.get('valid',False) for x in attempts),'covered_settings':len(pools),'types':len({k.split(':')[0] for k in pools}),'seconds':round(time.monotonic()-start)},ensure_ascii=False),flush=True)
  finally:os.chdir(old)
 dump(OUT/'candidate_pools.json',pools);dump(OUT/'attempts.json',attempts)
 # Minimize total interior-vertex count while assigning a distinct map to
 # every feasible setting. Secondary terms prefer simple background shapes.
 from scipy.optimize import linear_sum_assignment
 poolkeys=sorted(pools);seeds=sorted({x['diagram_seed'] for pool in pools.values() for x in pool});seedcol={seed:i for i,seed in enumerate(seeds)}
 costs=np.full((len(poolkeys),len(seeds)),1e18);lookup={}
 for i,k in enumerate(poolkeys):
  for x in pools[k]:
   j=seedcol[x['diagram_seed']];sc=x['selection_score'];cost=sc[0]*1e12+sc[1]*10000+sc[2]*10+sc[3]
   if cost<costs[i,j]:costs[i,j]=cost;lookup[(i,j)]=x
 assignments={}
 if poolkeys:
  rows,cols=linear_sum_assignment(costs)
  for i,j in zip(rows,cols):
   if (i,j) in lookup:assignments[poolkeys[i]]=lookup[(i,j)]
 items=[];status={}
 for cid,r in table.items():
  for p,f in slots(r):
   kk=key(cid,p,f);reason=infeasible(cid,p,f)
   if reason:status[kk]={'status':'incompatible_with_five_regions','label':'Incompatible with five regions','reason':reason}
   elif kk in assignments:
    x=assignments[kk];x['item_id']=cid+'_p'+str(p)+'_f'+str(f);items.append(x);status[kk]={'status':'generated','label':'Generated','minimum_interior_vertices_found':min(a['interior_vertex_count'] for a in pools[kk])}
   elif kk in pools:status[kk]={'status':'distinct_map_unavailable','label':'Matching candidate found; no distinct map available','reason':'This setting has a candidate, but its map is used by another example. No diagram was reused.'}
   else:
    reason='Not found in this finite native-map search at the exact requested local setting. This is not proof that the geometry is impossible.'
    if cid in {'C-097','C-099','C-100'}:reason+=' This requires multiple vertex-only contacts, along with the task-specific uniqueness/distance/height checks.'
    if cid=='C-118':reason+=' The adapter requires a unique shared edge for each neighboring region.'
    status[kk]={'status':'not_found_in_search','label':'Not found in this search','reason':reason}
 from c008_sampling import validate_batch
 validate_batch(items)
 stats={'maps_attempted':len(attempts),'valid_maps':sum(x.get('valid',False) for x in attempts),'adapter_errors':sum('adapter_error' in x for x in attempts),'generated_examples':len(items),'represented_types':len({x['condition_id'] for x in items}),'settings':len(status),'status_counts':dict(collections.Counter(x['status'] for x in status.values()))}
 payload={'source':str(SOURCE),'source_sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(),'created':'2026-11-27','stats':stats,'items':items,'status':status,'specifications':table,'deferred_types':{},'specification_precedence':'User confirmed William-edited H-K on 2026-11-27. Old R/S and comments do not override H-K. G/L/M/N/U remain wording and constraint context; unresolved conflicts are flagged.','notes':['Exactly five regions; original native split methods and renderer. Scheduling policy is local to this script.','Every integer value in new I/K bounds; feasible two-variable combinations are tried without changing bounds.','Finite search and adapter restrictions apply. Not a finalized balanced experimental dataset.','One distinct seed/map per selected example. Interior vertices are distinct points strictly inside the frame.','C036 holds two interior-crossed regions per line as a generation control under column L; local complexity remains the number of extended edges.','Mean-neighbor feature levels use integers from the stated bounds; no extra fractional levels invented.']}
 dump(OUT/'dataset.json',payload);dump(OUT/'generation_status.json',status);dump(OUT/'specifications.json',table);render(table,items,status,stats)
 print(json.dumps(stats|{'html':str(HTML)},ensure_ascii=False),flush=True)
if __name__=='__main__':main()
