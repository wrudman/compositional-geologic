"""C008 target-location metadata and batch limit shared by dataset builders."""
MAX_BARE_FRAME_CORNER_FRACTION=.25
CONSTRAINT='Vary target locations; prefer interior bends or junctions. Frame corners with only two frame edges must make up no more than 25% of C-008 examples in a generated batch. Frame corners with additional incident edges are allowed.'
def target_kind(v):
 x,y=v.p.x,v.p.y
 corner=any(abs(x-a)<1e-8 and abs(y-b)<1e-8 for a in (0,1) for b in (0,1))
 frame=any(abs(t-a)<1e-8 for t in (x,y) for a in (0,1))
 return 'bare_frame_corner' if corner and len(v.outarcs)==2 else 'frame_corner' if corner else 'frame_boundary' if frame else 'interior'
def validate_batch(items):
 xs=[x for x in items if x.get('condition_id')=='C-008']
 bare=sum(x['question_inputs'].get('target_kind')=='bare_frame_corner' for x in xs)
 if bare>len(xs)//4:raise ValueError(f'C008 bare frame-corner quota exceeded: {bare}/{len(xs)}')
 return {'examples':len(xs),'bare_frame_corners':bare,'maximum_fraction':MAX_BARE_FRAME_CORNER_FRACTION}
