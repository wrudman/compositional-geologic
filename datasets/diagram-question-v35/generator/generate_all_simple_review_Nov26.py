from selection_stage_filters import assess as assess_selection_filters, IDS as SELECTION_FILTER_IDS
from extension_direction_sampling import EXTENSION_TYPES, matches_targets
from later_question_filters import assess as assess_later_filters
from extremal_vertex_clarity import inspect_question, MIN_EXTREMAL_GAP_FRACTION
from distance_comparison_constraints import MIN_REFERENCE_DISTANCE_RATIO
"""Nov26 review batch: current native splits, target workload, simple backgrounds.
No model calls. Finite-search failures are not claims of geometric impossibility.
"""
from pathlib import Path
import argparse,contextlib,hashlib,html,io,itertools,json,math,os,random,re,tempfile,zipfile
import xml.etree.ElementTree as ET
import BuildRandomMap,GraphCheck,map_helpers as mh
from line_crossing_quality import assess_crossed_regions,AREA_CLARITY_TEXT
from taxonomy_geometry_20261112 import MapView,xy,angle,labels,sub,cross,clip,poly_area,point_segment,sector_angle,spaced_subset
from taxonomy_identification_20261112 import TextIdentifiers,left_frame_starts
ROOT=Path(__file__).resolve().parent
SOURCE=ROOT/'geo_bench_question_taxonomy_final (Nov 26th).xlsx'
OUT=ROOT/'outputs/vertex_and_all_types_simple_review_Nov26'
EPS=1e-8

def c013_candidate_order(seed, reference, candidates):
 labels_sorted = sorted(candidates)
 rng = random.Random(f"C-013:{seed}:{reference}:{','.join(labels_sorted)}")
 rng.shuffle(labels_sorted)
 return labels_sorted

