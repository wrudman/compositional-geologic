"""Trial-only in-place native rollback and validation after successful proposals.
Geometry thresholds are unchanged. Rejected mutations cannot contaminate retries.
"""
import contextlib
from unittest.mock import patch
import Graph,Split,FinalizeFaces,GraphCheck

def snapshot():
 lists=(list(Split.vertices),list(Split.edges),list(Split.faces));records=[]
 for obj in lists[0]+lists[1]+lists[2]:
  records.append((obj,{k:list(v) if isinstance(v,list) else dict(v) if isinstance(v,dict) else set(v) if isinstance(v,set) else v for k,v in vars(obj).items()}))
 return lists,records,Graph.vertexNum,Graph.faceNum

def restore(state):
 lists,records,vn,fn=state
 for obj,values in records:obj.__dict__.clear();obj.__dict__.update(values)
 Split.vertices,Split.edges,Split.faces=[list(v) for v in lists];Graph.vertexNum=vn;Graph.faceNum=fn

def validate_active():
 FinalizeFaces.vertices=Split.vertices;FinalizeFaces.edges=Split.edges;FinalizeFaces.faces=Split.faces
 FinalizeFaces.RebuildActiveTopology()
 return GraphCheck.GraphCheck(Split.vertices,Split.edges,Split.faces)

@contextlib.contextmanager
def transactions():
 with patch.object(Split,'get_map_state',snapshot),patch.object(Split,'restore_map_state',restore):yield

def guarded(proposal,face,path):
 state=snapshot()
 try:
  ok=proposal(face,path=path)
  if ok and validate_active():return True
 except (ValueError,AssertionError,IndexError,AttributeError,ZeroDivisionError):pass
 restore(state);return False
