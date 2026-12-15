"""Split long endpoint-based edge locators into separate vertex declarations.

Geometry and the original verified endpoint descriptions remain unchanged.
Fresh vertex labels are allocated above every label already in the question.
"""
import re

def rewrite(question,records,points=None,regions=None,bounds=None):
 records=[dict(r) for r in records];next_id=max([int(n) for n in re.findall(r'\bv(\d+)\b',question)]+[0])+1
 for record in records:
  descriptions=record.get('endpoint_descriptions')
  if not descriptions:continue
  shortened=list(descriptions)
  if regions is not None:
   for i,description in enumerate(descriptions):
    meeting=re.fullmatch(r'the vertex (not on the frame |on the (?:top|bottom|left|right) edge of the frame )?where regions (.*?) meet and no other labeled region meets',description)
    if not meeting:continue
    names=re.findall(r'\b[A-Z]\b',meeting[2]);common=set.intersection(*(set(regions[name]) for name in names))
    qualifier=meeting[1] or ''
    if points is not None and qualifier:
     def matches(v):
      x,y=points[v];w,h=bounds
      if qualifier.startswith('not'):return 1e-8<x<w-1e-8 and 1e-8<y<h-1e-8
      axis,side={'top':(1,h),'bottom':(1,0),'left':(0,0),'right':(0,w)}[qualifier.split()[2]]
      return abs(points[v][axis]-side)<1e-8
     common={v for v in common if matches(v)}
    if common=={record['endpoint_ids'][i]}:shortened[i]='the vertex '+qualifier+'where regions '+meeting[2]+' meet'
  if record.get('readability_rewritten'):
   direct=f"the edge of {record['owner']} between {shortened[0]} and {shortened[1]}"
   if len(direct.split())<=30 and max(len(t.split()) for t in shortened)<14:
    labels=record['endpoint_labels'];declarations=' '.join(f'Let {label} be {description}.' for label,description in zip(labels,descriptions))+' '
    if declarations in question and all(len(re.findall(r'\b'+re.escape(label)+r'\b',question))==2 for label in labels):
     question=question.replace(declarations,'',1).replace(record['description'],direct,1)
     record.update(description=direct,endpoint_descriptions=shortened,readability_rewritten=False,auxiliary_labels_removed=True)
   continue
  original=record['description']
  direct=f"the edge of {record['owner']} between {shortened[0]} and {shortened[1]}"
  if shortened!=descriptions:
   question=question.replace(original,direct);record.update(description=direct,endpoint_descriptions=shortened);original=direct;descriptions=shortened
  if len(original.split())<=30 and max(len(s.split()) for s in descriptions)<14:continue
  pattern=re.compile(r'Let (e\d+) be '+re.escape(original)+r'\.')
  match=pattern.search(question)
  if not match:continue
  if not record.get('unique'):raise ValueError('Cannot rewrite an unverified edge locator')
  first,second=f'v{next_id}',f'v{next_id+1}';next_id+=2
  text=f"the edge of {record['owner']} between {first} and {second}"
  replacement=f'Let {first} be {descriptions[0]}. Let {second} be {descriptions[1]}. Let {match[1]} be {text}.'
  question=question[:match.start()]+replacement+question[match.end():]
  record.update(original_description=original,description=text,endpoint_labels=[first,second],readability_rewritten=True)
 return question,records