def read_specs():
 ns={'s':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
 with zipfile.ZipFile(SOURCE) as z:
  strings=[''.join(x.itertext()) for x in ET.fromstring(z.read('xl/sharedStrings.xml')).findall('s:si',ns)]
  comments={}
  for name in z.namelist():
   if re.match(r'xl/comments\d+.xml$',name):
    for c in ET.fromstring(z.read(name)).findall('.//s:comment',ns):comments[c.get('ref')]=''.join(c.find('s:text',ns).itertext())
  rows={}
  for row in ET.fromstring(z.read('xl/worksheets/sheet1.xml')).findall('.//s:row',ns):
   d={}
   for c in row.findall('s:c',ns):
    v=c.find('s:v',ns);value=v.text if v is not None else ''
    if c.get('t')=='s':value=strings[int(value)]
    d[re.sub(r'\d','',c.get('r'))]=value or ''
   if re.fullmatch(r'C-\d{3}',d.get('A','')):
    d['row']=int(row.get('r'));d['comments']={k:comments[k+row.get('r')] for k in 'GHIJKLMN' if k+row.get('r') in comments};rows[d['A']]=d
 from review_spec_overrides import apply_review_override
 from retired_question_types_Dec03 import EXCLUDED
 return {cid:apply_review_override(cid,row) for cid,row in rows.items() if cid not in EXCLUDED}

def levels(text):
 nums=[int(x) for x in re.findall(r'\d+',text)]
 if len(nums)<2:return [None]
 a,b=nums[:2];return sorted({a,(a+b)/2,b})
def slots(r):return list(itertools.product(levels(r['I']),levels(r['K'])))
def key(cid,p,f):
 fmt=lambda v:'None' if v is None else f'{v:g}'
 return f'{cid}:{fmt(p)}:{fmt(f)}'
def insideframe(v):return all(EPS<t<1-EPS for t in xy(v))
def frame(v):return not insideframe(v)
def boundary(f):return list(dict.fromkeys(f.vertices))
def verts(f,junction=False):return list(dict.fromkeys(list(f.trueVertices)+([v for v in boundary(f) if len(set(v.faces))>=3] if junction else [])))
def unionverts(u,sources,junction=False):
 vs=set(u.trueVertices)
 if junction:
  for v in boundary(u):
   if len({'U' if f in sources else f.letter if f.bounded else 'Outside' for f in v.faces})>=3:vs.add(v)
 return vs

def stream(V,table,need):
 rng=random.Random(V.seed);fs=list(V.fs);rng.shuffle(fs);ids=TextIdentifiers(V)
 from retired_question_types_Dec03 import EXCLUDED
 need={c:v for c,v in need.items() if c not in EXCLUDED}
 def want(cid):return cid in need and cid not in EXCLUDED
 def ex(f,axis,high=True):
  vs=sorted(V.cv[f],key=lambda v:xy(v)[axis],reverse=high)
  return vs[0] if len(vs)==1 or abs(xy(vs[0])[axis]-xy(vs[1])[axis])>=MIN_EXTREMAL_GAP_FRACTION*V.m.bounds[axis]-EPS else None
 from rotation_direction_sampling import INSTRUCTION_TYPES, ANSWER_TYPES, adapt as adapt_rotation, POLICY as ROTATION_POLICY
 rotation_targets={}
 for cid in INSTRUCTION_TYPES|ANSWER_TYPES:
  for p,feat in need.get(cid,[]):
   sampler=getattr(V,'rotation_direction_sampler',None);purpose='instruction' if cid in INSTRUCTION_TYPES else 'answer';condition=(cid,p,feat,getattr(V,'global_condition','unspecified'),purpose)
   rotation_targets[cid,p,feat]=sampler.target(condition,rng) if sampler else rng.choice(('Clockwise','Counterclockwise'))
   if cid=='C-091' and getattr(V,'c091_answer_target',None):rotation_targets[cid,p,feat]=V.c091_answer_target
 rotation_targets.update(getattr(V,'rotation_direction_targets',{}))
 rotation_graph=None
 review_quota_targets={}
 c036_preferred_count=rng.choice((2,3,4)) if 'C-036' in need else None
 c043_gap_targets={}
 from shared_edge_wording import edge_locators, target_edges, DECLARATION, clarify_shared_edges
 locator_graph={'vertices':[dict(id=v.num,x=v.p.x,y=v.p.y) for v in V.m.vertices],
                'regions':[dict(label=f.letter,vertex_ids=[v.num for v in V.bound[f]],corner_vertex_ids=[v.num for v in V.cv[f]]) for f in fs]}
 locator_index=edge_locators(locator_graph)
 def emit(cid,p,q,a,targets,inputs,evidence=None,feat=None,checks=()):
  if cid not in need or (p,feat) not in need[cid]:return
  if not q or '{' in q:return
  if cid in INSTRUCTION_TYPES|ANSWER_TYPES:
   nonlocal rotation_graph
   if rotation_graph is None:rotation_graph={'bounds':list(V.m.bounds),'vertices':[{'id':v.num,'x':v.p.x,'y':v.p.y} for v in V.m.vertices],'regions':[{'label':f.letter,'vertex_ids':[v.num for v in V.bound[f]]} for f in V.fs]}
   candidate=adapt_rotation({'condition_id':cid,'property_level':p,'feature_level':feat,'question':q,'answer':str(a),'question_inputs':inputs,'evidence':evidence or {},'checks':list(checks)},rotation_graph,rotation_targets[cid,p,feat])
   if candidate is None:return
   q,a,inputs,evidence,checks=[candidate[k] for k in ['question','answer','question_inputs','evidence','checks']]

  from boundary_target_sampling import IDS as BOUNDARY_IDS, classify as boundary_category, start_category as boundary_start
  if cid in BOUNDARY_IDS:
   category=boundary_category(V,inputs['target_region'])
   desired=getattr(V,'boundary_target_locations',{}).get((cid,p,feat))
   if desired is not None and category!=desired:return
   evidence=dict(evidence or {},target_location=category)
   start_kind=boundary_start(V,inputs,evidence)
   if start_kind is not None:evidence['start_location']=start_kind
   desired_start=getattr(V,'boundary_start_locations',{}).get((cid,p,feat))
   if desired_start is not None and start_kind!=desired_start:return
   checks=list(checks)+['Balance fully interior targets and targets sharing a frame edge where feasible; keep point-only frame contacts separate. Apply target strata before selecting the first matching example.']
  if cid in SELECTION_FILTER_IDS:
   filtering=assess_selection_filters(cid,inputs,evidence or {},{v.num:xy(v) for v in V.m.vertices},{f.letter:[v.num for v in V.bound[f]] for f in V.fs})
   if not filtering['acceptable']:return
   checks=list(checks)+filtering['checks']
  if cid in {'C-009','C-097'}:
   from point_neighbor_diversity_Dec04 import assess as assess_point_diversity,POLICY as POINT_DIVERSITY_POLICY
   focus=V.by[inputs['target_region']];layout=assess_point_diversity(V,focus,V.point_ns[focus])
   if not layout['point_neighbor_layout_preferred'] and rng.random()>=.15:return
   evidence=dict(evidence or {},**layout);checks=list(checks)+[POINT_DIVERSITY_POLICY]
  if cid=='C-070':
   from c070_walk_layout_Dec04 import assess as assess_angle_walk,POLICY as ANGLE_WALK_LAYOUT_POLICY
   layout=assess_angle_walk(V,inputs)
   first=q.split('.',1)[0];own_start=('of '+inputs['target_region']) in first or ('of region '+inputs['target_region']) in first
   if (not layout['walk_layout_preferred'] or not own_start) and rng.random()>=.15:return
   evidence=dict(evidence or {},**layout,start_locator_uses_target=own_start);checks=list(checks)+[ANGLE_WALK_LAYOUT_POLICY]
  if cid=='C-009':
   target=getattr(V,'c009_answer_targets',{}).get(p);qualifying=0 if str(a)=='None' else len(str(a).split(', '))
   if target is not None and qualifying!=target:return
   checks=list(checks)+['Local complexity is the vertex-only neighbor count (2 / 4 / 6). Enumerate every qualifying region; boundary corners are structural metadata. Answer size equals the local level; no None examples at these positive levels.']
  if cid=='C-036':
   count=len(inputs['edges']);en=', '.join(f'e{i+1}' for i in range(count));ln=', '.join(f'L{i+1}' for i in range(count));q=q.replace('Extend each edge in both directions to form lines L1, L2, … .',f'Extend {en} in both directions to form '+('line ' if count==1 else 'lines ')+ln+(', respectively.' if count>1 else '.'))
  if cid in EXTENSION_TYPES and not re.search(r'\b(horizontal|vertical)\b',q,re.I) and not matches_targets(cid,p,feat,inputs,{v.num:xy(v) for v in V.m.vertices},getattr(V,'extension_direction_targets',{})):return
  if cid in {'C-113','C-114','C-115','C-116','C-118','C-119','C-120','C-121','C-122','C-123'}:
   desired=getattr(V,'later_answer_targets',{}).get((cid,p,feat))
   if desired is not None and str(a)!=str(desired):return
   review=assess_later_filters(cid,inputs,evidence or {},{v.num:xy(v) for v in V.m.vertices},{f.letter:[v.num for v in V.bound[f]] for f in V.fs},V.m.bounds)
   if not review['acceptable']:return
   checks=list(checks)+review['checks']
  if cid=='C-036':
   from c036_selection_sampling import assess as assess_line_selection,POLICY as C036_SELECTION_POLICY
   selection=assess_line_selection(evidence['crossed_regions'],[f.letter for f in fs])
   for preference in ('line_contribution_preferred','overlap_preferred','selection_preferred'):
    if not selection[preference] and rng.random()>=.2:return
   evidence=dict(evidence,**selection);checks=list(checks)+[C036_SELECTION_POLICY]
   counts=[len(set(seq)) for seq in evidence['crossed_regions']]
   if min(counts)!=c036_preferred_count and rng.random()>=.25:return
   evidence=dict(evidence,crossed_region_counts=counts,preferred_crossed_region_count=c036_preferred_count)
   if getattr(V,'global_condition',None) in {'low','base'} and (len(fs)>8 or sum(insideframe(v) for v in V.m.vertices)>6):return
   checks=list(checks)+['Source edges must define distinct supporting lines. Vary crossed-region counts across generated examples, keeping the within-example count difference at most one. Retain extension-direction quotas.']
  if cid=='C-035':
   if getattr(V,'global_condition',None) in {'low','base'} and (len(fs)>8 or sum(insideframe(v) for v in V.m.vertices)>5):return
   points_by_id={v.num:xy(v) for v in V.m.vertices};path=evidence['vertex_path']
   gaps=[abs(points_by_id[a][0]-points_by_id[b][0]) for a,b in zip(path,path[1:])]
   if min(gaps)<.05*V.m.bounds[0]-EPS:return
   varied=len(set(evidence['directions']))>1
   if not varied and rng.random()>=.1:return
   evidence=dict(evidence,horizontal_step_sizes=gaps,direction_sequence_varied=varied)
   checks=list(checks)+['Every traversed edge has horizontal displacement at least 5% of diagram width. Prefer paths containing both Left and Right; all-Right paths remain valid at lower priority.']
  if cid=='C-034':
   if getattr(V,'global_condition',None) in {'low','base'} and (len(fs)>8 or sum(insideframe(v) for v in V.m.vertices)>4):return
   from c034_reference_sampling import assess as assess_reference_edges,POLICY as C034_POLICY
   quality=assess_reference_edges(inputs,evidence['distances'],{v.num:xy(v) for v in V.m.vertices},V.m.bounds)
   weight=.25**quality['reference_frame_edge_count']
   if not quality['reference_oblique_internal_count']:weight*=.4
   if not quality['reference_ranking_preferred']:weight*=.2
   if rng.random()>=weight:return
   evidence=dict(evidence,**quality);checks=list(checks)+[C034_POLICY]
  if cid=='C-032':
   heights=sorted(evidence['y_coordinates']);gap=heights[-1]-heights[-2]
   if gap>.25*V.m.bounds[1] and rng.random()>=.2:return
   evidence=dict(evidence,winning_height_gap=gap,height_gap_preferred=gap<=.25*V.m.bounds[1])
  if cid=='C-031':
   from c031_location_sampling import assess as assess_meeting_locations,POLICY as C031_LOCATION_POLICY
   quality=assess_meeting_locations(inputs,{v.num:xy(v) for v in V.m.vertices},V.m.bounds)
   if p>1 and not quality['meeting_location_preferred'] and rng.random()>=.1:return
   evidence=dict(evidence or {},**quality);checks=list(checks)+[C031_LOCATION_POLICY]
  from review_answer_sampling import categories as review_categories,classify as review_category,POLICY as REVIEW_ANSWER_POLICY
  allowed=review_categories(cid,p)
  if allowed:
   checks=list(checks)+[REVIEW_ANSWER_POLICY]
   category=review_category(cid,{'answer':str(a),'question_inputs':inputs,'evidence':evidence or {}})
   desired=getattr(V,'review_answer_targets',{}).get((cid,p,feat))
   sampler=getattr(V,'review_answer_sampler',None)
   if sampler is not None:
    quota_key=(cid,p,feat,getattr(V,'global_condition','unspecified'))
    if quota_key not in review_quota_targets:review_quota_targets[quota_key]=sampler.target(quota_key,rng,allowed)
    desired=review_quota_targets[quota_key]
   if desired is not None and category!=desired:return
  if cid=='C-042':
   from c042_path_sampling import assess as assess_path_sampling,POLICY as C042_PATH_POLICY,LEVEL_WEIGHTS
   evidence=dict(evidence or {},**assess_path_sampling(evidence['crossed_regions'],str(a)));checks=list(checks)+[C042_PATH_POLICY]
   if p==2 and getattr(V,'review_answer_sampler',None) is None and not getattr(V,'c042_preserve_lower',False) and rng.random()>=LEVEL_WEIGHTS[p]/max(LEVEL_WEIGHTS.values()):return
  from area_comparison_policy import IDS as AREA_IDS,assess as assess_area_comparison,POLICY as AREA_POLICY
  if cid in AREA_IDS:
   quality=assess_area_comparison(cid,evidence or {})
   if not quality['area_comparison_acceptable']:return
   if not quality['area_comparison_preferred'] and rng.random()>=.2:return
   evidence=dict(evidence or {},**quality);checks=list(checks)+[AREA_POLICY]
  if cid=='C-044':
   from c044_area_sampling import assess as assess_area_ranking,POLICY as C044_POLICY
   quality=assess_area_ranking((evidence or {})['values'].values())
   if not quality['acceptable']:return
   if quality['largest_adjacent_area_ratio']>2.5 and rng.random()>=.2:return
   evidence=dict(evidence or {},**quality)
   checks=list(checks)+[C044_POLICY]
  if cid=='C-046':
   from c046_area_sampling import assess as assess_largest_area,POLICY as C046_POLICY
   quality=assess_largest_area((evidence or {})['values'].values())
   if not quality['acceptable']:return
   if not quality['preferred_area_gap'] and rng.random()>=.2:return
   evidence=dict(evidence or {},**quality)
   checks=list(checks)+[C046_POLICY]
  if cid=='C-045':
   from c044_area_sampling import assess as assess_area_ranking
   quality=assess_area_ranking((evidence or {})['areas'].values())
   if not quality['acceptable']:return
   evidence=dict(evidence or {},**quality)
   checks=list(checks)+['Consecutive objects ranked by area, including U, must have area ratio at least 1.2. For full generation, balance U ranked smallest, middle, and largest within each local × global setting; retain two constituent regions and unchanged bounds.']
  if cid=='C-101':
   from review_answer_sampling import C101_POLICY
   checks=list(checks)+[C101_POLICY]
   checks=list(checks)+['Judge contact against the entire union: any shared edge with either constituent excludes the region, even if it has a point contact elsewhere.','Local complexity fixes the number of qualifying neighbors; no None or answer-size quota applies within a positive-count setting.']
  from remaining_review_filters_Nov30 import assess as assess_remaining,IDS as REMAINING_IDS
  if cid in REMAINING_IDS:
   review=assess_remaining(cid,inputs,evidence or {},{v.num:xy(v) for v in V.m.vertices},{f.letter:[v.num for v in V.bound[f]] for f in V.fs},V.m.bounds)
   if not review['acceptable']:return
   checks=list(checks)+review['checks']
  if cid in {'C-065','C-067'}:
   from angle_location_sampling import assess as assess_angle_locations,POLICY as ANGLE_LOCATION_POLICY
   location=assess_angle_locations(inputs,{v.num:xy(v) for v in V.m.vertices},{f.letter:[v.num for v in V.bound[f]] for f in V.fs},V.m.bounds)
   if not location['angle_location_preferred']:
    weight=(.15**location['frame_corner_angle_count'])*(.35 if location['interior_angle_count']*2<len(inputs['angles']) else 1)*(.4 if location['oblique_angle_count']==0 else 1)
    if rng.random()>=weight:return
   evidence=dict(evidence,**location);checks=list(checks)+[ANGLE_LOCATION_POLICY]
  if cid=='C-106':
   from c106_extension_quality import assess as assess_added_segments,POLICY as C106_POLICY
   quality=assess_added_segments(inputs,{v.num:xy(v) for v in V.m.vertices},{f.letter:[v.num for v in V.bound[f]] for f in V.fs},V.m.bounds)
   if not quality['extension_readable']:return
   evidence=dict(evidence,**quality);checks=list(checks)+[C106_POLICY]
  from centroid_readability import IDS as CENTROID_IDS,assess as assess_centroid_shape,POLICY as CENTROID_POLICY
  if cid in CENTROID_IDS:
   quality=assess_centroid_shape(cid,inputs,evidence,{v.num:xy(v) for v in V.m.vertices},{f.letter:[v.num for v in V.bound[f]] for f in V.fs})
   if not quality['centroid_shape_preferred'] and rng.random()>=.15:return
   evidence=dict(evidence,**quality);checks=list(checks)+[CENTROID_POLICY]
  if cid=='C-027':
   from c027_vertex_sampling import assess as assess_rank_vertices,POLICY as C027_POLICY
   quality=assess_rank_vertices(inputs,evidence['distances'],{v.num:xy(v) for v in V.m.vertices},V.m.bounds)
   weight=.25**quality['candidate_frame_corner_count']
   if quality['reference_vertex_location']=='frame_corner':weight*=.15
   if quality['candidate_interior_count']*2<len(inputs['vertex_ids']):weight*=.25
   if not quality['distance_gap_preferred']:weight*=.2
   if rng.random()>=weight:return
   evidence=dict(evidence,**quality);checks=list(checks)+[C027_POLICY]
  if cid=='C-025':
   from c025_direction_sampling import assess as assess_opening_scan,POLICY as C025_POLICY
   quality=assess_opening_scan(evidence['angles_degrees'],evidence['opening_directions'])
   if not quality['opening_nonreflex'] and rng.random()>=.05:return
   if not quality['direction_scan_preferred'] and rng.random()>=.2:return
   evidence=dict(evidence,**quality);checks=list(checks)+[C025_POLICY]
  if cid=='C-024':
   from c024_widest_union import assess as assess_union_widest,question as union_widest_question,POLICY as C024_POLICY
   quality=assess_union_widest(evidence['angles_degrees'])
   if not quality['union_widest_gap_acceptable']:return
   if not quality['union_widest_preferred'] and rng.random()>=.2:return
   if not evidence['rightmost_gap_preferred'] and rng.random()>=.2:return
   outline_preferred=p<4 or len(evidence['angles_degrees'])>=5
   if not outline_preferred and rng.random()>=.1:return
   evidence=dict(evidence,union_corner_count=len(evidence['angles_degrees']),union_outline_preferred=outline_preferred)
   checks=list(checks)+['For upper local level, prefer at least five genuine union corners rather than a triangle or quadrilateral. Balance locator direction jointly with Yes/No; audit the accepted batch for direction-answer association.']
   evidence=dict(evidence,**quality);checks=list(checks)+[C024_POLICY];q=union_widest_question(inputs['source_regions'],inputs['extremum'])
  if cid=='C-021':
   from c021_widest_sampling import assess as assess_widest_angle,POLICY as C021_POLICY
   owner=V.by[inputs['target_region']];angles=[math.degrees(angle(owner,v)) for v in V.cv[owner]];quality=assess_widest_angle(angles)
   if not quality['widest_gap_acceptable']:return
   if not quality['widest_gap_preferred'] and rng.random()>=.2:return
   if not quality['widest_nonreflex'] and rng.random()>=.05:return
   evidence=dict(evidence,**quality,angle_values_degrees=angles);checks=list(checks)+[C021_POLICY]
  if cid=='C-017':
   from c017_convexity_sampling import assess as assess_convexity,POLICY as C017_POLICY
   quality=assess_convexity(evidence['angles_degrees'])
   if not quality['convexity_readable']:return
   if not quality['convexity_layout_preferred'] and rng.random()>=.2:return
   evidence=dict(evidence,**quality);checks=list(checks)+[C017_POLICY,'Definition of convexity is provided in the shared Definitions section, not repeated in the question.']
  if cid=='C-016':
   if getattr(V,'global_condition',None) in {'low','base'} and (len(fs)>8 or sum(insideframe(v) for v in V.m.vertices)>4):return
   from c016_horizontal_layout import assess as assess_horizontal_layout,POLICY as C016_LAYOUT_POLICY
   quality=assess_horizontal_layout(inputs,{v.num:xy(v) for v in V.m.vertices},{f.letter:[v.num for v in V.bound[f]] for f in V.fs},V.m.bounds)
   if not quality['horizontal_layout_preferred'] and rng.random()>=.1:return
   evidence=dict(evidence,**quality);checks=list(checks)+[C016_LAYOUT_POLICY]
  if cid=='C-031':
   if any(abs(t-180)<5-1e-8 for t in evidence['union_angles_degrees']):return
   checks=list(checks)+['Union corners must differ from 180 degrees by at least 5 degrees; exactly straight boundary points remain non-vertices. Balance each feasible qualifying-point count from zero through the number tested.']
  if cid=='C-030':
   from c030_position_sampling import assess as assess_position_vertices,POLICY as C030_POLICY
   quality=assess_position_vertices(inputs,{v.num:xy(v) for v in V.m.vertices},V.m.bounds)
   if 'frame_corner' in quality['candidate_vertex_locations']:return
   if not quality['vertex_location_preferred'] and rng.random()>=.1:return
   evidence=dict(evidence or {},**quality);checks=list(checks)+[C030_POLICY]
  if cid=='C-028':
   from c028_cycle_sampling import assess as assess_vertex_cycle,POLICY as C028_POLICY
   quality=assess_vertex_cycle(inputs,{v.num:xy(v) for v in V.m.vertices},V.m.bounds,{f.letter:[v.num for v in V.cv[f]] for f in V.fs})
   if not quality['cycle_convex']:return
   if not quality['cycle_turn_acceptable']:return
   if quality['cycle_matches_region_boundary'] and rng.random()>=.05:return
   if not quality['vertex_location_preferred'] and rng.random()>=.1:return
   evidence=dict(evidence,**quality);checks=list(checks)+[C028_POLICY]
  if cid=='C-014':
   from centroid_cycle_quality import assess as assess_centroid_cycle,POLICY as C014_CYCLE_POLICY
   quality=assess_centroid_cycle(evidence['centers'])
   if not quality['cycle_turn_acceptable']:return
   if not quality['cycle_convex']:return
   evidence=dict(evidence,**quality);checks=list(checks)+[C014_CYCLE_POLICY]
  if cid=='C-109':
   values=sorted(evidence['lengths']);ratio=values[-1]/values[-2]
   if re.search(r'Let v\d+ be|\bbetween\b',q):return
   if ratio<1.4 and rng.random()>=.2:return
   def on_frame(edge):
    a,b=[next(v for v in V.m.vertices if v.num==n) for n in edge]
    return any(abs(xy(a)[axis]-side)<EPS and abs(xy(b)[axis]-side)<EPS for axis,limit in enumerate(V.m.bounds) for side in (0,limit))
   frame_count=sum(on_frame(e) for e in inputs['edges'])
   if ratio>2 and rng.random()>=.2:return
   if frame_count and rng.random()>=.25**frame_count:return
   evidence=dict(evidence,largest_runner_up_length_ratio=ratio,frame_edge_candidate_count=frame_count)
   checks=list(checks)+['Prefer largest/runner-up ratios 1.4–2.0 and direct edge locators with fewer frame-edge candidates; preserve hard ratio >=1.2 and correct-answer position quotas.']
   if p==2:q=q.replace('Which edge is longest?','Which edge is longer?')
  if cid=='C-108':
   if any(f.letter=='U' for f in fs):return
   if (evidence.get('union_longest_on_frame') or evidence.get('comparison_longest_on_frame')) and rng.random()>=.15:return
   checks=list(checks)+['Prefer neither compared longest edge to lie on the frame; frame-based maxima remain a minority sampling category. Reserve U for the union, not an existing region.']
  if cid=='C-066':
   count=0 if str(a)=='None' else len(str(a).split(', '))
   if getattr(V,'review_answer_sampler',None) is None and ('C-066',p,feat) not in getattr(V,'review_answer_targets',{}):
    weight=.1 if count in (0,p) else .8/(p-1)
    if rng.random()>=weight/max(.1,.8/(p-1)):return
   evidence=dict(evidence,qualifying_angle_count=count)
   checks=list(checks)+['Balance actual qualifying counts 0 through n within each local × global setting: target about 10% None, 10% all, and 80% spread evenly across partial counts where feasible. Record achieved proportions without relaxing filters or bounds.']
  if cid=='C-039':
   from c034_reference_sampling import assess as assess_above_edges
   quality=assess_above_edges(inputs,[],{v.num:xy(v) for v in V.m.vertices},V.m.bounds)
   if rng.random()>=.25**quality['reference_frame_edge_count']:return
   if p>2 and str(a)=='None' and getattr(V,'review_answer_sampler',None) is None and rng.random()>=.1:return
   evidence=dict(evidence,reference_frame_edge_count=quality['reference_frame_edge_count'])
   checks=list(checks)+['Prefer fewer frame references. Balance Yes/No for one candidate; for multiple candidates prefer nonempty, especially partial selections, retaining some None and all-selected answers.']
  if cid=='C-038':
   if getattr(V,'global_condition',None) in {'low','base'} and (len(fs)>8 or sum(insideframe(v) for v in V.m.vertices)>5):return
   if not evidence['distinct_edges'] or not evidence['chain_readable']:return
   if str(a)=='Yes' and evidence['reference_frame_edge_count'] and rng.random()>=.1:return
   if str(a)=='No' and not evidence['near_miss_no'] and rng.random()>=.1:return
   from c038_edge_chain import POLICY as C038_POLICY, LAYOUT_POLICY, assess_layout
   source_labels=set(inputs['source_regions'])
   layout=assess_layout([[xy(v) for v in V.cv[f]] for f in V.fs if f.letter in source_labels])
   if not layout['layout_diversity_preferred'] and rng.random()>=.2:return
   evidence=dict(evidence,**layout)
   checks=list(checks)+[C038_POLICY,LAYOUT_POLICY]
  if cid=='C-037':
   from c034_reference_sampling import assess as assess_rank_edges
   quality=assess_rank_edges(inputs,[],{v.num:xy(v) for v in V.m.vertices},V.m.bounds)
   weight=.25**quality['reference_frame_edge_count']
   if not quality['reference_oblique_internal_count']:weight*=.4
   if rng.random()>=weight:return
   evidence=dict(evidence,reference_frame_edge_count=quality['reference_frame_edge_count'],reference_oblique_internal_count=quality['reference_oblique_internal_count'])
   checks=list(checks)+['Prefer internal oblique edges and fewer frame edges; independently shuffle candidate edge labels.']
  if cid in {'C-037','C-107'}:
   vals=sorted(evidence['lengths']);span=vals[-1]/vals[0];adjacent=[b/a for a,b in zip(vals,vals[1:])];preferred=span<=6 and max(adjacent)<=3
   if not preferred and rng.random()>=.2:return
   evidence=dict(evidence,length_span_ratio=span,length_span_preferred=preferred)
   checks=list(checks)+['Prefer longest/shortest length ratio <=6 and adjacent ratios <=3, while retaining the hard adjacent ratio >=1.2. Prefer simple neighbor locators, then clear own-region endpoint descriptions; keep unique fallbacks. A straight edge remains one edge even if its neighboring region changes along it.']
  if cid=='C-105':
   from c105_scan_sampling import assess as assess_scan,POLICY as C105_POLICY
   quality=assess_scan(evidence['edge_lengths'])
   if not quality['scan_ratio_acceptable']:return
   if not quality['scan_layout_preferred'] and rng.random()>=.2:return
   evidence=dict(evidence,**quality);checks=list(checks)+[C105_POLICY]
  if cid=='C-067':
   from c067_angle_comparison import assess as assess_largest_angle,POLICY as C067_POLICY
   quality=assess_largest_angle(evidence['angles_degrees'])
   if not quality['largest_angle_gap_acceptable']:return
   if not quality['largest_angle_gap_preferred'] and rng.random()>=.2:return
   evidence=dict(evidence,**quality);checks=list(checks)+[C067_POLICY]
   if len({a['region'] for a in inputs['angles']}) != 1:return
   checks=list(checks)+['All candidate angles must belong to one region.']
   owner=inputs['angles'][0]['region']
   q=f'Which of the following interior angles of region {owner} is the largest?\n\n'+q.removesuffix(' Which angle is largest?')
  if cid=='C-065':
   from c065_angle_ranking import assess as assess_angle_ranking,POLICY as C065_POLICY
   quality=assess_angle_ranking(evidence['angles_degrees'])
   if not quality['angle_ranking_acceptable']:return
   if not quality['angle_ranking_preferred'] and rng.random()>=.2:return
   evidence=dict(evidence,**quality);checks=list(checks)+[C065_POLICY]
   owner=inputs['angles'][0]['region']
   q=f'Order the following interior angles of region {owner} from smallest to largest.\n\n'+q.removesuffix(' Order these angles from smallest to largest.')
  if cid=='C-063':
   from c063_angle_comparison import assess as assess_angle_gap,POLICY as C063_GAP_POLICY
   quality=assess_angle_gap(evidence['angle_values_degrees'])
   if not quality['angle_gap_acceptable']:return
   if not quality['angle_gap_preferred'] and rng.random()>=.2:return
   evidence=dict(evidence,**quality);checks=list(checks)+[C063_GAP_POLICY]
   from c063_angle_wording import merge_definitions,POLICY as C063_WORDING_POLICY
   q=merge_definitions(q);checks=list(checks)+[C063_WORDING_POLICY]
  from angle_owner_wording import rewrite as rewrite_angle_owner,IDS as ANGLE_OWNER_IDS,POLICY as ANGLE_OWNER_POLICY
  if cid in ANGLE_OWNER_IDS:
   q,owner_records=rewrite_angle_owner(cid,q,inputs,{v.num:xy(v) for v in V.m.vertices},{f.letter:[v.num for v in V.bound[f]] for f in V.fs},V.m.bounds)
   evidence=dict(evidence or {},angle_owner_locator_checks=owner_records);checks=list(checks)+[ANGLE_OWNER_POLICY]
  extrema=inspect_question(q,{f.letter:[v.num for v in V.cv[f]] for f in V.fs},{v.num:xy(v) for v in V.m.vertices},V.m.bounds)
  if any(not r['valid'] for r in extrema):return
  if extrema:
   preferred=all(r['gap'] is None or r['gap']+1e-9>=.05*V.m.bounds[r['axis']] for r in extrema)
   if not preferred and rng.random()>=.2:return
   evidence=dict(evidence or {},extremal_gap_preferred=preferred)
   checks=list(checks)+['Prefer cardinal extremal gaps of at least 5% of the relevant diagram axis; retain the 3% hard minimum.']
  if extrema:checks=list(checks)+['Cardinal extremal vertices must differ from every other vertex of their region by at least 3% of diagram width (left/right) or height (top/bottom).']
  from edge_declaration_readability import rewrite as rewrite_edge_declarations
  q,locator_checks=rewrite_edge_declarations(q,[dict(record) for text,record in ids.edge_checks.items() if text in q],{v.num:xy(v) for v in V.m.vertices},{f.letter:[v.num for v in V.bound[f]] for f in V.fs},V.m.bounds)
  from question_description_cleanup import cleanup as cleanup_descriptions,POLICY as DESCRIPTION_POLICY
  q,locator_checks,description_changes=cleanup_descriptions(q,locator_checks,{v.num:xy(v) for v in V.m.vertices},{f.letter:[v.num for v in V.bound[f]] for f in V.fs},V.m.bounds)
  if description_changes:
   evidence=dict(evidence or {},description_cleanup=description_changes);checks=list(checks)+[DESCRIPTION_POLICY]
  if any(r.get('readability_rewritten') for r in locator_checks) and rng.random()>=.2:return
  if cid in {'C-039','C-043','C-057','C-113'} and re.search(r'Let v\d+ be|\bbetween\b',q):return
  if cid=='C-107':
   if re.search(r'Let v\d+ be|\bbetween\b',q):return
   checks=list(checks)+['Use unique direct shared-region or frame-side edge locators; no auxiliary vertex definitions.']
  if cid=='C-109':
   owner=targets[0].letter
   if any(f.letter!=owner for f in targets) or ' between ' in q:return
   definitions=q.rsplit(' Which edge is ',1)[0].replace(f'the edge of {owner} ','the edge ')
   adjective='longer' if p==2 else 'longest'
   q=f'Which of the following edges of region {owner} is {adjective}?\n\n{definitions}'
   checks=list(checks)+['All candidate edges belong to one region and are numbered clockwise.']
  if cid=='C-092':
   from c092_question_wording import rewrite as simplify_c092,POLICY as C092_WORDING_POLICY
   q=simplify_c092(q,len(inputs['candidate_vertex_ids']));checks=list(checks)+[C092_WORDING_POLICY]
   if not re.search(r'Let e1 be the edge of [A-Z] that meets region [A-Z]\.',q):return
  from reference_label_numbering import apply as number_reference_labels
  from participant_wording_Dec03 import attach_display
  if cid=='C-067':
   from angle_owner_wording import shared_region_angle_prompt
   q=shared_region_angle_prompt(q,inputs['angles'][0]['region'])
  result=attach_display(number_reference_labels(dict(condition_id=cid,property_level=p,feature_level=feat,question=q,answer=str(a),target_regions=sorted({f.letter for f in targets}),question_inputs=inputs,evidence=evidence or {},checks=list(checks),edge_locator_checks=locator_checks)))
  if DECLARATION.search(result['question']):
   if any(frozenset(pair) not in locator_index for pair in target_edges(result)):return
   clarify_shared_edges(result,locator_graph)
  from region_vertex_wording import REGION_CORNER, revise_item
  if any(REGION_CORNER.search(result[field]) for field in ('question','display_question')):
   try:
    revise_item(result, {face.letter:face for face in V.fs}, V.m.bounds)
   except ValueError:
    return
  yield result
 def nslabel(s):return labels(sorted(f.letter for f in s))
 def pointsdecl(vs,start=1):
  texts=[ids.vertex(v,no_angle=True) for v in vs]
  if not all(texts):return None
  return ' '.join(f'Let v{i+start} be {text}.' for i,text in enumerate(texts))
 def edgepool(owner=None,prefer_owner=False):
  out=[];seen=set()
  for f in ([owner] if owner else fs):
   for e in V.edges[f]:
    geometric_key=frozenset((e['a'],e['b']))
    # The source region is part of neighbor-extension tasks: retain both owners.
    k=(geometric_key,f) if set(need)&{'C-057','C-099','C-120'} else geometric_key
    text=ids.edge(f,e,prefer_owner=prefer_owner)
    if text and k not in seen:out.append((f,e,text));seen.add(k)
  return out
 def longest_edge_pool(owner):
  pool=[]
  for edge in V.edges[owner]:
   pair=[edge['a'].num,edge['b'].num]
   entry=locator_index.get(frozenset(pair))
   if entry:
    text=entry[0]
    ids.edge_checks[text]=dict(kind='edge',description=text,owner=owner.letter,endpoint_ids=pair,unique=True,endpoint_descriptions=None)
    pool.append((owner,edge,text))
  return pool
 def edgedecl(es):return ' '.join(f'Let e{i+1} be {t}.' for i,(_,e,t) in enumerate(es))
 def choose(seq,n,limit=45):
  from candidate_subset_sampling_Dec04 import choose as propose_subsets
  return propose_subsets(seq,n,limit,rng)
 def distinct(vals,gap=1e-7):return all(b-a>gap for a,b in zip(sorted(vals),sorted(vals)[1:]))
 def pvals(cid):return sorted({p for p,f in need.get(cid,[]) if p is not None})
 line_quality_cache={}
 def area_quality(a,b,crossed):
  signature=tuple(sorted((tuple(a),tuple(b))))
  if signature not in line_quality_cache:
   result=assess_crossed_regions({g.letter:V.points[g] for g in set(crossed)},a,b,sum(V.areas.values()))
   line_quality_cache[signature]=result
   if not hasattr(V,'area_quality_metrics'):V.area_quality_metrics={'lines_checked':0,'failed_5_percent':0}
   V.area_quality_metrics['lines_checked']+=1
   V.area_quality_metrics['failed_5_percent']+=int(any(r['smaller_area_fraction'] is None or r['smaller_area_fraction']<.05-1e-12 for r in result['regions'].values()))
  return line_quality_cache[signature]
 allv=list(dict.fromkeys(v for f in fs for v in V.cv[f]));rng.shuffle(allv)
 described=[v for v in allv if ids.vertex(v,no_angle=True)]
 def reference_vertices(exclude=()):
  candidates=[]
  for v in described:
   owners=[f for f in fs if f not in exclude and v in V.cv[f]]
   rng.shuffle(owners)
   if owners:
    owner=owners[0];description=ids.vertex(v,owner,no_angle=True)
    if description:candidates.append((owner,v,description))
  rng.shuffle(candidates)
  return candidates
 # Hold location categories fixed while testing distance constraints, rather
 # than letting first-success filtering select the reference locations.
 c048_locations={k:tuple(rng.choice(('interior','frame')) for _ in range(2)) for k in pvals('C-048')}
 c048_locations.update(getattr(V,'c048_reference_locations',{}))
 c056_locations={k:rng.choice(('interior','frame')) for k in pvals('C-056')}
 c056_locations.update(getattr(V,'c056_start_locations',{}))
 c056_targets={k:rng.choice(('interior','frame_edge')) for k in pvals('C-056')}
 c056_targets.update(getattr(V,'c056_target_locations',{}))
 ep=edgepool();rng.shuffle(ep)
 # Direct enumeration, neighbors, walks, and whole-region candidates.
 yield from emit('C-002',len(fs),'How many labeled regions are there in the diagram?',len(fs),fs,{'regions':[f.letter for f in fs]},checks=['All labeled regions counted; local/global counts are coupled.'])
 from intersection_answer_sampling import IDS as INTERSECTION_IDS, classify as intersection_category, feasible_categories, PREFERENCE_TEXT
 intersection_targets={}
 for cid in INTERSECTION_IDS:
  for p,feat in need.get(cid,[]):
   sampler=getattr(V,'intersection_answer_sampler',getattr(V,'c057_answer_sampler',None) if cid=='C-057' else None)
   batch_key=(cid,p,feat,getattr(V,'global_condition','unspecified'))
   crossed_count=p if cid in INTERSECTION_IDS else None
   neighbor_count=feat if cid in INTERSECTION_IDS else None
   intersection_targets[cid,p,feat]=sampler.target(batch_key,rng,crossed_count,neighbor_count) if sampler is not None else rng.choice(feasible_categories(crossed_count,neighbor_count))
 for (p,feat),target in getattr(V,'c057_answer_category_targets',{}).items():intersection_targets['C-057',p,feat]=target
 intersection_targets.update(getattr(V,'intersection_answer_category_targets',{}))
 from intersection_answer_sampling import C099_COUNT_POLICY,c099_feasible_counts
 c099_count_targets={}
 for p,feat in need.get('C-099',[]):
  sampler=getattr(V,'c099_answer_count_sampler',None)
  batch_key=('C-099',p,feat,getattr(V,'global_condition','unspecified'))
  c099_count_targets[p,feat]=sampler.target(batch_key,rng,min(p,feat)) if sampler else rng.choice(c099_feasible_counts(min(p,feat)))
  # Cardinality quotas replace all/partial/none for this question type.
  intersection_targets['C-099',p,feat]=None
 c099_count_targets.update(getattr(V,'c099_answer_count_targets',{}))

 from c097_sampling import PREFERENCE_TEXT as C097_PREFERENCE
 c097_locations={}
 for p,feat in need.get('C-097',[]):
  sampler=getattr(V,'c097_reference_sampler',None)
  condition_key=('C-097',p,feat,getattr(V,'global_condition','unspecified'))
  c097_locations[p,feat]=sampler.target(condition_key,rng) if sampler is not None else rng.choice(('frame','interior'))
 c097_locations.update(getattr(V,'c097_reference_locations',{}))
 if want('C-008'):
  from c008_sampling import target_kind,CONSTRAINT
  for v in sorted(described,key=lambda v:({'interior':0,'frame_boundary':1,'frame_corner':2,'bare_frame_corner':3}[target_kind(v)],rng.random())):
   description=ids.vertex(v,no_angle=True)
   yield from emit('C-008',None,f'Let v1 be {description}. How many edges, including frame edges, are incident to v1? Count each edge leaving the point once.',len(v.outarcs),[f for f in v.faces if f.bounded],{'vertex_id':v.num,'target_kind':target_kind(v)},{'incident_edge_count':len(v.outarcs)},feat=len(v.outarcs),checks=['Frame edges included; each outgoing edge counted once.',CONSTRAINT])
 for f in fs:
  n=len(V.cv[f]);name=f.letter;top=ex(f,1);bot=ex(f,1,False);right=ex(f,0)
  for cid,noun in [('C-005','interior angles'),('C-011','edges')]:yield from emit(cid,n,f'How many {noun} does region {name} have?',n,[f],{'target_region':name},{'corner_vertex_ids':[v.num for v in V.cv[f]]})
  for cid,ns,p,feat,phrase in [('C-003',V.all_ns[f],None,len(V.all_ns[f]),'touch'),('C-009',V.point_ns[f],len(V.point_ns[f]),None,'touch only at a vertex, without sharing an edge with'),('C-012',V.edge_ns[f],len(V.edge_ns[f]),None,'share an edge with')]:
   yield from emit(cid,p,f'Which regions {phrase} region {name}? Enter “None” if there are none.',nslabel(ns),[f]+list(ns),{'target_region':name},{'neighbors':sorted(g.letter for g in ns),'boundary_corner_count':n},feat,checks=['All qualifying neighbors included; Outside excluded; shared-edge contact is not vertex-only contact.'])
  if want('C-006'):
   vertices=list(V.cv[f]);rng.shuffle(vertices)
   for vertex in vertices:
    description=ids.vertex(vertex,f,no_angle=True)
    if not description:continue
    others=[g for g in fs if g is not f and vertex in V.cv[g]]
    yield from emit('C-006',None,f'Let v1 be {description}. Let a1 be the interior angle of region {name} at v1. Which regions other than region {name} have an interior angle at the same vertex as a1? Enter “None” if there are none.',nslabel(others),[f]+others,{'target_region':name,'vertex_id':vertex.num},feat=len(others),checks=['Only boundary turns count as interior angles; straight points excluded.','Target vertex varies among uniquely described vertices.'])
  from vertex_reference_sampling import options as vertex_options, PREFERENCE_TEXT as VERTEX_REFERENCE_POLICY
  references=vertex_options(V,ids,f);rng.shuffle(references)
  if want('C-091') or want('C-035') or want('C-112'):
   for (start,start_description),(stop,stop_description) in itertools.permutations(references,2):
    cv=V.cv[f];i=cv.index(start);cw=cv[i::-1]+cv[:i:-1];ccw=cv[i:]+cv[:i];k=cw.index(stop)
    if want('C-091'):
     a,b=k-1,len(cv)-k-1
     preferred_split=getattr(V,'c091_preferred_split',None) if a+b==5 else None
     if preferred_split is None and a+b==5:preferred_split=(2,3) if rng.random()<.8 else (1,4)
     preferred_direction=getattr(V,'c091_answer_target',None)
     if preferred_direction is None:preferred_direction=rng.choice(('Clockwise','Counterclockwise'))
     answer_direction='Clockwise' if a>b else 'Counterclockwise'
     turns=[]
     for vi,v in enumerate(cv):
      if v in (start,stop):continue
      incoming=sub(xy(v),xy(cv[vi-1]));outgoing=sub(xy(cv[(vi+1)%len(cv)]),xy(v))
      turns.append(math.degrees(math.atan2(abs(cross(incoming,outgoing)),sum(u*w for u,w in zip(incoming,outgoing)))))
     if all(t>=15-1e-9 for t in turns) and min(a,b)>=1 and a!=b and (preferred_split is None or tuple(sorted((a,b)))==tuple(preferred_split)) and answer_direction==preferred_direction:
      yield from emit('C-091',a+b,f'Let v1 be {start_description}. Let v2 be {stop_description}. Do you pass through more vertices of {name} when you travel clockwise or counterclockwise from v1 to v2?',answer_direction,[f],{'target_region':name,'start_vertex_id':start.num,'end_vertex_id':stop.num},{'clockwise_intermediate':a,'counterclockwise_intermediate':b},checks=['Endpoints excluded; both paths contain a vertex; path counts differ.','Every counted intermediate vertex must turn by at least 15 degrees from a straight continuation. Reject the candidate rather than omitting a real vertex.','Sampling preference at total 5: target 80% 2-vs-3 and 20% 1-vs-4; both remain eligible. Balance Clockwise/Counterclockwise within each local × global condition. Candidate filtering may affect achieved proportions; audit the final batch.',VERTEX_REFERENCE_POLICY])
    if want('C-035'):
     for initial_direction in ('Left','Right'):
      sign=1 if initial_direction=='Right' else -1
      paths=[w[:w.index(stop)+1] for w in [ccw,cw] if sign*(xy(w[1])[0]-xy(start)[0])>EPS]
      if len(paths)!=1:continue
      path=paths[0]
      if all(abs(xy(v)[0]-xy(u)[0])>EPS for u,v in zip(path,path[1:])):
       directions=['Right' if v.p.x>u.p.x else 'Left' for u,v in zip(path,path[1:])]
       yield from emit('C-035',len(directions),f'Let v1 be {start_description}. Let v2 be {stop_description}. Starting at v1, take the edge of region {name}’s boundary that leads to the {initial_direction.lower()}, then follow the boundary until you reach v2. Stop there. For each edge you traverse, indicate whether you move to the left or to the right.',labels(directions),[f],{'target_region':name,'start_vertex_id':start.num,'end_vertex_id':stop.num,'initial_direction':initial_direction},{'vertex_path':[v.num for v in path],'directions':directions},checks=['The specified Left or Right initial move must uniquely determine the path. Balance initial directions within each local × global setting where feasible.',VERTEX_REFERENCE_POLICY])
    if want('C-112'):
     turn_degrees=[]
     for j in range(1,k):
      incoming=sub(xy(cw[j]),xy(cw[j-1]));outgoing=sub(xy(cw[j+1]),xy(cw[j]))
      turn_degrees.append(math.degrees(math.atan2(abs(cross(incoming,outgoing)),sum(u*v for u,v in zip(incoming,outgoing)))))
     if len(cv)-k>=2 and all(t>=15-1e-9 for t in turn_degrees):
      yield from emit('C-112',k,f'Let v1 be {start_description}. Let v2 be {stop_description}. Starting at v1, follow the boundary of region {name} clockwise until you reach v2. How many edges do you traverse?',k,[f],{'target_region':name,'start_vertex_id':start.num,'end_vertex_id':stop.num},{'clockwise_vertex_path':[v.num for v in cw[:k+1]],'intermediate_turn_degrees':turn_degrees,'untraversed_edge_count':len(cv)-k},checks=['Boundary walk, not a ray; old ray constraint in column M conflicts with the revised question.','Each intermediate turn on the traversed path must deviate at least 15 degrees from straight continuation.','The untraversed boundary must contain at least two edges, avoiding an almost complete circuit.',VERTEX_REFERENCE_POLICY])
  starts=[v for v in V.cv[f] if ids.vertex(v,f,no_angle=True)]
  rng.shuffle(starts)
  for start in starts:
   intro=f'Let v1 be {ids.vertex(start,f,no_angle=True)}. Starting at v1, trace the boundary of region {name} counterclockwise until you return to v1. '
   for cid,points in [('C-056',True),('C-119',False)]:
    if want(cid):
     if cid!='C-056' and len({g for g in start.faces if g.bounded})>2:continue
     order=V.boundary_order(f,start,points,first_edge_start=points)
     target_location='frame_edge' if any(any(abs(getattr(e['a'].p,axis)-side)<EPS and abs(getattr(e['b'].p,axis)-side)<EPS for axis in ['x','y'] for side in [0,1]) for e in V.edges[f]) else ('interior' if all(insideframe(v) for v in V.bound[f]) else 'frame_point_only')
     if cid=='C-056' and c056_targets.get(len(order))!=target_location:continue
     if cid=='C-056' and c056_locations.get(len(order))!=('interior' if insideframe(start) else 'frame'):continue
     question=intro+('List, in order, every region touched, including point contacts. ' if points else 'List, in order, the regions on the other side of its boundary; point contacts do not count. ')+'Treat outside the frame as “Outside”. List a region again if encountered again later.'
     yield from emit(cid,len(order),question,labels(order),[f]+list(V.all_ns[f]),{'target_region':name,'start_vertex_id':start.num},{'encounter_sequence':order,'ordered_encounter_count':len(order),'local_complexity_measure':'ordered_neighbor_encounters','start_location':'interior' if insideframe(start) else 'frame','target_location':target_location},checks=['Start across the first traversed edge; on returning to the start include its remaining point contacts in traversal order. Do not repeat the first-edge neighbor just to close the walk. Retain later repeated encounters and Outside.']+(['Sample interior/frame start locations before candidate filtering; aim for equal numbers within each local × global condition where feasible. Interior junctions are allowed when uniquely identified.','Also balance fully interior targets and targets sharing a frame edge; point-only frame contact is a separate category.'] if cid=='C-056' else []))
   if want('C-098') and len({g for g in start.faces if g.bounded})<=2 and V.point_ns[f] and not any(start in V.bound[g] for g in V.point_ns[f]) and all(len(set(V.bound[f])&set(V.bound[g]))==1 for g in V.point_ns[f]):
    import Questions as Q
    try:order,records,groups=Q.VertexOnlyBoundaryOrder(f,start,True)
    except ValueError:order=None
    if order is not None:
     if len(order)>=4 and len(groups)<2 and rng.random()>=.1:continue
     if getattr(V,'global_condition',None) in {'global','high','complex'} and not all(insideframe(v) for v in V.bound[f]) and rng.random()>=.2:continue
     measure=getattr(V,'c098_workload_measure','ordered_neighbors')
     workload=len(order) if measure=='ordered_neighbors' else n
     angular_rule=''
     yield from emit('C-098',workload,intro+f'List, in order, the regions that touch region {name} only at a single vertex and share no edge with it. Only include labeled regions inside the frame; exclude Outside.'+angular_rule+(' Enter “None” if there are none.' if measure=='legacy_boundary_vertices' else ''),labels(g.letter for g in order),[f]+list(V.point_ns[f]),{'target_region':name,'start_vertex_id':start.num},{'encounters':records,'local_complexity_measure':measure,'ordered_neighbor_count':len(order),'boundary_vertex_count':n,'contact_groups':groups},checks=['One contact per candidate; different candidates may share a contact point, ordered by the exterior angular sweep; excludes Outside.']+(['Local complexity is the number of vertex-only neighbors to put in boundary encounter order (2–6 in this review).'] if measure=='ordered_neighbors' else []))
  # Scan-to-first-match tasks use actual comparisons, not total vertex count.
  for cid,isangle in [('C-063',True),('C-105',False)]:
   if not want(cid):continue
   objects=V.cv[f] if isangle else V.edges[f]
   vals=[angle(f,v) if isangle else v['length'] for v in objects]
   for scan_direction in ('Counterclockwise','Clockwise'):
    for i,obj in enumerate(objects):
     indices=[(i+(1 if scan_direction=='Counterclockwise' else -1)*j)%len(objects) for j in range(len(objects))];walk=[objects[j] for j in indices];vs=[vals[j] for j in indices]
     first=next((j for j in range(1,len(vs)) if vs[j]>vs[0]+EPS),None)
     if isangle:
      decl=pointsdecl(walk)
      if not decl:continue
      q=decl+' '+ ' '.join(f'Let a{j+1} be the interior angle of region {name} at v{j+1}.' for j in range(len(walk)))+f' Starting at a1 and moving {scan_direction.lower()} around {name}, name the first angle encountered that is larger than a1. Do not count a1 itself. Enter “None” if there are none.'
      yield from emit(cid,first if first is not None else len(vs)-1,q,f'a{first+1}' if first is not None else 'None',[f],{'target_region':name,'reference_vertex_id':obj.num,'traversal_direction':scan_direction},{'angle_values_degrees':[math.degrees(v) for v in vs]},checks=['Every prior angle is no larger; workload equals comparisons before first larger angle.'])
     else:
      text=ids.edge(f,obj);hit=walk[first] if first is not None else None
      if text and (hit is None or len(hit['meets'])==1):
       other=next(iter(hit['meets'])) if hit is not None else None;answer=other.letter if other is not None and other.bounded else 'Outside' if other is not None else 'None'
       q=f'Let e1 be {text}. Starting at e1 and moving {scan_direction.lower()} around {name}, find the first edge longer than e1, not counting e1 itself. Which region lies across that edge? Treat outside the frame as “Outside”. Enter “None” if no longer edge exists.'
       yield from emit(cid,first if first is not None else len(vs)-1,q,answer,[f]+([other] if other is not None and other.bounded else []),{'target_region':name,'source_edge':[obj['a'].num,obj['b'].num],'traversal_direction':scan_direction},{'edge_lengths':vs},checks=['All earlier edges no longer; returned edge has one unambiguous neighboring region.'])
  if want('C-021') and n in pvals('C-021'):
   vs=sorted(V.cv[f],key=lambda v:angle(f,v),reverse=True);d=sector_angle(f,vs[0]);diffs=[abs(math.atan2(math.sin(d-a),math.cos(d-a))) for a in [0,math.pi/2,math.pi,3*math.pi/2]]
   if angle(f,vs[0])-angle(f,vs[1])>EPS and min(diffs)<=math.radians(15):
    yield from emit('C-021',n,f'Let a1 be the widest interior angle of region {name}. Which direction does it open toward: up, down, left, or right?',['Right','Up','Left','Down'][diffs.index(min(diffs))],[f],{'target_region':name},{'bisector_degrees':math.degrees(d),'widest_vertex_id':vs[0].num},checks=['Unique widest angle; bisector within 15 degrees of returned direction.'])
  # Local contact ranking.
  ns=V.point_ns[f];contact={g:set(V.bound[f])&set(V.bound[g]) for g in ns}
  if ns and all(len(v)==1 for v in contact.values()):
   loc={g:next(iter(v)) for g,v in contact.items()}
   ordered=sorted(ns,key=lambda g:loc[g].p.y,reverse=True)
   if all(loc[a].p.y-loc[b].p.y>=.08-EPS for a,b in zip(ordered,ordered[1:])):
    from c100_layout_sampling import describe as c100_layout,POLICY as C100_LAYOUT_POLICY
    layout=c100_layout([xy(loc[g]) for g in ns],V.centers[f][0])
    yield from emit('C-100',len(ns),f'Order the regions that touch region {name} only at a single point from top to bottom by the position of their shared point. A region that shares an edge does not count.',labels(g.letter for g in ordered),[f]+list(ns),{'target_region':name},{'target_boundary_vertex_count':n,'contact_heights':{g.letter:loc[g].p.y for g in ns},'layout':layout},feat=None,checks=['Unique contact per neighbor; adjacent contact heights at least 8% of diagram height apart.',C100_LAYOUT_POLICY])
   if want('C-097') and len(ns)>=2:
    candidates=[]
    for g,ref,description in reference_vertices(exclude=(f,)):
     if any(point_segment(xy(ref),xy(a),xy(b))<=EPS for h in ns for a,b in zip(V.bound[h],V.bound[h][1:]+V.bound[h][:1])):continue
     kind='interior' if insideframe(ref) else 'frame'
     desired=c097_locations.get((len(ns),None))
     if desired is not None and kind!=desired:continue
     ds={h:math.dist(xy(ref),xy(v)) for h,v in loc.items()};rank=sorted(ds,key=ds.get)
     if ds[rank[0]]>EPS and ds[rank[1]]/ds[rank[0]]>=MIN_REFERENCE_DISTANCE_RATIO:
      candidates.append((ds[rank[1]]/ds[rank[0]],g,ref,description,ds,rank,kind))
    candidates.sort(key=lambda row:row[0])
    for ratio,g,ref,description,ds,rank,kind in candidates:
     yield from emit('C-097',len(ns),f'Let v1 be {description}. Among the regions that touch region {name} only at a vertex, which touches it at the point closest to v1?',rank[0].letter,[f,g]+list(ns),{'target_region':name,'reference_region':g.letter,'reference_vertex_id':ref.num},{'target_boundary_vertex_count':n,'distances':{h.letter:d for h,d in ds.items()},'second_nearest_ratio':ratio,'reference_location':kind,'contact_vertex_ids':{h.letter:v.num for h,v in loc.items()}},feat=None,checks=['Local complexity counts vertex-only neighbor candidates; target boundary corners are structural metadata.','Unique closest; second/first distance ratio at least 1.2; no zero distances.','Reference vertex varies among uniquely described vertices.','The reference vertex must not lie on the boundary of any candidate region.',C097_PREFERENCE])
  if want('C-055'):
   ns=V.all_ns[f];ds={g:math.dist(V.centers[f],V.centers[g]) for g in ns}
   heights=[V.centers[g][1] for g in ns]
   mixed=any(len(set(V.bound[g]) & set(V.bound[f]))==1 for g in V.point_ns[f]) and bool(V.edge_ns[f])
   varied=bool(heights) and max(heights)-min(heights)>=.10*V.m.bounds[1]
   if distinct(ds.values()):yield from emit('C-055',len(ns),f'Let the center of a region be its area centroid. Order the regions that touch region {name}, including at a single point, from closest to farthest from {name}, measuring center to center.',labels(g.letter for g in sorted(ns,key=ds.get)),[f]+list(ns),{'target_region':name},{'center_distances':{g.letter:d for g,d in ds.items()},'mixed_contact_layout_preferred':mixed and varied},checks=['All touching neighbors ranked; no ties. Prefer both edge and single-vertex contacts with neighbor centers at visibly different heights.'])
 # Pairs: counts and neighbor-set comparisons.
 for a,b in itertools.combinations(fs,2):
  counts={g:len(V.cv[g]) for g in (a,b)};total=sum(counts.values())
  for cid,noun in [('C-074','angles'),('C-116','edges')]:
   answer='Yes' if counts[a]==counts[b] else 'No'
   checks=[]
   if not want(cid):continue
   from count_pair_sampling import shared_side_count
   shared=shared_side_count([v.num for v in V.cv[a]],[v.num for v in V.cv[b]])
   if 2*shared>min(counts.values()):continue
   if cid=='C-074':
    if abs(counts[a]-counts[b])>3:continue
    target=getattr(V,'c074_answer_targets',{}).get(total)
    if target is not None and answer!=target:continue
    checks=['For No answers, the two interior-angle counts must differ by 1–3.', 'For full generation, balance Yes/No within each local × global condition where feasible. Odd local totals permit only No; report this limitation.']
   checks.append('At most half of the sides of the smaller polygon are complete sides shared by both regions.')
   yield from emit(cid,total,f'Do regions {a.letter} and {b.letter} have the same number of {noun}?',answer,[a,b],{'regions':[a.letter,b.letter]},{'counts':{g.letter:v for g,v in counts.items()},'complete_shared_sides':shared},checks=checks)
  framecounts={g:sum(frame(v) for v in V.cv[g]) for g in (a,b)}
  c095_answer='Yes' if framecounts[a]==framecounts[b] else 'No'
  if sum(framecounts.values()) and abs(framecounts[a]-framecounts[b])<=2 and getattr(V,'c095_answer_targets',{}).get(sum(framecounts.values()),c095_answer)==c095_answer:yield from emit('C-095',sum(framecounts.values()),f'Do region {a.letter} and region {b.letter} have the same number of vertices on the frame?','Yes' if framecounts[a]==framecounts[b] else 'No',[a,b],{'regions':[a.letter,b.letter]},{'frame_counts':{g.letter:v for g,v in framecounts.items()}},checks=['0-versus-0 excluded; 0-versus-2 is allowed.','For No answers, frame-vertex counts differ by at most two; exclude large gaps such as 4-versus-0.','For full generation, balance Yes/No within each local × global condition where feasible.'])
  for cid,rel in [('C-102',V.point_ns),('C-123',V.edge_ns)]:
   if cid=='C-102' and not (V.all_ns[a]&V.all_ns[b]):continue
   sa=rel[a]-{a,b};sb=rel[b]-{a,b}
   if cid=='C-102' and (not sa or not sb):continue
   phrase='touch only at a single point, sharing no edge' if cid=='C-102' else 'share an edge with'
   if cid=='C-102':
    overlap=len(sa&sb);difference=len(sa^sb);preferred=sa==sb or (overlap>=1 and difference<=2)
    if not preferred and rng.random()>=.1:continue
   from c102_neighbor_set_wording import question as neighbor_set_question
   q=neighbor_set_question(a.letter,b.letter) if cid=='C-102' else f'Ignoring regions {a.letter} and {b.letter} themselves, do they {phrase} exactly the same set of regions?'
   yield from emit(cid,len(sa)+len(sb),q,'Yes' if sa==sb else 'No',[a,b]+list(sa|sb),{'regions':[a.letter,b.letter]},{'neighbor_sets':{a.letter:sorted(g.letter for g in sa),b.letter:sorted(g.letter for g in sb)},'neighbor_set_size_sum':len(sa)+len(sb),**({'neighbor_set_overlap':overlap,'neighbor_set_symmetric_difference':difference,'neighbor_set_comparison_preferred':preferred} if cid=='C-102' else {})},checks=['Local complexity is the sum of both neighbor-set sizes after excluding the targets; a shared neighbor counts once in each set. Equal sets require an even sum, so odd local levels allow only No.','Sets compared after removing the two targets; common general neighbor required for C102.']+(['For No, prefer nonempty sets with at least one shared neighbor and only 1–2 differing members. This is a sampling preference; retain Yes/No quotas and all geometric filters.'] if cid=='C-102' else []))
 # Three-region count rankings: local workload is sum, not number ranked.
 for group in itertools.combinations(fs,3):
  for cid in ['C-072','C-093','C-114']:
   ns={f:len(verts(f,True)) if cid=='C-093' else len(V.cv[f]) for f in group}
   vals={f:sum(frame(v) for v in verts(f,True)) if cid=='C-093' else ns[f] for f in group}
   if len(set(vals.values()))!=3:continue
   noun='vertices lying on the frame' if cid=='C-093' else 'interior angles' if cid=='C-072' else 'edges'
   q=f'Order regions {labels(f.letter for f in group)} from fewest to most {noun}.'
   yield from emit(cid,sum(vals.values()) if cid=='C-093' else sum(ns.values()),q,labels(f.letter for f in sorted(group,key=vals.get)),group,{'regions':[f.letter for f in group]},{'examined_vertices_or_edges':{f.letter:n for f,n in ns.items()},'answer_counts':{f.letter:v for f,v in vals.items()}},checks=['Three distinct answer counts; local workload sums frame-vertex counts per region.' if cid=='C-093' else 'Three distinct answer counts; workload is total examined, not output count.'])
 # General area, center and candidate-region tasks.
 for cid in ['C-044','C-046','C-016','C-013','C-014','C-048','C-060']:
  if not want(cid):continue
  for k in pvals(cid):
   groups=list(choose(fs,k,60))
   if cid=='C-013' and getattr(V,'c013_proposals',None):groups=[g for g,ref in V.c013_proposals if len(g)==k]
   if cid=='C-060':
    from c060_sampling import spread_score,position_candidates,PREFERENCE_TEXT as C060_PREFERENCE
    groups.sort(key=lambda group:spread_score([len(V.all_ns[f]) for f in group]))
    position_targets={}
   for group in groups:
    if cid=='C-060':
     vals={f:len(V.all_ns[f]) for f in group};mean=sum(vals.values())/len(group)
     if list(vals.values()).count(max(vals.values()))!=1:continue
     winner=max(vals,key=vals.get);sampler=getattr(V,'c060_position_sampler',None)
     condition_key=(cid,k,mean,getattr(V,'global_condition','unspecified'))
     if mean not in position_targets:position_targets[mean]=sampler.target(condition_key,rng,int(k)) if sampler is not None else rng.randrange(int(k))
     position=getattr(V,'c060_answer_position_targets',{}).get((k,mean),position_targets[mean])
     group=position_candidates(group,winner,position,rng)
     yield from emit(cid,k,f'Which of regions {labels(f.letter for f in group)} has the most neighbors? Include point contacts.',winner.letter,list(group)+list(set.union(*(V.all_ns[f] for f in group))),{'candidate_regions':[f.letter for f in group]},{'neighbor_counts':{f.letter:vals[f] for f in group},'neighbor_count_range':max(vals.values())-min(vals.values()),'winner_runner_up_gap':sorted(vals.values(),reverse=True)[0]-sorted(vals.values(),reverse=True)[1],'answer_position':position},feat=mean,checks=['Unique maximum; feature level is mean neighbor count.',C060_PREFERENCE]);continue
    if cid in ['C-013','C-048']:
     refs=[g for g in fs if g not in group]
     if cid=='C-013':
      if getattr(V,'c013_proposals',None):refs=[r for g,r in V.c013_proposals if set(g)==set(group)]
      for ref in refs[:2]:
       ds={f:math.dist(V.centers[ref],V.centers[f]) for f in group}
       order=c013_candidate_order(V.seed,ref.letter,(f.letter for f in group))
       if distinct(ds.values()):yield from emit(cid,k,f'Let the center of a region be its area centroid. Order regions {labels(order)} from closest to farthest from region {ref.letter}, measuring center to center.',labels(f.letter for f in sorted(group,key=ds.get)),list(group)+[ref],{'reference_region':ref.letter,'candidate_regions':order},{'distances':{f.letter:d for f,d in ds.items()}})
     else:
      refs=reference_vertices()
      locations=c048_locations[k]
      pools=[[r for r in refs if ('interior' if insideframe(r[1]) else 'frame')==location] for location in locations]
      pairs=list(itertools.product(*pools));rng.shuffle(pairs)
      for (ra,va,da),(rb,vb,db) in pairs[:140]:
       if va is vb:continue
       ds={f:[math.dist(V.centers[f],xy(va)),math.dist(V.centers[f],xy(vb))] for f in group}
       if any(min(a,b)<=EPS or max(a,b)/min(a,b)<MIN_REFERENCE_DISTANCE_RATIO for a,b in ds.values()):continue
       qualifying=sum(a<b for a,b in ds.values())
       if not 0<qualifying<len(group):continue
       answer_target=getattr(V,'c048_answer_targets',{}).get(k)
       if answer_target is not None and qualifying!=answer_target:continue
       yield from emit(cid,k,f'Let v1 be {da}. Let v2 be {db}. Let the center be the area centroid. Of regions {labels(f.letter for f in group)}, how many have their center closer to v1 than to v2?',qualifying,list(group)+[ra,rb],{'reference_regions':[ra.letter,rb.letter],'reference_vertex_ids':[va.num,vb.num],'reference_locations':list(locations),'candidate_regions':[f.letter for f in group]},{'distances':{f.letter:d for f,d in ds.items()},'distance_ratios':{f.letter:max(a,b)/min(a,b) for f,(a,b) in ds.items()}},checks=['For every candidate region, farther centroid-to-vertex distance / nearer distance ≥ 1.2; both distances are positive.','At least one candidate region is closer to each reference vertex; exclude answers of zero or the total candidate count.','Sample interior/frame location categories before distance filtering; sample eligible vertices uniformly within each category.']);break
     continue
    if cid=='C-014':
     pts=[V.centers[f] for f in group];cx=sum(p[0] for p in pts)/len(pts);cy=sum(p[1] for p in pts)/len(pts);group=sorted(group,key=lambda f:math.atan2(V.centers[f][1]-cy,V.centers[f][0]-cx));pts=[V.centers[f] for f in group]
     if not distinct([math.atan2(p[1]-cy,p[0]-cx) for p in pts]) or poly_area(pts)<.005:continue
     if V.seed%2:group=group[::-1]
     start_index=rng.randrange(len(group));group=group[start_index:]+group[:start_index]
     yield from emit(cid,k,f'Let the center be the area centroid. Following the cycle '+ ' → '.join('center of '+f.letter for f in list(group)+[group[0]])+', is the direction clockwise or counterclockwise?','Clockwise' if V.seed%2 else 'Counterclockwise',group,{'cycle_regions':[f.letter for f in group]},{'centers':[V.centers[f] for f in group]},checks=['Simple nondegenerate cycle; orientation checked by signed area.']);continue
    vals={f:V.centers[f][0] if cid=='C-016' else V.areas[f] for f in group}
    if not distinct(vals.values()):continue
    ordered=sorted(group,key=vals.get);q=f'Order regions {labels(f.letter for f in group)} '+('from left to right by their centers.' if cid=='C-016' else 'from smallest to largest by area.')
    if cid=='C-016':q='Let the center of a region be its area centroid. '+q
    if cid=='C-046':q=f'Which of regions {labels(f.letter for f in group)} has the largest area?'
    yield from emit(cid,k,q,ordered[-1].letter if cid=='C-046' else labels(f.letter for f in ordered),group,{'candidate_regions':[f.letter for f in group]},{'values':{f.letter:v for f,v in vals.items()}},checks=['No ties.'])
 # Vertex-distance, position and simple-cycle tasks.
 for cid in ['C-027','C-030','C-032','C-028']:
  if not want(cid):continue
  for k in pvals(cid):
   for group in choose([v for v in described if insideframe(v)] if cid=='C-032' else described[:22],k,100):
    decl=pointsdecl(group)
    owners=[f for f in fs if any(v in V.cv[f] for v in group)]
    if cid=='C-027':
     for rf,ref,description in reference_vertices():
      if ref in group:continue
      ds=[math.dist(xy(ref),xy(v)) for v in group];sd=sorted(ds)
      if min(ds)<.08*math.sqrt(2) or any(b/a<MIN_REFERENCE_DISTANCE_RATIO for a,b in zip(sd,sd[1:])):continue
      yield from emit(cid,k,f'Order v2 through v{len(group)+1} from closest to farthest from v1. Let v1 be {description}. '+pointsdecl(group,start=2),labels(f'v{i+2}' for i in sorted(range(len(group)),key=lambda i:ds[i])),owners+[rf],{'vertex_ids':[v.num for v in group],'reference_region':rf.letter,'reference_vertex_id':ref.num},{'distances':ds},checks=['Adjacent distance ratio >=1.2; each distance >=8% of diagonal; unique vertex descriptions.']);break
    elif cid=='C-030':
     group=list(group);rng.shuffle(group);decl=pointsdecl(group)
     xs=[v.p.x for v in group]
     if not distinct(xs,.05-EPS):continue
     yield from emit(cid,k,decl+' Order '+labels(f'v{i+1}' for i in range(len(group)))+' from left to right.',labels(f'v{i+1}' for i in sorted(range(len(group)),key=lambda i:xs[i])),owners,{'vertex_ids':[v.num for v in group]},{'x_coordinates':xs},checks=['Adjacent horizontal positions separated by at least 5% of width.'])
    elif cid=='C-032':
     ys=[v.p.y for v in group]
     if any(frame(v) for v in group) or sorted(ys)[-1]-sorted(ys)[-2]<.05-EPS:continue
     yield from emit(cid,k,decl+(' Which of these two vertices is higher in the diagram?' if len(group)==2 else ' Which of these vertices is highest in the diagram?'),f'v{max(range(len(group)),key=lambda i:ys[i])+1}',owners,{'vertex_ids':[v.num for v in group]},{'y_coordinates':ys},checks=['Highest and second-highest candidates differ by at least 5% of diagram height; no pairwise spacing requirement for the remaining candidates. All candidates are interior. Prefer a winning height gap no greater than 25% of diagram height.'])
    else:
     cx=sum(v.p.x for v in group)/len(group);cy=sum(v.p.y for v in group)/len(group);group=sorted(group,key=lambda v:math.atan2(v.p.y-cy,v.p.x-cx));pts=[xy(v) for v in group]
     if poly_area(pts)<.005 or not distinct([math.atan2(v.p.y-cy,v.p.x-cx) for v in group]):continue
     from centroid_cycle_quality import assess as assess_vertex_cycle
     if not assess_vertex_cycle(pts)['cycle_turn_acceptable']:continue
     if V.seed%2:group=group[::-1]
     offset=rng.randrange(len(group));group=group[offset:]+group[:offset]
     yield from emit(cid,k,pointsdecl(group)+' Following the cycle '+' → '.join([f'v{i+1}' for i in range(len(group))]+['v1'])+', is the direction clockwise or counterclockwise?','Clockwise' if V.seed%2 else 'Counterclockwise',owners,{'vertex_ids':[v.num for v in group]},{'points':[xy(v) for v in group]},checks=['Simple nondegenerate cycle; all vertex descriptions uniquely identify real vertices.'])
 # Two-reference tests of vertices/edges.
 for cid in ['C-090','C-111']:
  if not want(cid):continue
  for f in fs:
   count=len(V.cv[f])
   if count not in pvals(cid):continue
   refs=reference_vertices(exclude=(f,))
   if cid=='C-090':rng.shuffle(refs)
   for (ra,a,da),(rb,b,db) in itertools.islice(itertools.permutations(refs,2),120):
    if a is b:continue
    ds=[[math.dist(xy(v),xy(a)),math.dist(xy(v),xy(b))] for v in V.cv[f]] if cid=='C-090' else [[point_segment(xy(a),xy(e['a']),xy(e['b'])),point_segment(xy(b),xy(e['a']),xy(e['b']))] for e in V.edges[f]]
    if any(min(d)<EPS or max(d)/min(d)<MIN_REFERENCE_DISTANCE_RATIO for d in ds):continue
    answer=sum(u<v for u,v in ds)
    if cid=='C-090':
     if not 0<answer<count:continue
     target=getattr(V,'c090_answer_targets',{}).get(count)
     if target is not None and answer!=target:continue
    if cid=='C-111':
     if not 0<answer<count:continue
     target=getattr(V,'c111_answer_targets',{}).get(count)
     if target is not None and answer!=target:continue
    noun='vertices' if cid=='C-090' else 'edges';extra='' if cid=='C-090' else ', measuring to the nearest point on each edge'
    q=f'Let v1 be {da}. Let v2 be {db}. How many {noun} of region {f.letter} are closer to v1 than to v2{extra}?'
    yield from emit(cid,count,q,answer,[f,ra,rb],{'target_region':f.letter,'reference_regions':[ra.letter,rb.letter],'reference_vertex_ids':[a.num,b.num]},{'distances':ds},checks=['For every candidate, farther distance / nearer distance must be at least 1.2; both distances must be positive.']+(['At least one candidate vertex is closer to each reference; exclude zero and all-vertex answers.','For full datasets, balance answers 1 through n−1 within each local × global condition; the preview is not a balanced dataset.'] if cid=='C-090' else ['At least one candidate edge is closer to each reference; exclude zero and all-edge answers.','For full generation, balance feasible counts 1 through n−1 within each local × global condition.']));break
 # Edge ranking, above comparison, and per-edge vertex-distance order.
 for cid in ['C-037','C-109','C-039','C-036','C-034','C-107']:
  if not want(cid):continue
  for k in pvals(cid):
   if cid=='C-036':
    eligible=[]
    target_crossings=getattr(V,'c036_crossed_region_count',None)
    for edge in ep:
     _,e,_=edge;crossed_line=V.line(xy(e['a']),xy(e['b']))[0]
     if target_crossings is not None and len(set(crossed_line))!=target_crossings:continue
     if area_quality(xy(e['a']),xy(e['b']),crossed_line)['acceptable']:eligible.append(edge)
    pools=[eligible]
   elif cid=='C-109':
    edge_graph={'vertices':[dict(id=v.num,x=v.p.x,y=v.p.y) for v in V.m.vertices],
                'regions':[dict(label=f.letter,vertex_ids=[v.num for v in V.bound[f]],corner_vertex_ids=[v.num for v in V.cv[f]]) for f in fs]}
    pools=[longest_edge_pool(f) for f in fs]
   else:pools=[edgepool(f,prefer_owner=True) for f in fs] if cid=='C-107' else [ep[:22]]
   for pool in pools:
    groups=choose(pool,k,60)
    if cid=='C-107' and pool:
     region=pool[0][0]
     if V.areas[region]>.5 and rng.random()>.1:continue
     edges=V.edges[region];available={frozenset((e['a'].num,e['b'].num)):(f,e,t) for f,e,t in pool if ' between ' not in t};runs=[]
     if len(edges)>=k:
      for start_index in range(len(edges)):
       run=[edges[(start_index-j)%len(edges)] for j in range(k)];keys=[frozenset((e['a'].num,e['b'].num)) for e in run]
       if all(key in available for key in keys):runs.append([available[key] for key in keys])
     rng.shuffle(runs);groups=runs
    for group in groups:
     if cid=='C-109':
      owner=group[0][0]
      order={id(edge):i for i,edge in enumerate(reversed(V.edges[owner]))}
      group=sorted(group,key=lambda item:order[id(item[1])])
      start=rng.randrange(len(group))
      group=group[start:]+group[:start]
     if cid=='C-037':group=list(group);rng.shuffle(group)
     decl=edgedecl(group);owners=[x[0] for x in group];lens=[x[1]['length'] for x in group]
     if cid in ['C-037','C-107','C-109']:
      if not distinct(lens):continue
      q=decl+(' Which edge is longest?' if cid=='C-109' else ' Order '+labels(f'e{i+1}' for i in range(len(group)))+' from shortest to longest by edge length.')
      ans=f'e{max(range(len(group)),key=lambda i:lens[i])+1}' if cid=='C-109' else labels(f'e{i+1}' for i in sorted(range(len(group)),key=lambda i:lens[i]))
      yield from emit(cid,k,q,ans,owners,{'edges':[[e['a'].num,e['b'].num] for f,e,t in group]},{'lengths':lens},checks=['Unique edge descriptions; no ties.']+(['Selected geometric edges are consecutive on one region boundary and numbered clockwise; no skipped edges between e1 and the last label.'] if cid=='C-107' else []))
     elif cid=='C-039':
      ref=group[0][1];top=max(ref['a'].p.y,ref['b'].p.y);bottom=min(ref['a'].p.y,ref['b'].p.y)
      if any(abs(min(e['a'].p.y,e['b'].p.y)-top)<EPS for f,e,t in group[1:]):continue
      # Conservative non-overlapping vertical ranges avoid undefined slanted-edge comparisons.
      if top>=V.m.bounds[1]-EPS and bottom>=V.m.bounds[1]-EPS:continue
      if any(not (min(e['a'].p.y,e['b'].p.y)-top>=.05*V.m.bounds[1]-EPS or bottom-max(e['a'].p.y,e['b'].p.y)>=.05*V.m.bounds[1]-EPS) for f,e,t in group[1:]):continue
      good=[f'e{i+1}' for i,(f,e,t) in enumerate(group) if i and min(e['a'].p.y,e['b'].p.y)>top+EPS]
      question=decl+(' Does e2 lie entirely above e1?' if k==2 else ' Which of '+labels(f'e{i+1}' for i in range(1,len(group)))+' lie entirely above e1? Enter “None” if there are none.')
      answer=('Yes' if good else 'No') if k==2 else labels(good)
      yield from emit(cid,k,question,answer,owners,{'edges':[[e['a'].num,e['b'].num] for f,e,t in group]},{'vertical_ranges':[[min(e['a'].p.y,e['b'].p.y),max(e['a'].p.y,e['b'].p.y)] for f,e,t in group]},checks=['Compared vertical ranges are disjoint with at least 5% diagram-height clearance. Exclude a reference edge on the top frame.'])
     elif cid=='C-036':
      duplicate=False
      for i,(_,edge,_) in enumerate(group):
       a,b=xy(edge['a']),xy(edge['b'])
       for _,other,_ in group[:i]:
        if all(abs(cross(sub(b,a),sub(xy(other[end]),a)))<1e-9 for end in ('a','b')):duplicate=True
      if duplicate:continue
      crossed=[V.line(xy(e['a']),xy(e['b']))[0] for f,e,t in group];counts=[len(set(s)) for s in crossed]
      if max(counts)-min(counts)>1 or any(len(s)!=len(set(s)) for s in crossed):continue
      quality=[area_quality(xy(e['a']),xy(e['b']),crossed[i]) for i,(f,e,t) in enumerate(group)]
      if not all(q['acceptable'] for q in quality):continue
      from c036_combined_regions import question_tail as combined_question,answer as combined_answer,POLICY as C036_COMBINED_POLICY
      a=combined_answer([[f.letter for f in seq] for seq in crossed])
      yield from emit(cid,k,decl+' Extend each edge in both directions to form lines L1, L2, … . '+combined_question(k),a,owners+list(set.union(*(set(s) for s in crossed))),{'edges':[[e['a'].num,e['b'].num] for f,e,t in group]},{'crossed_regions':[[f.letter for f in s] for s in crossed],'line_crossing_quality':quality},checks=[C036_COMBINED_POLICY,'The line must pass through each counted region’s interior and must not enter the same region more than once.',AREA_CLARITY_TEXT])
     else:
      for vs in choose(described[:14],3,15):
       ds=[[point_segment(xy(v),xy(e['a']),xy(e['b'])) for v in vs] for f,e,t in group]
       if not all(distinct(x) for x in ds):continue
       answer='; '.join(f'e{i+1}: '+labels(f'v{j+1}' for j in sorted(range(3),key=lambda j:row[j])) for i,row in enumerate(ds))
       if k==1:answer=answer.split(': ',1)[1]
       yield from emit(cid,k,decl+' '+pointsdecl(vs)+' For each edge, order v1, v2 and v3 from closest to farthest, measuring to the nearest point on that edge.',answer,owners+[f for f in fs if any(v in V.cv[f] for v in vs)],{'edges':[[e['a'].num,e['b'].num] for f,e,t in group],'vertex_ids':[v.num for v in vs]},{'distances':ds},checks=['Finite-edge distance, not distance to infinite supporting line; no ties.']);break
 # C058: filter touching regions, then order their centroid heights.
 if want('C-058'):
  from c058_centroid_order import assess as assess_centroid_order,POLICY as C058_POLICY
  for f in fs:
   neighbors=list(V.all_ns[f]);count=len(neighbors)
   if count not in pvals('C-058') or len(neighbors)>=len(fs)-1:continue
   quality=assess_centroid_order([g.letter for g in neighbors],{g.letter:V.centers[g] for g in neighbors},{g.letter:V.points[g] for g in neighbors},V.m.bounds[1])
   if not quality['centroid_height_acceptable']:continue
   if not quality['centroid_height_preferred'] and rng.random()>=.2:continue
   if not quality['layout_preferred'] and rng.random()>=.2:continue
   if not quality['answer_order_preferred'] and rng.random()>=.2:continue
   yield from emit('C-058',count,f'Let the center of a region be its area centroid. Order the regions that touch region {f.letter}, including at a single point, from top to bottom by their centers.',labels(quality['centroid_order']),[f]+neighbors,{'target_region':f.letter,'candidate_regions':[g.letter for g in neighbors]},{'centroids':{g.letter:V.centers[g] for g in neighbors},'nonneighbors':sorted(g.letter for g in fs if g is not f and g not in neighbors),'local_complexity_measure':'ordered_touching_neighbors',**quality},checks=[C058_POLICY])
 # Native straight-line intersections, traversal and edge-neighbor midpoints.
 for f,e,text in ep:
  a,b=xy(e['a']),xy(e['b']);seq,intervals=V.line(a,b);crossed=set(seq);n=len(V.cv[f]);line=f'Let e1 be {text}. Extend e1 in both directions to form straight line L1. '
  if want('C-050') and insideframe(e['a']) and insideframe(e['b']) and len(seq)==len(crossed):
   from line_crossing_quality import assess_line_polygon,assess_extra_contacts,DEFAULT_MIN_SMALLER_AREA_FRACTION
   before=[g.letter for l,r,g in intervals if min(r,0)-l>EPS]
   after=[g.letter for l,r,g in intervals if r-max(l,1)>EPS]
   quality={g.letter:assess_line_polygon(V.points[g],a,b) for g in crossed}
   diagram_area=sum(V.areas.values())
   for name,q in quality.items():
    fraction=q['smaller_area_fraction']
    q['smaller_area_fraction_of_diagram']=None if fraction is None else fraction*V.areas[V.by[name]]/diagram_area
   extra_contacts=assess_extra_contacts({v.num:xy(v) for v in V.m.vertices},[(arc.tail.num,arc.head.num) for arc in V.m.edges],[e['a'].num,e['b'].num])
   # Reuse the area safeguard, not the helper's stricter overlap rejection:
   # the source edge necessarily overlaps its constituent region boundaries.
   if before and after and extra_contacts['acceptable'] and all(q['smaller_area_fraction'] is not None and q['smaller_area_fraction']+1e-12>=DEFAULT_MIN_SMALLER_AREA_FRACTION for q in quality.values()):
    yield from emit('C-050',len(crossed),line+'How many distinct regions’ interiors does L1 pass through? Boundary-only contact does not count.',len(crossed),[f]+list(crossed),{'source_edge':[e['a'].num,e['b'].num]},{'crossed_regions':[g.letter for g in seq],'regions_beyond_first_endpoint':before,'regions_beyond_second_endpoint':after,'crossing_quality':quality,'extra_contacts':extra_contacts,'minimum_smaller_area_fraction':DEFAULT_MIN_SMALLER_AREA_FRACTION},checks=['The line must pass through each counted region’s interior and must not enter the same region more than once.','Both source-edge endpoints must be inside the frame; each outward extension must pass through at least one region interior before reaching the frame.','Beyond the original edge, L1 must not overlap another boundary or pass exactly through another vertex.','The smaller piece cut from each counted region must be at least 5% of that region’s area.'])
  shared_quality=area_quality(a,b,crossed) if set(need)&{'C-057','C-099','C-113','C-120'} else None
  if want('C-113') and len(crossed)==3 and shared_quality['acceptable']:
   counts={g:len(V.cv[g]) for g in crossed}
   if list(counts.values()).count(max(counts.values()))==1:yield from emit('C-113',sum(counts.values()),line+'Among regions whose interiors L1 passes through, which has the greatest number of edges? Boundary-only contact does not count.',max(counts,key=counts.get).letter,[f]+list(crossed),{'source_edge':[e['a'].num,e['b'].num]},{'edge_counts':{g.letter:c for g,c in counts.items()},'line_crossing_quality':shared_quality},checks=['Exactly three distinct crossed regions; unique maximum.',AREA_CLARITY_TEXT])
  for cid,ns,p,feat in [('C-057',V.all_ns[f],len(crossed),len(V.all_ns[f])),('C-099',V.point_ns[f],len(crossed),len(V.point_ns[f])),('C-120',V.edge_ns[f],len(crossed),len(V.edge_ns[f]))]:
   if not want(cid) or not shared_quality['acceptable']:continue
   if cid=='C-099' and (len(crossed)<2 or not ns):continue
   extension_evidence={};extension_checks=[]
   if cid in {'C-057','C-099'}:
    before=[g.letter for l,r,g in intervals if min(r,0)-l>EPS];after=[g.letter for l,r,g in intervals if r-max(l,1)>EPS]
    if not (insideframe(e['a']) and insideframe(e['b']) and before and after):continue
    extension_evidence={'regions_beyond_first_endpoint':before,'regions_beyond_second_endpoint':after}
    extension_checks=['Both source-edge endpoints must be inside the frame; each outward extension must pass through at least one region interior before reaching the frame.']
   if cid=='C-099':
    count_target=c099_count_targets.get((p,feat))
    if count_target is not None and len(crossed&ns)!=count_target:continue
    extension_evidence.update(answer_count=len(crossed&ns),answer_count_target=count_target)
    extension_checks.append(C099_COUNT_POLICY)
   category=intersection_category(ns,crossed&ns)
   desired=intersection_targets.get((cid,p,feat))
   if desired is not None and category!=desired:continue
   extension_evidence['answer_category']=category
   extension_evidence['answer_category_target']=desired
   extension_checks.append(PREFERENCE_TEXT)
   phrase='touch '+f.letter+(' only at a vertex, sharing no edge,' if cid=='C-099' else ', including at a single point,') if cid!='C-120' else 'share an edge with '+f.letter
   yield from emit(cid,p,line+f'Which of the regions that {phrase} does L1 pass through? Count interiors only. Enter “None” if there are none.',nslabel(crossed&ns),[f]+list(crossed|ns),{'target_region':f.letter,'source_edge':[e['a'].num,e['b'].num]},{'crossed_regions':sorted(g.letter for g in crossed),'candidate_neighbors':sorted(g.letter for g in ns),'line_crossing_quality':shared_quality,**extension_evidence},feat,checks=extension_checks+['Only regions whose interiors the line passes through can be included; an empty answer is allowed.',AREA_CLARITY_TEXT])
  if want('C-092') and insideframe(e['a']) and insideframe(e['b']):
   from line_crossing_quality import assess_extra_contacts
   contacts=assess_extra_contacts({v.num:xy(v) for v in V.m.vertices},[(arc.tail.num,arc.head.num) for arc in V.m.edges],[e['a'].num,e['b'].num],allow_vertex_hits=True)
   if not contacts['acceptable']:continue
   diagonal=math.hypot(*V.m.bounds);line_length=math.dist(a,b)
   line_distances={v:abs(cross(sub(b,a),sub(xy(v),a)))/line_length for v in described}
   all_hits={v.num for v in V.m.vertices if v.num not in (e['a'].num,e['b'].num) and abs(cross(sub(b,a),sub(xy(v),a)))/line_length<=1e-9}
   on=[v for v in described if v.num in all_hits and point_segment(xy(v),a,b)>EPS]
   if len(on)!=len(all_hits) or len(on)>3:continue
   off=[v for v in described if v.num not in all_hits and line_distances[v]>=.03*diagonal-EPS]
   for k in pvals('C-092'):
    requested=getattr(V,'c092_answer_targets',{}).get(k)
    if requested is not None and requested!=len(on):continue
    for distractors in choose(off,k-len(on),8):
     vs=list(on)+list(distractors)
     rng.shuffle(vs)
     if len({v.num for v in vs})!=k or any(math.dist(xy(u),xy(v))<EPS for u,v in itertools.combinations(vs,2)):continue
     if all(all(abs(t)<EPS or abs(t-1)<EPS for t in xy(v)) for v in vs):continue
     if not all_hits.issubset(v.num for v in vs):continue
     hits=[v.num in all_hits for v in vs]
     target=getattr(V,'c092_answer_targets',{}).get(k)
     if target is not None and sum(hits)!=target:continue
     yield from emit('C-092',k,line+pointsdecl(vs)+' How many of these vertices lie exactly on L1?',sum(hits),[f]+[g for g in fs if any(v in V.cv[g] for v in vs)],{'source_edge':[e['a'].num,e['b'].num],'candidate_vertex_ids':[v.num for v in vs]},{'on_line':hits,'extension_contacts':contacts,'candidate_line_distances':[line_distances[v] for v in vs],'minimum_offline_distance':.03*diagonal},checks=['All vertices on the original source segment, including endpoints and intermediate boundary junctions, are excluded from candidates. Exact collinearity checked with 1e-9 cross-product tolerance.','Both source-edge endpoints must be strictly inside the frame so both extensions continue within the diagram. Zero remains a valid answer.','Outside the original source edge, L1 must not overlap any boundary segment. Passing through an isolated vertex is allowed.','Candidate vertices must be distinct in both vertex identity and coordinates, and must not all be frame corners.','Each candidate not on L1 must be at least 3% of the diagram diagonal away from L1, measured perpendicularly.'])
 # Shared-edge midpoint and candidate filtering/ranking.
 for f in fs:
  shared=[(g,[e for e in V.edges[f] if e['meets']=={g}]) for g in V.edge_ns[f]]
  if shared and all(len(es)==1 for g,es in shared):
   from c118_reference_sampling import preference as c118_preference,POLICY as C118_REFERENCE_POLICY,MAX_MIDPOINT_DISTANCE_RATIO
   candidates=[]
   for rf,ref,description in reference_vertices(exclude=(f,)):
    ds={g:math.dist(xy(ref),es[0]['midpoint']) for g,es in shared}
    if len(ds)<2 or not distinct(ds.values()):continue
    ranked=sorted(ds.values())
    if ranked[0]<=EPS:continue
    ratio=ranked[1]/ranked[0]
    on_candidate=any(point_segment(xy(ref),xy(a),xy(b))<=EPS for g in ds for a,b in zip(V.bound[g],V.bound[g][1:]+V.bound[g][:1]))
    candidates.append((c118_preference(on_candidate,ratio),rf,ref,description,ds,on_candidate,ratio))
   candidates.sort(key=lambda c:c[0])
   for score,rf,ref,description,ds,on_candidate,ratio in candidates:
    desired=getattr(V,'c118_reference_locations',{}).get(len(shared))
    if desired is not None and ('interior' if insideframe(ref) else 'frame')!=desired:continue
    if getattr(V,'c118_prefer_off_boundary_only',False) and on_candidate:continue
    if ratio>getattr(V,'c118_preview_max_ratio',float('inf')):continue
    if on_candidate and rng.random()>=.2:continue
    if ratio>MAX_MIDPOINT_DISTANCE_RATIO+1e-9:continue
    for corner in ('top left','top right','bottom left','bottom right'):
     if description==f'the vertex at the {corner} of the overall diagram':description='the '+corner.replace(' ','-')+' corner of the frame'
    yield from emit('C-118',len(shared),f'Let v1 be {description}. Ignore frame edges. Consider each edge of region {f.letter} that borders a single neighbor along its entire length. Which neighbor shares the edge whose midpoint is closest to v1?',min(ds,key=ds.get).letter,[f,rf]+list(ds),{'target_region':f.letter,'reference_region':rf.letter,'reference_vertex_id':ref.num},{'compared_shared_edge_count':len(shared),'target_boundary_edge_count':len(V.cv[f]),'midpoint_distances':{g.letter:d for g,d in ds.items()},'reference_on_candidate_boundary':on_candidate,'second_nearest_ratio':ratio,'reference_location':'interior' if insideframe(ref) else 'frame'},checks=['One shared geometric edge per neighbor; unique closest midpoint.',C118_REFERENCE_POLICY])
  if want('C-121'):
   group=list(V.edge_ns[f]);k=len(group)
   if k not in pvals('C-121'):continue
   from c121_shared_boundary import neighbor_lengths
   vals=neighbor_lengths(f)
   if vals is None or len(vals)<2 or not distinct(vals.values()):continue
   ordered_lengths=sorted(vals.values());preferred=all(b/a>=1.4 for a,b in zip(ordered_lengths,ordered_lengths[1:]))
   if not preferred and rng.random()>=.2:continue
   yield from emit('C-121',k,f'Order the labeled regions that share an edge with region {f.letter} from shortest to longest shared edge.',labels(g.letter for g in sorted(vals,key=vals.get)),[f]+group,{'target_region':f.letter,'candidate_regions':[g.letter for g in group],'edge_neighbors':[g.letter for g in group]},{'shared_lengths':{g.letter:l for g,l in vals.items()},'shared_length_ratios_preferred':preferred},feat=None,checks=['All edge-neighbors ranked; no candidate list. Exactly one shared geometric edge per pair; no ties. Prefer adjacent length ratios >=1.4, retaining hard minimum >=1.2.'])
 # Interior junction angle ordering and angle direction/size tasks.
 anglepool=[]
 for f in fs:
  for v in V.cv[f]:
   desc=ids.vertex(v,f,no_angle=True)
   if desc:anglepool.append((f,v,f'the interior angle of region {f.letter} at {desc}'))
 from c079_layout_sampling import regularity_score, PREFERENCE_TEXT as C079_LAYOUT_PREFERENCE
 junctions=list(V.m.vertices)
 if want('C-079'):junctions.sort(key=lambda v:regularity_score(xy(v),[xy(arc.head) for arc in v.outarcs]))
 for v in junctions:
  incident=[f for f in fs if v in V.cv[f]]
  if not insideframe(v) or len(incident)<3 or any(v in V.bound[f] and v not in V.cv[f] for f in fs):continue
  if not want('C-079'):continue
  ordered=sorted(incident,key=lambda f:sector_angle(f,v),reverse=True)
  from c079_layout_sampling import vertex_locator
  if rotation_graph is None:
   rotation_graph={'bounds':list(V.m.bounds),'vertices':[{'id':w.num,'x':w.p.x,'y':w.p.y} for w in V.m.vertices],'regions':[{'label':f.letter,'vertex_ids':[w.num for w in V.bound[f]]} for f in fs]}
  text=vertex_locator(rotation_graph,v.num,[f.letter for f in ordered])
  if not text:continue
  yield from emit('C-079',len(incident),f'Let v1 be {text}. Going clockwise around v1, starting with region {ordered[0].letter}’s angle, list the regions that have an interior angle at v1, in order.',labels(f.letter for f in ordered),incident,{'vertex_id':v.num},{'clockwise_regions':[f.letter for f in ordered]},checks=['Interior junction; every incident labeled region must have a genuine corner here. Reject any straight 180-degree incident boundary.',C079_LAYOUT_PREFERENCE])
 from c081_sampling import PREFERENCE_TEXT as C081_PREFERENCE
 comparisons=[]
 c081_targets=dict(getattr(V,'c081_sampling_targets',{}))
 c081_sampler=getattr(V,'c081_comparison_sampler',None)
 if c081_sampler is not None:
  allowed=[((a,b),winner) for a in ('frame','interior') for b in ('frame','interior') for winner in ('v1','v2')]
  for p in pvals('C-081'):
   if p not in c081_targets:c081_targets[p]=c081_sampler.target(('C-081',p,None,getattr(V,'global_condition','unspecified')),rng,allowed)
 c081_references=[]
 if want('C-081'):
  for v in allv:
   x,y=xy(v);w,h=V.m.bounds
   corner=abs(x)<EPS or abs(x-w)<EPS
   corner=corner and (abs(y)<EPS or abs(y-h)<EPS)
   if corner:
    horizontal='left' if abs(x)<EPS else 'right';vertical='bottom' if abs(y)<EPS else 'top'
    desc=f'the {vertical} {horizontal} corner of the frame'
   else:desc=ids.vertex(v,no_angle=True)
   if not desc:continue
   owner=next(f for f in fs if v in V.cv[f]);c081_references.append((owner,v,desc))
 for (a,va,description_a),(b,vb,description_b) in itertools.permutations(c081_references,2):
  if va is vb:continue
  counts=[sum(va in V.cv[f] for f in fs),sum(vb in V.cv[f] for f in fs)]
  if counts[0]==counts[1]:continue
  winner='v1' if counts[0]>counts[1] else 'v2';locations=tuple('interior' if insideframe(v) else 'frame' for v in [va,vb])
  desired=c081_targets.get(sum(counts))
  if desired is not None:
   pair,answer=desired
   if pair is not None and tuple(pair)!=locations:continue
   if answer is not None and answer!=winner:continue
  comparisons.append((abs(counts[0]-counts[1]),a,b,va,vb,counts,winner,locations,description_a,description_b))
 comparisons.sort(key=lambda x:x[0])
 for gap,a,b,va,vb,counts,winner,locations,description_a,description_b in comparisons:
  minimum_gap=1 if sum(counts)%2 else 2
  if gap>minimum_gap and rng.random()>=.2**(gap-minimum_gap):continue
  yield from emit('C-081',sum(counts),f'Let v1 be {description_a}. Let v2 be {description_b}. At which point do more labeled regions have an interior angle? Exclude straight 180° points.',winner,[f for f in fs if va in V.cv[f] or vb in V.cv[f]],{'reference_regions':[a.letter,b.letter],'reference_vertex_ids':[va.num,vb.num]},{'incident_angle_counts':counts,'reference_locations':list(locations),'count_gap':gap,'reference_descriptions':[description_a,description_b]},checks=[C081_PREFERENCE,'Reference points may use any uniquely identified vertex, including an explicit frame corner. Extremal-gap checks apply only when the description uses an extremum.'])
 for cid in ['C-065','C-067','C-025']:
  if not want(cid):continue
  pools=[[x for x in anglepool if x[0] is f] for f in fs] if cid in {'C-065','C-067'} else [anglepool]
  for k in pvals(cid):
   for pool in pools:
    groups=choose(pool,k,55)
    if cid=='C-025':
     bins={d:[] for d in range(4)}
     for entry in pool:
      owner,vertex,text=entry;bisector=sector_angle(owner,vertex);gaps=[abs(math.atan2(math.sin(bisector-d),math.cos(bisector-d))) for d in [0,math.pi/2,math.pi,3*math.pi/2]]
      if min(gaps)<=math.radians(15):bins[gaps.index(min(gaps))].append(entry)
     groups=[]
     for d,bucket in bins.items():
      if len(bucket)>=k:groups.extend(choose(bucket,k,16))
      other=[entry for key,b in bins.items() if key!=d for entry in b]
      if len(bucket)>=k-1 and other:
       for prefix in choose(bucket,k-1,12):groups.append(tuple(prefix)+(rng.choice(other),))
     rng.shuffle(groups)
    if cid=='C-065' and getattr(V,'c065_consecutive_required',True) and pool:
     region=pool[0][0];corners=V.cv[region];by_vertex={v.num:(f,v,t) for f,v,t in pool};runs=[]
     if len(corners)>=k:
      for start_index in range(len(corners)):
       signed=sum(a.p.x*b.p.y-b.p.x*a.p.y for a,b in zip(corners,corners[1:]+corners[:1]));direction=-1 if signed>0 else 1
       run=[corners[(start_index+direction*j)%len(corners)] for j in range(k)]
       if all(v.num in by_vertex for v in run):runs.append([by_vertex[v.num] for v in run])
     rng.shuffle(runs);groups=runs
    for group in groups:
     if cid in {'C-065','C-067'}:
      from c065_clockwise_numbering import order as clockwise_angle_order
      group=list(group);region=group[0][0];perm=clockwise_angle_order([v.num for v in V.bound[region]],{v.num:xy(v) for v in V.bound[region]},[v.num for f,v,t in group]);group=[group[i] for i in perm]
     vals=[angle(f,v) for f,v,t in group];decl=' '.join(f'Let a{i+1} be {t}.' for i,(f,v,t) in enumerate(group))
     if cid=='C-025':
      diffs=[[abs(math.atan2(math.sin(sector_angle(f,v)-d),math.cos(sector_angle(f,v)-d))) for d in [0,math.pi/2,math.pi,3*math.pi/2]] for f,v,t in group]
      if any(min(d)>math.radians(15) for d in diffs):continue
      dirs=[d.index(min(d)) for d in diffs];answer='Yes' if len(set(dirs))==1 else 'No';q=decl+' Do all these angles open toward the same direction (up, down, left or right)?'
     else:
      if not distinct(vals):continue
      answer=f'a{max(range(len(vals)),key=lambda i:vals[i])+1}' if cid=='C-067' else labels(f'a{i+1}' for i in sorted(range(len(vals)),key=lambda i:vals[i]));q=decl+(' Which angle is largest?' if cid=='C-067' else ' Order these angles from smallest to largest.')
     yield from emit(cid,k,q,answer,[f for f,v,t in group],{'angles':[{'region':f.letter,'vertex_id':v.num} for f,v,t in group]},dict(angles_degrees=[math.degrees(v) for v in vals],**({'opening_directions':dirs} if cid=='C-025' else {})),checks=['Unique descriptions; distinct sizes for ranking; direction tasks enforce 15-degree bisector tolerance.'])
 # Rays from described points: positive-length interior visits only.
 for f in fs:
  center=V.centers[f];seq,iv=V.line(center,(center[0]+1,center[1]),lo=0,hi=2)
  if seq:
   vals={g:V.areas[g] for g in set(seq)}
   if list(vals.values()).count(max(vals.values()))==1:yield from emit('C-042',len(vals),f'Let c1 be the area centroid of region {f.letter}. Starting at c1, travel straight right to the frame. Among the regions whose interiors you pass through, including {f.letter}, which has the largest area?',max(vals,key=vals.get).letter,list(vals),{'start_region':f.letter,'direction':'right'},{'crossed_regions':[g.letter for g in seq],'areas':{g.letter:a for g,a in vals.items()}},checks=['Unique largest area; path starts at area centroid.'])
  if want('C-049') or want('C-070'):
   references=vertex_options(V,ids,f);rng.shuffle(references)
   for start,description in references:
    if want('C-049'):
     p=xy(start);seq,iv=V.line(p,(p[0]-1,p[1]),lo=0,hi=2)
     for j,stop in enumerate(seq):
      before=seq[:j]
      if not before or stop in before:continue
      repeated_entry=len(before)!=len(set(before))
      if repeated_entry and rng.random()>=.2:continue
      yield from emit('C-049',len(set(before)),f'Let v1 be {description}. Starting at v1, travel straight left until you reach region {stop.letter}. How many distinct regions’ interiors do you pass through, not counting {stop.letter}? Count each region once.',len(set(before)),[f]+list(set(seq[:j+1])),{'start_region':f.letter,'start_vertex_id':start.num,'stop_region':stop.letter,'direction':'left'},{'traversed_regions':[g.letter for g in before],'repeated_entry':repeated_entry},checks=['Prefer paths without repeated entry; repeated visits remain eligible with lower sampling weight. Count each distinct region once and stop at the first encounter with the specified stop region.',VERTEX_REFERENCE_POLICY])
    if want('C-070'):
     for walk_direction in ('Clockwise','Counterclockwise'):
      b=V.bound[f];i=b.index(start);cw=b[i::-1]+b[:i:-1] if walk_direction=='Clockwise' else b[i:]+b[:i]
      for g in fs:
       if g is f:continue
       end=next((j for j,v in enumerate(cw[1:],1) if v in V.cv[f] and v in V.bound[g]),None)
       if end is None:continue
       if {start,cw[end]}=={ex(f,0),ex(f,0,False)}:continue
       middle=[v for v in cw[1:end] if v in V.cv[f]]
       if not any(v in V.cv[f] for v in cw[end+1:]):continue
       yield from emit('C-070',len(middle),f'Let v1 be {description}. Starting at v1, trace the boundary of region {f.letter} {walk_direction.lower()} until you first reach a vertex shared with region {g.letter}. How many interior angles do you pass, excluding the start, end and straight 180° points?',len(middle),[f,g],{'target_region':f.letter,'start_vertex_id':start.num,'stop_region':g.letter,'traversal_direction':walk_direction},{'vertex_path':[v.num for v in cw[:end+1]],'counted_vertex_ids':[v.num for v in middle]},checks=['First shared stop used; endpoints and straight points excluded.','The untraversed boundary must contain at least one additional non-straight angle, so the answer is not the total angle count minus two.',VERTEX_REFERENCE_POLICY])
 # Reference edge versus several vertex-pair distances.
 if want('C-104'):
  pairs=[]
  for a,b in itertools.islice(itertools.combinations(described[:15],2),40):pairs.append((a,b,math.dist(xy(a),xy(b))))
  for k in pvals('C-104'):
   for group in choose(pairs,k,20):
    vs=list(dict.fromkeys(v for a,b,d in group for v in [a,b]));names={v:f'v{i+1}' for i,v in enumerate(vs)};pair_labels=[[names[a],names[b]] for a,b,d in group];decl=pointsdecl(vs)
    if not decl:continue
    for f,e,text in ep[:10]:
     vals=[e['length']]+[x[2] for x in group]
     if list(vals).count(max(vals))!=1:continue
     best=max(range(len(vals)),key=lambda i:vals[i]);answer='e1' if best==0 else f'd{best}'
     ordered=sorted(vals);ratio=ordered[-1]/ordered[-2]
     if ratio>2 and rng.random()>=.2:continue
     distance_labels=[f'd{i+1}' for i in range(len(group))]
     distance_decl=' '.join(f'The distance from {a} to {b} is {label}.' for label,(a,b) in zip(distance_labels,pair_labels))
     comparison='Which is longer, e1 or d1?' if k==1 else f"Which is greatest: e1, {', '.join(distance_labels[:-1])}, or {distance_labels[-1]}?"
     edge_text=re.sub(r'the edge of (?:region )?([A-Z]) that meets region ([A-Z])$',r'the edge shared by regions \1 and \2',text)
     yield from emit('C-104',k,f'{decl}\n\nLet e1 be {edge_text}. {distance_decl} {comparison}',answer,[f]+[g for g in fs if any(v in V.cv[g] for v in vs)],{'source_edge':[e['a'].num,e['b'].num],'vertex_pairs':[[a.num,b.num] for a,b,d in group],'vertex_pair_labels':pair_labels,'distance_labels':distance_labels,'defined_vertex_ids':[v.num for v in vs]},{'candidate_lengths':vals,'largest_runner_up_length_ratio':ratio},checks=['One fixed reference edge; unique largest among edge and pair distances.','Define each distinct vertex once and reuse its label across pairs. Prefer largest/runner-up length ratios 1.2–2.0; larger valid gaps receive lower sampling priority. Balance edge versus vertex-pair winners.'])
 # One-way added lengths. Question says segments: this preview explicitly names added parts.
 if want('C-106'):
  for f in fs:
   es=list(V.edges[f]);rng.shuffle(es)
   for ref in es:
    reference_text=ids.edge(f,ref)
    if not reference_text:continue
    possible=[]
    for owner,e,text in edgepool(f):
     if e is ref:continue
     a,b=xy(e['a']),xy(e['b'])
     if abs(a[0]-b[0])<EPS:continue
     start,end=(a,b) if a[0]<b[0] else (b,a);d=sub(end,start);t=V.ray_to_frame(end,d);length=t*math.hypot(*d)
     if length>EPS:possible.append((e,text,length))
    for k in pvals('C-106'):
     for group in choose(possible,k-1,20):
      vals=[ref['length']]+[x[2] for x in group]
      if not distinct(vals):continue
      from c106_concise_wording import operation
      decl=' '.join(f'Let e{i+2} be {text}.' for i,(e,text,l) in enumerate(group))+' '+operation(len(group))
      winner=max(range(len(vals)),key=lambda i:vals[i]);answer='e1' if winner==0 else f's{winner+1}'
      yield from emit('C-106',k,f'Let e1 be {reference_text}. '+decl+(' Which is longer, e1 or s2?' if k==2 else ' Which is longest: e1, '+', '.join(f's{i+2}' for i in range(k-1))+'?'),answer,[f],{'target_region':f.letter,'reference_edge':[ref['a'].num,ref['b'].num],'extension_edges':[[e['a'].num,e['b'].num] for e,t,l in group]},{'lengths':vals},checks=['Rightward nonvertical extension; each s segment runs from the original edge’s rightmost endpoint to its first frame intersection and excludes the original edge.'])
 # Connected unions: use native merge; reject holes and pinches.
 unions=[]
 uniontypes={'C-017','C-024','C-031','C-038','C-045','C-058','C-059','C-066','C-073','C-080','C-094','C-101','C-108','C-115','C-122'}
 uniontypes.discard('C-058')
 if set(need)&uniontypes:
  union_sizes=[2,3,4] if set(need)&{'C-017','C-024','C-031','C-038','C-059'} else [2]
  if want('C-017'):union_sizes=sorted(set(union_sizes)|set(pvals('C-017')))
  if want('C-059'):union_sizes=sorted(set(union_sizes)|set(pvals('C-059')))
  if want('C-024'):union_sizes=sorted(set(union_sizes)|set(pvals('C-024')))
  if want('C-038'):union_sizes=sorted(set(union_sizes)|set(pvals('C-038')))
  if set(need)=={'C-038'}:union_sizes=pvals('C-038')
  if want('C-031'):union_sizes=sorted(set(union_sizes)|{p+1 for p in pvals('C-031')})
  if set(need)=={'C-059'}:union_sizes=pvals('C-059')
  if set(need)=={'C-017'}:union_sizes=pvals('C-017')
  for size in union_sizes:
   candidates=getattr(V,'c059_union_candidates',None) if set(need)=={'C-059'} else getattr(V,'c038_union_candidates',None) if set(need)=={'C-038'} else None
   for group in ([g for g in candidates if len(g)==size] if candidates is not None else itertools.combinations(fs,size)):
    try:u=mh.merge(*group)
    except ValueError:continue
    u.letter='U';cv=list(dict.fromkeys(u.trueVertices));ub=boundary(u);original=set.union(*(set(V.cv[f]) for f in group));others=[f for f in fs if f not in group];prefix=f'Let U be the union of regions {labels(f.letter for f in group)}. '
    convex=all(angle(u,v)<math.pi+EPS for v in cv)
    yield from emit('C-017',size,prefix+'Is U convex?','Yes' if convex else 'No',group,{'source_regions':[f.letter for f in group]},{'union_vertex_ids':[v.num for v in cv],'angles_degrees':[math.degrees(angle(u,v)) for v in cv]},checks=['Connected simple boundary; native merge rejects holes and pinches.'])
    av=[angle(u,v) for v in cv];order=sorted(range(len(cv)),key=lambda i:av[i],reverse=True)
    if len(order)>1 and av[order[0]]-av[order[1]]>EPS:
     widest=cv[order[0]]
     for extremum,axis,high in [('topmost',1,True),('bottommost',1,False),('leftmost',0,False),('rightmost',0,True)]:
      extreme_order=sorted(cv,key=lambda v:xy(v)[axis],reverse=high);extreme=extreme_order[0];extreme_gap=abs(xy(extreme)[axis]-xy(extreme_order[1])[axis])
      if want('C-024') and extreme_gap>=.03*V.m.bounds[axis]-EPS:
       yield from emit('C-024',size,prefix+f'Is U’s widest interior angle at its {extremum} vertex?','Yes' if widest is extreme else 'No',group,{'source_regions':[f.letter for f in group],'extremum':extremum},{'widest_vertex_id':widest.num,'extremal_vertex_id':extreme.num,'extremal_axis_gap':extreme_gap,'rightmost_gap_preferred':extreme_gap>=.05*V.m.bounds[axis]-EPS,'angle_degrees':math.degrees(av[order[0]]),'angles_degrees':[math.degrees(v) for v in av]},checks=['Unique widest union angle; specified extremal union corner has axis gap at least 3% of diagram width/height, preferring 5%. Balance extremal locator direction jointly with Yes/No within each local × global setting.'])
    # C031 requires an ordered joining chain, not merely connected union.
    if want('C-031'):
     for chain in itertools.islice(itertools.permutations(group),24):
      pools=[]
      for a,b in zip(chain,chain[1:]):
       common=list(set(V.bound[a])&set(V.bound[b]));rng.shuffle(common)
       choices=[(v,ids.meeting(v) or ids.vertex(v,a,no_angle=True)) for v in common]
       pools.append([(v,desc) for v,desc in choices if desc])
      if not all(pools):continue
      for selected in itertools.islice(itertools.product(*pools),24):
       points=[v for v,desc in selected]
       if len(set(points))!=len(points):continue
       decl=' '.join(f'Let v{i+1} be {description}.' for i,(v,description) in enumerate(selected))
       yield from emit('C-031',size-1,decl+' '+prefix+('Is v1 a vertex of U?' if size==2 else 'Which of '+labels(f'v{i+1}' for i in range(size-1))+' are vertices of U? Enter “None” if there are none.'),(('Yes' if points[0] in cv else 'No') if size==2 else labels(f'v{i+1}' for i,v in enumerate(points) if v in cv)),group,{'source_regions':[f.letter for f in chain],'input_vertex_ids':[v.num for v in points]},{'union_corner_ids':[v.num for v in cv],'union_angles_degrees':[math.degrees(angle(u,v)) for v in cv]},checks=['Distinct original meeting points; n tested points use n+1 constituent regions.','Identify points in the original diagram before defining the union. Straight boundary points are not union vertices.',VERTEX_REFERENCE_POLICY])
    edge_ns={g for g in others if any(e.reverse.leftFace is g for e in u.edges)};touch={g for g in others if set(V.bound[g])&set(ub)};point_ns=touch-edge_ns
    for cid in ['C-059']:yield from emit(cid,size,prefix+'Which regions outside U touch U, including at a single point? Enter “None” if there are none.',nslabel(touch),list(group)+list(touch),{'source_regions':[f.letter for f in group]},{'union_edge_count':len(cv),'touching_regions':sorted(g.letter for g in touch)},feat=len(touch),checks=['Point contacts included; constituent regions and Outside excluded.'])
    if want('C-038'):
     # Only unambiguous complete geometric edges; endpoint chaining tests straightness.
     choices=[edgepool(f) for f in group]
     preferred=getattr(V,'c038_selected_edge_ids',None)
     if preferred is not None:choices=[[entry for entry in pool if frozenset((entry[1]['a'].num,entry[1]['b'].num))==preferred[entry[0].letter]] for pool in choices]
     for selected in itertools.islice(itertools.product(*choices),1000):
      es=[e for f,e,t in selected];segments=[(xy(e['a']),xy(e['b'])) for e in es];d=sub(segments[0][1],segments[0][0]);col=all(abs(cross(d,sub(p,segments[0][0])))<EPS for seg in segments for p in seg)
      on_boundary=all(all(v in ub for v in (e['a'],e['b'])) and all(s in u.edges for s in e['segments']) for e in es)
      from c038_edge_chain import assess as assess_edge_chain
      inputs={'source_regions':[f.letter for f in group],'edges':[[e['a'].num,e['b'].num] for e in es]}
      quality=assess_edge_chain(inputs['edges'],{v.num:xy(v) for v in V.m.vertices},on_boundary,V.m.bounds)
      if not quality['distinct_edges'] or not quality['chain_readable']:continue
      answer='Yes' if quality['failed_condition_count']==0 else 'No'
      names=[f'e{i+1}' for i in range(size)];edge_names=' and '.join(names) if size==2 else ', '.join(names[:-1])+', and '+names[-1]
      yield from emit('C-038',size,edgedecl(selected)+' '+prefix+f'In U, do {edge_names} join into a single straight edge?',answer,group,inputs,quality,checks=['Identify referenced vertices or edges in the original diagram before defining any union.','Collinear, contiguous and on final boundary required; internal edges do not survive.'])
    if size!=2:continue
    unions.append((group,u))
    for cid,noun in [('C-073','angles'),('C-115','edges')]:yield from emit(cid,len(cv),prefix+f'How many {noun} does U have?',len(cv),group,{'source_regions':[f.letter for f in group]},{'union_corner_ids':[v.num for v in cv]},checks=['Straight continuation points excluded.'])
    originalj=set.union(*(set(verts(f,True)) for f in group));surv=unionverts(u,set(group),True);lost=originalj-surv
    if getattr(V,'c094_answer_targets',{}).get(len(originalj),len(lost))==len(lost):yield from emit('C-094',len(originalj),prefix+'How many distinct vertices of either region are not vertices of U?',len(lost),group,{'source_regions':[f.letter for f in group]},{'candidate_ids':sorted(v.num for v in originalj),'lost_ids':sorted(v.num for v in lost),'surviving_ids':sorted(v.num for v in originalj&surv)},checks=['Distinct points counted once; three-region junction rule applied again after union.','For full generation, balance feasible disappearance counts within each local × global condition; include a small number of answer-4 examples where feasible.'])
    for cid,ns,phrase in [('C-101',point_ns,'touch U only at a vertex, without sharing an edge'),('C-122',edge_ns,'share an edge with U')]:yield from emit(cid,len(ns),prefix+f'Which regions outside U {phrase}? Enter “None” if there are none.',nslabel(ns),list(group)+list(ns),{'source_regions':[f.letter for f in group]},{'neighbors':sorted(f.letter for f in ns),'union_corner_ids':[v.num for v in cv]},checks=['Constituent regions and Outside excluded; local complexity counts distinct qualifying neighbors.'])
    if want('C-108'):
     union_edges=V.geometric_edges(u);longest=max(e['length'] for e in union_edges)
     def maximum_on_frame(es,maximum):
      return any(abs(e['length']-maximum)<EPS and any(abs(xy(e['a'])[axis]-side)<EPS and abs(xy(e['b'])[axis]-side)<EPS for axis,limit in enumerate(V.m.bounds) for side in (0,limit)) for e in es)
     union_frame=maximum_on_frame(union_edges,longest)
     for g in others:
      if len(V.edges[g])!=4:continue
      other=max(e['length'] for e in V.edges[g])
      if abs(longest-other)<EPS:continue
      yield from emit('C-108',len(cv),prefix+f'Is U’s longest edge longer than the longest edge of region {g.letter}?','Yes' if longest>other else 'No',list(group)+[g],{'source_regions':[f.letter for f in group],'comparison_region':g.letter},{'union_longest':longest,'region_longest':other,'comparison_region_edges':4,'union_longest_on_frame':union_frame,'comparison_longest_on_frame':maximum_on_frame(V.edges[g],other)},checks=['Comparison region held at four edges in this batch.']);break
    if want('C-045'):
     for k in pvals('C-045'):
      for extra in choose(others,k-1,25):
       vals={'U':sum(V.areas[f] for f in group)}|{f.letter:V.areas[f] for f in extra}
       if not distinct(vals.values()):continue
       yield from emit('C-045',k,prefix+f'Order U and regions {labels(f.letter for f in extra)} from smallest to largest by area.',labels(sorted(vals,key=vals.get)),list(group)+list(extra),{'source_regions':[f.letter for f in group],'other_regions':[f.letter for f in extra]},{'areas':vals},checks=['Two-region union; other compared regions disjoint from U; no ties.'])
    shared=set(V.bound[group[0]])&set(V.bound[group[1]])
    for v in shared&set(ub):
     incident=[f for f in fs if v in V.cv[f]];exterior=[f for f in others if v in V.cv[f]]
     if not exterior:continue
     desc=ids.meeting(v) or ids.vertex(v,no_angle=True)
     if not desc:continue
     answer=sorted(f.letter for f in exterior)+(['U'] if v in cv else [])
     yield from emit('C-080',len(incident),f'Let v1 be {desc}. Let U be the union of regions {group[0].letter} and {group[1].letter}. Treating U as a single region, which regions have an interior angle at v1? Include U if it has one.',labels(answer),list(group)+exterior,{'source_regions':[f.letter for f in group],'vertex_id':v.num},{'pre_union_incident_regions':[f.letter for f in incident],'post_union_answer':answer},checks=['Identify referenced vertices or edges in the original diagram before defining any union.','Point remains on union boundary; two constituents and an outside labeled region meet there. List U only if the point is a true corner of U, not a straight boundary point. Removed constituent regions are not answer candidates.'])
 # Several separate union-angle tests.
 if want('C-066'):
  possible=[]
  for group,u in unions:
   common=list(set(V.bound[group[0]])&set(V.bound[group[1]]));rng.shuffle(common)
   for v in common:
    if v not in set(u.trueVertices):continue
    if abs(math.degrees(angle(u,v))-180)<5-1e-8:continue
    desc=ids.meeting(v) or ids.vertex(v,group[0],no_angle=True)
    if not desc:continue
    value=angle(u,v);possible.append((group,v,value,desc))
  rng.shuffle(possible)
  def disjoint_union_tests(count,start=0,used=frozenset(),selected=()):
   if len(selected)==count:
    yield selected;return
   for j in range(start,len(possible)):
    candidate=possible[j];members=set(candidate[0])
    if members & used:continue
    yield from disjoint_union_tests(count,j+1,used|members,selected+(candidate,))
  for k in pvals('C-066'):
   for group in itertools.islice(disjoint_union_tests(k),120):
    if len({frozenset(g) for g,v,ang,desc in group})!=len(group):continue
    reference_points=[v for pair,v,ang,desc in group]
    if len(set(reference_points))!=len(reference_points):continue
    separation=min(math.dist(xy(a),xy(b)) for a,b in itertools.combinations(reference_points,2))
    if separation<.05*math.hypot(*V.m.bounds)-EPS:continue
    frame_count=sum(not insideframe(v) for pair,v,ang,desc in group)
    if frame_count and rng.random()>=.2**frame_count:continue
    used_regions={f for pair,v,ang,desc in group for f in pair};rewritten=[];locator_owners=[]
    from angle_owner_wording import own_locator
    for pair,v,ang,desc in group:
     locators=[]
     for owner in fs:
      if owner in used_regions:continue
      text=own_locator(v.num,owner.letter,{w.num:xy(w) for w in V.m.vertices},{f.letter:[w.num for w in V.bound[f]] for f in V.fs},V.m.bounds)
      if text:locators.append((text,owner.letter))
     if locators and len(min(locators,key=lambda t:len(t[0]))[0].split())<len(desc.split()):
      desc,owner_name=min(locators,key=lambda t:len(t[0]));locator_owners.append(owner_name)
     else:locator_owners.append(None)
     rewritten.append((pair,v,ang,desc))
    group=tuple(rewritten)
    decl=' '.join(f'Let v{i+1} be {desc}.' for i,(pair,v,ang,desc) in enumerate(group))+' '+' '.join(f'Let U{i+1} be the union of regions {a.letter} and {b.letter}.' for i,((a,b),v,ang,desc) in enumerate(group))
    yield from emit('C-066',k,decl+' Which specified vertices have an interior angle of their corresponding union greater than 180°? Enter “None” if there are none.',labels(f'v{i+1}' for i,(g,v,a,desc) in enumerate(group) if a>math.pi+EPS),[f for g,v,a,desc in group for f in g],{'union_pairs':[[f.letter for f in g] for g,v,a,desc in group],'reference_vertex_ids':[v.num for g,v,a,desc in group]},{'angles_degrees':[math.degrees(a) for g,v,a,desc in group],'frame_reference_count':frame_count,'unmerged_locator_owners':locator_owners,'minimum_reference_point_separation':separation},checks=['Reference points must be distinct and separated by at least 5% of the diagram diagonal. Prefer internal reference points; frame points remain eligible at lower sampling priority. Prefer short unique locators using regions outside every union in the question; retain verified fallbacks.','Identify referenced vertices or edges in the original diagram before defining any union.','One separate two-region union per tested angle; specified point must remain a true union corner, with interior angle at least 5 degrees away from 180.','No constituent region may be reused across unions within the same question.',VERTEX_REFERENCE_POLICY])
 # Multi-line area partition: conservative convex-target adapter keeps every part simple.
 if want('C-043'):
  for f in fs:
   if any(angle(f,v)>math.pi+EPS for v in V.cv[f]):continue
   lines=[x for x in ep if x[0] is not f]
   for k in pvals('C-043'):
    for group in choose(lines[:18],k-1,60):
     parts=[(V.points[f],[])];ok=True
     for owner,e,t in group:
      updated=[];splits=0
      for poly,sides in parts:
       pos=clip(poly,xy(e['a']),xy(e['b']),True);neg=clip(poly,xy(e['a']),xy(e['b']),False);ap=poly_area(pos) if len(pos)>=3 else 0;an=poly_area(neg) if len(neg)>=3 else 0
       dx=e['b'].p.x-e['a'].p.x;dy=e['b'].p.y-e['a'].p.y
       if abs(dx)>=abs(dy):pn,nn=('above','below') if dx>0 else ('below','above')
       else:pn,nn=('left','right') if dy>0 else ('right','left')
       if ap>EPS:updated.append((pos,sides+[pn]))
       if an>EPS:updated.append((neg,sides+[nn]))
       if ap>EPS and an>EPS:splits+=1
      if splits!=1:ok=False;break
      parts=updated
     if not ok or len(parts)!=k:continue
     areas=[poly_area(p) for p,s in parts]
     if abs(sum(areas)-V.areas[f])>1e-7 or list(areas).count(max(areas))!=1:continue
     from c043_partition_quality import assess as assess_partition,extension_text,POLICY as C043_POLICY
     quality=assess_partition(areas)
     if not quality['acceptable']:continue
     desired=getattr(V,'c043_gap_targets',{}).get(k)
     sampler=getattr(V,'c043_gap_sampler',None)
     if sampler is not None:
      quota_key=('C-043',k,None,getattr(V,'global_condition','unspecified'))
      if quota_key not in c043_gap_targets:c043_gap_targets[quota_key]=sampler.target(quota_key,rng)
      desired=c043_gap_targets[quota_key]
     if desired is not None and quality['gap_band']!=desired:continue
     if quality['gap_band']=='outside_preferred_range' and rng.random()>=.1:continue
     from c043_partition_identifiers import identify as identify_partitions,response_instruction,multiline_prompt
     identifiers=identify_partitions(V.points[f],[(xy(e['a']),xy(e['b'])) for g,e,t in group])
     if identifiers is None:continue
     answer=identifiers['answer']
     yield from emit('C-043',k,multiline_prompt(edgedecl(group)+' '+extension_text(len(group))+(' This line divides' if len(group)==1 else ' These lines divide')+f' region {f.letter} into pieces. Which piece has the largest area? '+response_instruction(identifiers)),answer,[f]+[g for g,e,t in group],{'target_region':f.letter,'cut_edges':[[e['a'].num,e['b'].num] for g,e,t in group]},{'piece_areas':areas,'piece_sides':[s for p,s in parts],'partition_identifiers':identifiers,**quality},checks=['Convex targets only in this adapter; each line adds exactly one piece; area conserved; unique largest piece.','Single-line answers use the axis most appropriate to line slope: steep lines Left/Right, shallow lines Above/Below. Multi-line partitions must have mutually distinct positive-length boundary-line sets.',C043_POLICY])

def write_json(path,value):
 path.write_text(json.dumps(value,indent=2,ensure_ascii=False,default=lambda x:float(x) if hasattr(x,'item') else str(x)))
def build_html(table,items,status,attempts):
 import base64
 esc=lambda x:html.escape(str(x));by={key(x['condition_id'],x['property_level'],x['feature_level']):x for x in items}
 counts={cid:sum(x['condition_id']==cid for x in items) for cid in table};sections=[]
 for cid,r in table.items():
  cards=[]
  for p,f in slots(r):
   kk=key(cid,p,f);x=by.get(kk);lab=lambda v,vs,name: '' if v is None else f'{["Low","Mid","High"][vs.index(v)] if len(vs)==3 else "Fixed"} {name}: {v:g}'
   title=' · '.join(t for t in [lab(p,levels(r['I']),'property'),lab(f,levels(r['K']),'feature')] if t) or 'Fixed'
   if not x:
    reason=status[kk]['reason'];cards.append(f'<article class="missing"><h3>{esc(title)}</h3><b>Not generated</b><p>{esc(reason)}</p><textarea data-note="{esc(kk)}" placeholder="Notes"></textarea></article>');continue
   image='data:image/png;base64,'+base64.b64encode((OUT/x['diagram_path']).read_bytes()).decode()
   checks=''.join('<li>'+esc(t)+'</li>' for t in x['checks'])
   bg=x['background'];bgtext=f'{len(bg)} other regions; edge counts '+(', '.join(f'{a}: {b}' for a,b in bg.items()) or 'none')
   cards.append(f'<article><h3>{esc(title)}</h3><p>{esc(x["question"])}</p><img loading="lazy" src="{image}" alt="{esc(x["item_id"])}"><p class="small">{x["region_count"]} regions · involved: {esc(", ".join(x["target_regions"]))} · {esc(bgtext)}</p><details><summary>Answer and checks</summary><p><b>Answer: {esc(x["answer"])}</b></p><ul>{checks}</ul><details><summary>Calculation evidence / structured inputs</summary><pre>{esc(json.dumps(dict(inputs=x["question_inputs"],evidence=x["evidence"]),indent=2,ensure_ascii=False))}</pre></details></details><textarea data-note="{esc(kk)}" placeholder="Notes"></textarea></article>')
  warnings=[]
  if cid=='C-049':warnings.append('Review decision: prefer no repeated entry; repeated visits are allowed and each distinct region is counted once.')
  if cid=='C-112':warnings.append('Column M still contains an old ray constraint, incompatible with this boundary-walk question. Examples follow the revised question.')
  if cid=='C-106':warnings.append('This preview interprets l as the newly added part, and makes that explicit. Confirm against “forming line segments” in the workbook before production.')
  if cid=='C-059':pass
  if cid in ['C-093','C-094']:warnings.append('These questions explicitly include triple junctions as vertices. Other corner-based questions use boundary turns; shared tool semantics need review before model runs.')
  head=f'<h2>{cid} <span>{counts[cid]}/{len(slots(r))} settings generated</span></h2><p><b>What varies:</b> {esc(r["H"])} [{esc(r["I"])}]; {esc(r["J"])} [{esc(r["K"])}]</p>'
  rules='<details open><summary>Constraints / edge cases</summary><p>'+esc(r['L'])+'</p>'+('<p>'+esc(r['M'])+'</p>' if r.get('M') else '')+'</details>'
  sections.append(f'<section id="{cid}">{head}{rules}'+''.join('<p class="warning">'+esc(w)+'</p>' for w in warnings)+'<div class="grid">'+''.join(cards)+'</div></section>')
 generated=len(items);total=len(status);full=sum(counts[cid]==len(slots(r)) for cid,r in table.items())
 nav=' '.join(f'<a href="#{cid}">{cid} ({counts[cid]}/{len(slots(r))})</a>' for cid,r in table.items())
 css='body{font:17px/1.55 system-ui;margin:0;background:#f1f4f8;color:#182636}header,main{max-width:1500px;margin:auto;padding:25px}header{background:#fff}h1{font-size:30px}h2{font-size:23px}h2 span,.small{font-size:14px;color:#526575}section{margin:25px 0;background:#fff;padding:24px;border-radius:14px}.grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:18px}article{border:1px solid #d8e1ea;border-radius:10px;padding:17px}h3{margin-top:0;font-size:18px}img{width:100%;height:auto}pre{font-size:12px;white-space:pre-wrap;overflow-wrap:anywhere}textarea{width:100%;box-sizing:border-box;min-height:70px;margin-top:15px;padding:10px;font:inherit}nav a{display:inline-block;padding:4px 8px;font-size:13px;color:#165c98}.missing{background:#f5f6f8}.warning{border-left:3px solid #8193a7;padding-left:10px}button{padding:10px 15px;font:inherit;cursor:pointer;float:right}summary{cursor:pointer;color:#165c98}@media(max-width:1100px){.grid{grid-template-columns:repeat(2,1fr)}}@media(max-width:700px){.grid{grid-template-columns:1fr}}'
 js="""document.querySelectorAll('textarea').forEach(t=>{let k='simple-Nov26:'+t.dataset.note;try{t.value=localStorage.getItem(k)||''}catch(e){}t.oninput=()=>{try{localStorage.setItem(k,t.value)}catch(e){}}});function exportNotes(){let notes={};document.querySelectorAll('textarea').forEach(t=>{if(t.value.trim())notes[t.dataset.note]=t.value});let a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify({report:'simple_diagram_review_Nov26',notes},null,2)],{type:'application/json'}));a.download='simple_diagram_review_notes.json';a.click();URL.revokeObjectURL(a.href)}"""
 page=f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Simpler diagrams — question review · Nov 26</title><style>{css}</style><header><button onclick="exportNotes()">Export notes</button><h1>Simpler diagrams — question review</h1><p>{generated}/{total} requested settings generated; {full}/81 types have every requested setting. {attempts} native maps attempted.</p><p>Low, midpoint and high local settings from the Nov 26 workbook. Two active variables are tried in combination. Most maps have 8 regions; C-002 necessarily uses 6, 8 and 10. The original random-map generator and renderer are used. No model runs.</p><p>Background selection prioritizes fewer edges in regions outside the involved set, then more similar edge counts, then fewer interior vertices overall. This encourages simple backgrounds; it does not guarantee uniform shapes or a finalized global-complexity level. The involved region labels and background edge counts are shown for every example.</p><p>Missing means not found in this finite search, not proven impossible. Source conflicts and adapter restrictions are flagged below. Examples still need your visual review. Answers are computed from geometry; notes save locally and can be exported.</p><textarea data-note="general" placeholder="General notes"></textarea><details><summary>Jump to question type</summary><nav>{nav}</nav></details></header><main>'+''.join(sections)+f'</main><script>{js}</script></html>'
 (OUT/'review.html').write_text(page)

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--maps',type=int,default=160);parser.add_argument('--seed',type=int,default=26112650);args=parser.parse_args()
 OUT.mkdir(parents=True,exist_ok=True);(OUT/'images').mkdir(exist_ok=True);(OUT/'graphs').mkdir(exist_ok=True)
 table=read_specs();assert len(table)==81
 requested={cid:slots(r) for cid,r in table.items()};pools={};errors=[];valid=0;start=__import__('time').monotonic()
 # Distinct native map per final example when available. Retain several low-background options per setting.
 with tempfile.TemporaryDirectory(prefix='native_simple_review_') as tmp:
  old=os.getcwd();os.chdir(tmp)
  try:
   for i in range(args.maps):
    seed=args.seed+i;n=6 if i%12==0 else 10 if i%12==1 else 8
    try:
     with contextlib.redirect_stdout(io.StringIO()):m=BuildRandomMap.BuildRandomMap(n,1,1,seed,structure_complexity='current')
     if sum(f.bounded for f in m.faces)!=n:raise ValueError('Region count mismatch')
     if not GraphCheck.GraphCheck(m.vertices,m.edges,m.faces):raise ValueError('Geometry validation failed')
     V=MapView(m);V.seed=seed
    except (ValueError,AssertionError,ZeroDivisionError,IndexError) as e:errors.append({'seed':seed,'phase':'map','error':repr(e)});continue
    valid+=1;needs={cid:ss for cid,ss in requested.items()};image=Path('Attempt1_color.png').read_bytes();saved=False
    graph={'bounds':[1,1],'coordinate_system':'origin_bottom_left','vertices':[{'id':v.num,'x':v.p.x,'y':v.p.y} for v in m.vertices],'regions':[{'label':f.letter,'vertex_ids':[v.num for v in boundary(f)],'corner_vertex_ids':[v.num for v in V.cv[f]]} for f in V.fs],'generation_trace':m.generation_trace}
    try:
     for item in stream(V,table,needs):
      kk=key(item['condition_id'],item['property_level'],item['feature_level']);bg={f.letter:len(V.cv[f]) for f in V.fs if f.letter not in item['target_regions']};vals=list(bg.values());score=(sum(max(0,v-3) for v in vals)/max(1,len(vals)),max(vals,default=0)-min(vals,default=0),sum(insideframe(v) for v in m.vertices),len(m.edges)//2)
      pool=pools.setdefault(kk,[])
      # A map contributes at most one candidate to each setting.
      prior=next((x for x in pool if x['diagram_seed']==seed),None)
      if prior and tuple(prior['selection_score'])<=score:continue
      item.update(diagram_seed=seed,region_count=n,background=bg,selection_score=score,interior_vertex_count=score[2],diagram_path=f'images/map_{seed}.png',graph_path=f'graphs/map_{seed}.json')
      if prior:pool.remove(prior)
      pool.append(item);pool.sort(key=lambda x:x['selection_score'])
      if len(pool)>40:
       best=pool[:12];rest=sorted(pool[12:],key=lambda x:hashlib.sha256((kk+':'+str(x['diagram_seed'])).encode()).hexdigest())[:28];pool[:]=sorted(best+rest,key=lambda x:x['selection_score'])
      if not saved:
       (OUT/item['diagram_path']).write_bytes(image);write_json(OUT/item['graph_path'],graph);saved=True
    except Exception as e:
     import traceback
     errors.append({'seed':seed,'phase':'candidate','error':repr(e),'traceback':traceback.format_exc()})
    if (i+1)%10==0:
     write_json(OUT/'candidate_pools.json',pools);print(json.dumps({'maps':i+1,'valid':valid,'settings_found':len(pools),'errors':len(errors),'seconds':round(__import__('time').monotonic()-start)},ensure_ascii=False),flush=True)
  finally:os.chdir(old)
 items=[];used=set();status={}
 # Maximum bipartite matching keeps maps distinct without greedy collisions.
 assignments={};owners={}
 def assign(slot,seen):
  for candidate in pools.get(slot,[]):
   seed=candidate['diagram_seed']
   if seed in seen:continue
   seen.add(seed)
   if seed not in owners or assign(owners[seed],seen):
    owners[seed]=slot;assignments[slot]=candidate;return True
  return False
 for slot in sorted(pools,key=lambda k:len(pools[k])):assign(slot,set())
 # Scarce settings select first to avoid losing their only native map.
 ordered=sorted([(cid,p,f) for cid,r in table.items() for p,f in slots(r)],key=lambda t:len(pools.get(key(*t),[])))
 for cid,p,f in ordered:
  kk=key(cid,p,f);pool=pools.get(kk,[]);fresh=[assignments[kk]] if kk in assignments else []
  if fresh:
   item=fresh[0];used.add(item['diagram_seed']);item['item_id']=f'{cid}_p{p}_f{f}';items.append(item);status[kk]={'status':'generated'}
  elif pool:
   # Do not silently reuse maps across trial versions; review pool still preserved.
   status[kk]={'status':'not_selected_unique_map','reason':'A matching candidate exists, but its map is already used by another example. More distinct maps are needed; no diagram was reused.'}
  else:
   reason='No candidate met these exact local settings and the implemented geometry checks in this native-map search. Bounds were not relaxed.'
   if cid in ['C-097','C-099','C-100']:reason+=' This combination requires several vertex-only neighbors; C-097 also requires a unique nearest contact and C-100 requires 8% height separation.'
   if cid=='C-118':reason+=' The current adapter requires one unambiguous shared edge per neighboring region.'
   if p is not None and f is not None and cid=='C-121' and f>p:reason='Infeasible setting: cannot rank more qualifying neighbors than explicitly listed candidates.'
   status[kk]={'status':'not_found_in_search','reason':reason}
 write_json(OUT/'specifications.json',table);write_json(OUT/'candidate_pools.json',pools);write_json(OUT/'generation_status.json',status);write_json(OUT/'attempt_errors.json',errors)
 payload={'source':str(SOURCE),'source_sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(),'maps_attempted':args.maps,'valid_maps':valid,'items':items,'status':status,'generator':'BuildRandomMap current; native renderer; no split functions replaced','selection':'Minimize non-involved region mean excess corners above 3, then their count range, then whole-map interior vertices. This is a heuristic, not a global complexity metric.','limitations':['Finite sample, not proof of impossibility.','Boolean answers not yet balanced.','Some source constraints conflict with revised questions; flagged in report.','Fresh map per selected example; local settings do not imply matched global complexity.']}
 write_json(OUT/'dataset.json',payload);build_html(table,items,status,args.maps)
 print(json.dumps({'saved':len(items),'types':len({x['condition_id'] for x in items}),'settings':len(status),'pool_settings':len(pools),'errors':len(errors),'report':str(OUT/'review.html')},ensure_ascii=False),flush=True)

if __name__=='__main__':main()
