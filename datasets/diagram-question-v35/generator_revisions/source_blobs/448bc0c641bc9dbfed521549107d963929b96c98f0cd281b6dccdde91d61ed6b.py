"""Apply the existing independent validator's corner-metadata check once per graph."""
import json,collections
from pathlib import Path

def filter_state(state,out):
 out=Path(out);checks={};bad=[];kept=[]
 for item in state['items']:
  path=item['graph_path']
  if path not in checks:
   graph=json.loads((out/path).read_text());pts={v['id']:(v['x'],v['y']) for v in graph['vertices']};ok=True
   for region in graph['regions']:
    if 'corner_vertex_ids' not in region:continue
    vs=region['vertex_ids'];count=0
    for i,v in enumerate(vs):
     a,b,c=pts[vs[i-1]],pts[v],pts[vs[(i+1)%len(vs)]]
     if abs((b[0]-a[0])*(c[1]-b[1])-(b[1]-a[1])*(c[0]-b[0]))>1e-9:count+=1
    if count!=len(region['corner_vertex_ids']):ok=False;break
   checks[path]=ok
  if checks[path]:kept.append(item)
  else:bad.append(dict(item_id=item['item_id'],graph_path=path,reason='corner counts; existing independent validator check'))
 state['items']=kept
 report=dict(checked_graphs=len(checks),invalid_graphs=sum(not x for x in checks.values()),rejected_candidates=len(bad),by_type=dict(collections.Counter(x['item_id'].split('_')[0] for x in bad)),rejected=bad)
 return report
