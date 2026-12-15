"""Reserve native background space before constructing a scaled task core."""
from unittest.mock import patch
import BuildRandomMap as B,Graph,Split,FinalizeFaces,GraphCheck
from constructive_HK_contact_examples_Nov27 import face_at,edge_at
from trial_native_transactions_Dec11 import transactions

def build(builder,seed,height=.55):
 original=B.BuildRandomMap
 def reserve(*args,**kwargs):
  face=face_at(.5,.5);a,b=(0,height),(1,height)
  if not Split.SplitFaceEE(face,edge_at(face,a),Graph.Vector(*a),edge_at(face,b),Graph.Vector(*b)):raise ValueError('native_background_reservation_rejected')
  B.generation_trace.append(dict(split_type='EE',sampling_policy='reserve a separate native background before task construction',core_height=height))
 def continue_core(nfaces,*args,**kwargs):
  for _ in range(nfaces-1):B.AddRandomFace('current')
  FinalizeFaces.FinalizeFaces(Split.vertices,Split.edges,Split.faces)
  if not GraphCheck.GraphCheck(Split.vertices,Split.edges,Split.faces):raise ValueError('reserved_core_graph_check')
  result=Graph.Map(Split.vertices,Split.edges,Split.faces,(1,1));result.generation_trace=list(B.generation_trace);return result
 with transactions():
  with patch.object(B,'AddRandomFace',reserve):original(2,1,1,seed)
  with patch.object(B,'BuildRandomMap',continue_core):return builder()
