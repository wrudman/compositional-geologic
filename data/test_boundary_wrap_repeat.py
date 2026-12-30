import json,unittest
from pathlib import Path
from types import SimpleNamespace
from boundary_encounter_sequence import from_graph
from taxonomy_geometry_20261112 import MapView
import tools_human,Questions
class BoundaryWrapRepeatTests(unittest.TestCase):
 def test_screenshot_keeps_final_A(self):
  d=json.loads((Path(__file__).parent/'fixtures/C056_start_end_repeat.json').read_text());self.assertEqual(from_graph(d['graph'],d['target_region'],d['start_vertex_id']),d['expected'])
 def fixture(self,names):
  class Face:pass
  f=Face();neighbors={n:SimpleNamespace(letter=n,bounded=True) for n in names};vs=[object() for _ in names];f.edges=[SimpleNamespace(tail=v,head=vs[(i+1)%len(vs)],reverse=SimpleNamespace(leftFace=neighbors[name])) for i,(v,name) in enumerate(zip(vs,names))];return f,vs
 def test_shared_tool_and_generator_keep_separated_repeat(self):
  f,vs=self.fixture(['A','B','A']);v=object.__new__(MapView);v.bound={f:vs}
  self.assertEqual(v.boundary_order(f,vs[0]),['A','B','A']);self.assertEqual([x.letter for x in tools_human._boundary_walk(f,vs[0],True)],['A','B','A']);self.assertEqual([x.letter for x in Questions.Question30Compute(f,vs[0],True)],['A','B','A'])
 def test_continuous_contact_is_not_counted_per_edge(self):
  f,vs=self.fixture(['A','A','A']);self.assertEqual([x.letter for x in tools_human._boundary_walk(f,vs[0],True)],['A'])
if __name__=='__main__':unittest.main()
