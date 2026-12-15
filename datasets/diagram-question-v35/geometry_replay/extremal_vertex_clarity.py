"""Shared 3%-of-axis gap for cardinal extremal vertex descriptions."""
import re,math
MIN_EXTREMAL_GAP_FRACTION=.03
PATTERN=re.compile(r'\b(topmost|bottommost|leftmost|rightmost) vertex (?:of|in) (?:region )?([A-Z])\b')
def inspect_question(question,regions,points,bounds):
 records=[]
 for m in PATTERN.finditer(question):
  word,owner=m.groups()
  if owner not in regions:continue
  axis=1 if word in ('topmost','bottommost') else 0;high=word in ('topmost','rightmost');vs=regions[owner];values=sorted((points[v][axis] for v in vs),reverse=high)
  gap=abs(values[0]-values[1]) if len(values)>1 else 0
  records.append({'description':m[0],'owner':owner,'axis':axis,'gap':gap,'minimum_gap':MIN_EXTREMAL_GAP_FRACTION*bounds[axis],'valid':gap+1e-9>=MIN_EXTREMAL_GAP_FRACTION*bounds[axis]})
 # Resolve path descriptions such as "its rightmost vertex" against the
 # explicitly named region earlier in the same question.
 first=PATTERN.search(question)
 if first:
  for match in re.finditer(r"(?:to|reach) (?:its |the )?(topmost|bottommost|leftmost|rightmost) vertex(?! of)",question):
   records.extend(inspect_question('the '+match[1]+' vertex of '+first[2],regions,points,bounds))
 # Topmost meeting points are compared only with other shared points.
 meeting=re.compile(r'topmost (?:point|vertex) where (?:the )?(?:boundaries of (?:regions )?([A-Z]) and ([A-Z]) meet|their boundaries meet)')
 for match in meeting.finditer(question):
  a,b=match.groups()
  if a is None:
   pairs=list(re.finditer(r'union of (?:regions )?([A-Z]) and ([A-Z])',question[:match.start()]))
   if not pairs:continue
   a,b=pairs[-1].groups()
  if a not in regions or b not in regions:continue
  shared=set(regions[a])&set(regions[b]);ys=sorted((points[v][1] for v in shared),reverse=True)
  gap=ys[0]-ys[1] if len(ys)>1 else None
  records.append({'description':match[0],'owners':[a,b],'axis':1,'gap':gap,'minimum_gap':MIN_EXTREMAL_GAP_FRACTION*bounds[1],'valid':bool(ys) and (gap is None or gap+1e-9>=MIN_EXTREMAL_GAP_FRACTION*bounds[1])})
 return records

def graph_records(item,graph):
 points={v['id']:(v['x'],v['y']) for v in graph['vertices']}
 regions={}
 for face in graph['regions']:
  vs=face['vertex_ids'];corners=[]
  for i,v in enumerate(vs):
   a,b,c=points[vs[i-1]],points[v],points[vs[(i+1)%len(vs)]]
   if abs((b[0]-a[0])*(c[1]-b[1])-(b[1]-a[1])*(c[0]-b[0]))>1e-9:corners.append(v)
  regions[face['label']]=corners
 return inspect_question(item['question'],regions,points,graph['bounds'])
