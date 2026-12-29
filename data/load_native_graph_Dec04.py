"""Reconstruct topology from saved native graph coordinates without changing geometry."""
import Graph,FinalizeFaces,GraphCheck

def load(graph):
 Graph.initialize();vertices={}
 for r in graph['vertices']:
  v=Graph.Vertex(Graph.Vector(r['x'],r['y']));v.num=r['id'];vertices[v.num]=v
 half={};faces=[]
 for r in graph['regions']:
  vs=r['vertex_ids'];edges=[]
  for a,b in zip(vs,vs[1:]+vs[:1]):
   if (a,b) not in half:
    e=Graph.Edge(vertices[a],vertices[b],True);half[a,b]=e;half[b,a]=e.reverse
   edges.append(half[a,b])
  face=Graph.Face(edges,True);face.letter=r['label']
  for e in edges:e.leftFace=face
  faces.append(face)
 outside=[e for e in half.values() if e.leftFace is None];by_tail={e.tail:e for e in outside};ordered=[outside[0]]
 while ordered[-1].head is not ordered[0].tail:
  ordered.append(by_tail[ordered[-1].head])
  if len(ordered)>len(outside):raise ValueError('Invalid exterior boundary')
 outer=Graph.Face(ordered,False);outer.letter='Outside'
 for e in ordered:e.leftFace=outer
 faces=[outer]+faces;vv=list(vertices.values());ee=list(half.values());FinalizeFaces.vertices=vv;FinalizeFaces.edges=ee;FinalizeFaces.faces=faces;FinalizeFaces.RebuildActiveTopology()
 for face in faces:face.trueVertices=FinalizeFaces.SetTrueVertices(face);face.numSides=len(face.trueVertices)-1
 if not GraphCheck.GraphCheck(vv,ee,faces):raise ValueError('Saved graph fails native graph check')
 return Graph.Map(vv,ee,faces,graph['bounds'])
