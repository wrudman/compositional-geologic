"""One distinct diagram per selected item, ignoring labels and vertex IDs."""
import json,hashlib
POLICY='Every selected item must have unique diagram geometry across all question types and global/local conditions. Relabeling the same diagram does not make it unique.'
def signature(g):
 pts={v['id']:(round(v['x'],9),round(v['y'],9)) for v in g['vertices']};edges=set()
 for r in g['regions']:
  vs=r['vertex_ids']
  for a,b in zip(vs,vs[1:]+vs[:1]):edges.add(tuple(sorted([pts[a],pts[b]])))
 return hashlib.sha256(repr(sorted(edges)).encode()).hexdigest()
def check(items,root):
 seen={}
 for x in items:
  sig=signature(json.loads((root/x['graph_path']).read_text()));ident=x.get('item_id',x['condition_id'])
  if sig in seen:raise ValueError('Duplicate diagram geometry: '+str((seen[sig],ident)))
  seen[sig]=ident
 return len(seen)
