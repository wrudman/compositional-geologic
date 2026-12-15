"""Continue native splitting from a completed core instead of rebuilding its frame."""
from unittest.mock import patch
import BuildRandomMap as B,Split,Graph,FinalizeFaces,GraphCheck
from task_guided_padding_v139_Dec14 import fixed_n

def pad_existing(m,n,seed,tier,request):
 core_n=len([f for f in m.faces if f.bounded])
 def continue_native(nfaces,*args,**kwargs):
  for _ in range(nfaces-1):B.AddRandomFace('current')
  FinalizeFaces.FinalizeFaces(Split.vertices,Split.edges,Split.faces)
  if not GraphCheck.GraphCheck(Split.vertices,Split.edges,Split.faces):raise ValueError('continued_core_native_graph_check')
  result=Graph.Map(Split.vertices,Split.edges,Split.faces,(1,1));result.generation_trace=list(B.generation_trace);return result
 with patch.object(B,'BuildRandomMap',continue_native),patch.object(B,'AddRandomFace',lambda*a,**k:None):
  return fixed_n(lambda:B.BuildRandomMap(core_n,1,1,seed),n,seed,tier,request)
