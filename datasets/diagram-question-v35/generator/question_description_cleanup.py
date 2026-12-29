"""Geometry-checked prose cleanup; never remove task candidate definitions."""
import copy,re
POLICY='Prefer uniquely identifying region names alone, then an exact region-set locator without frame qualifiers. Remove redundant meeting-point qualifiers only when the shorter locator identifies the same unique original vertex. Reuse duplicate auxiliary endpoint definitions, and inline short endpoint locators instead of introducing extra labels. Preserve task candidate labels and necessary disambiguation.'
MEETING=re.compile(r'the vertex (?P<where>not on the frame |inside the frame |on the (?:top|bottom|left|right) edge of the frame )?where (?P<only>only )?regions (?P<names>[A-Z](?:(?:, (?:and )?| and )[A-Z])*) meet(?P<exclusive> and no other labeled region meets)?(?![a-z])')
def cleanup(question,records,points,regions,bounds):
 records=copy.deepcopy(records);changes=[]
 def locate(qualifier,vs):
  w,h=bounds
  if not qualifier:return vs
  if qualifier.startswith(('not','inside')):return {v for v in vs if 1e-8<points[v][0]<w-1e-8 and 1e-8<points[v][1]<h-1e-8}
  axis,side={'top':(1,h),'bottom':(1,0),'left':(0,0),'right':(0,w)}[qualifier.split()[2]]
  return {v for v in vs if abs(points[v][axis]-side)<1e-8}
 def short(match):
  names=set(re.findall(r'\b[A-Z]\b',match['names']));common=set.intersection(*(set(regions[n]) for n in names));qualifier=match['where'] or ''
  exact={v for v in common if {n for n,vs in regions.items() if v in vs}==names}
  expected=locate(qualifier,exact if match['exclusive'] or match['only'] else common)
  if len(expected)!=1:return match[0]
  # Drop all qualifiers when possible. Otherwise prefer an exact region-set
  # locator without a frame clause; retain frame information only if needed.
  variants=[('',False),('',True),(qualifier,False),(qualifier,True)]
  preserve_exact = match['only'] or (qualifier in ('not on the frame ', 'inside the frame ') and match['exclusive'])
  if preserve_exact:
   kept = '' if exact == expected else qualifier
   replacement='the vertex '+kept+'where only regions '+match['names']+' meet'
   if replacement!=match[0]:
    changes.append({'kind':'shorter_unique_meeting_locator','before':match[0],'after':replacement,'vertex_id':next(iter(expected))})
   return replacement
  kept,exclusive=next((q,e) for q,e in variants if locate(q,exact if e else common)==expected)
  replacement='the vertex '+kept+'where regions '+match['names']+' meet'+(' and no other labeled region meets' if exclusive else '')
  if replacement==match[0]:return match[0]
  changes.append({'kind':'shorter_unique_meeting_locator','before':match[0],'after':replacement,'vertex_id':next(iter(expected))})
  return replacement
 question=MEETING.sub(short,question)
 def update_text(value):
  if isinstance(value,str):
   for c in changes:value=value.replace(c['before'],c['after'])
   return value
  if isinstance(value,list):return [update_text(v) for v in value]
  if isinstance(value,dict):return {k:update_text(v) for k,v in value.items()}
  return value
 records=update_text(records)
 auxiliary={label for r in records for label in r.get('endpoint_labels',[]) if r.get('readability_rewritten')}
 defined={};aliases={}
 pattern=re.compile(r'Let (v\d+) be ([^.]+)\.\s*')
 def deduplicate(m):
  label,description=m.groups()
  if label not in auxiliary:return m[0]
  if description in defined:
   aliases[label]=defined[description];changes.append({'kind':'reuse_auxiliary_vertex','removed':label,'retained':defined[description]});return ''
  defined[description]=label;return m[0]
 question=pattern.sub(deduplicate,question)
 def rename(text):return re.sub(r'\bv\d+\b',lambda m:aliases.get(m[0],m[0]),text)
 question=rename(question)
 for r in records:
  if 'endpoint_labels' in r:r['endpoint_labels']=[aliases.get(v,v) for v in r['endpoint_labels']]
  for key in ('description','original_description'):
   if key in r:r[key]=rename(r[key])
 # A reused endpoint remains named; only inline labels used once by one edge.
 defs=dict(pattern.findall(question))
 for r in records:
  if not r.get('readability_rewritten'):continue
  labels=r['endpoint_labels']
  if not all(label in defs and len(re.findall(r'\b'+label+r'\b',question))==2 for label in labels):continue
  descriptions=[defs[label] for label in labels];direct=f"the edge of {r['owner']} between {descriptions[0]} and {descriptions[1]}"
  if len(direct.split())>30 or max(len(t.split()) for t in descriptions)>=14:continue
  if r['description'] not in question:continue
  for label in labels:question=re.sub(r'Let '+label+r' be '+re.escape(defs[label])+r'\.\s*','',question,count=1)
  question=question.replace(r['description'],direct,1);r.update(description=direct,endpoint_descriptions=descriptions,readability_rewritten=False,auxiliary_labels_removed=True)
  changes.append({'kind':'inline_auxiliary_endpoints','labels':labels})
 return question,records,changes
