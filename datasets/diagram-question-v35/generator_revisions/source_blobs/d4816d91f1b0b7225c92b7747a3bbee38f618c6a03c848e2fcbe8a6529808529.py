"""Target contact strata for boundary traversal sampling."""
IDS={'C-035','C-056','C-063','C-070','C-091','C-098','C-105','C-112','C-119'}
def classify(V,name):
 f=next(f for f in V.fs if f.letter==name);w,h=V.m.bounds
 def frame(v):return any(abs(getattr(v.p,axis)-s)<1e-8 for axis,lim in [('x',w),('y',h)] for s in (0,lim))
 if any(any(abs(getattr(e['a'].p,axis)-s)<1e-8 and abs(getattr(e['b'].p,axis)-s)<1e-8 for axis,lim in [('x',w),('y',h)] for s in (0,lim)) for e in V.edges[f]):return 'frame_edge'
 return 'frame_point_only' if any(frame(v) for v in V.bound[f]) else 'interior'

def start_category(V,inputs,evidence):
 v=inputs.get('start_vertex_id',inputs.get('reference_vertex_id'))
 if v is None:
  path=evidence.get('vertex_path',evidence.get('clockwise_vertex_path'))
  if path:v=path[0]
 if v is None:return None
 point=next(z.p for z in V.m.vertices if z.num==v);w,h=V.m.bounds
 return 'interior' if 1e-8<point.x<w-1e-8 and 1e-8<point.y<h-1e-8 else 'frame'
