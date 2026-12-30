"""Intersect a drawn path with an explicit selection of diagram vertices."""
from pathlib import Path
from types import SimpleNamespace
import unittest

import tools_human as tools
from test_incident_edge_count import load_functions
from test_merge_multiple_regions import grid


class LineVertexTests(unittest.TestCase):
    def setUp(self):
        faces = grid(3, 1)
        vertices = {v for face in faces for v in face.vertices}
        self.by_xy = {(v.p.x, v.p.y): v for v in vertices}
        self.map = SimpleNamespace(vertices=list(vertices), faces=faces, bounds=(3, 1))
        tools.setup(self.map)

    def test_selected_points_across_path_types(self):
        a, b, c, d = [self.by_xy[x, 0] for x in range(4)]
        off = self.by_xy[1, 1]
        for path, matches in [(tools.draw(b, c), [c, b]),
                              (tools.draw(b, 'right'), [d, c, b]),
                              (tools.draw([self.map.faces[1].edges[0]], kind='full'), [d, c, b, a])]:
            self.assertEqual(tools.intersect(path, 'vertices', vertices=[d, c, off, b, a]), matches)

    def test_invalid_candidates(self):
        a, b = self.by_xy[0, 0], self.by_xy[1, 0]
        line = tools.draw(a, b)
        for vertices in (None, [], [a, a], [object()]):
            with self.assertRaises(ValueError):
                tools.intersect(line, 'vertices', vertices=vertices)


def survey_query(native_map, line, selected, names):
    """Exercise the survey run handler with Streamlit session and log callbacks."""
    class State(dict):
        __getattr__ = dict.__getitem__

    class Rerun(BaseException):
        pass

    def rerun():
        raise Rerun()

    state = State(res_map=native_map, selection=list(selected), annotations=[])
    messages, traces = [], []
    ns = dict(st=SimpleNamespace(session_state=state, rerun=rerun), T=tools,
              code_name=names.__getitem__, add_program=lambda _: None, add_log=messages.append,
              clear_selection=state.selection.clear, _vertex_geometry=lambda v: v.num,
              record_tool_call=lambda *args: traces.append(args))
    file = Path(__file__).with_name('compositional_survey.py')
    load_functions(file, {'run_tool', 'sel_sig', 'is_vertex', 'is_region', 'is_angle', 'is_edgesel'}, ns)
    try:
        ns['run_tool']('intersect', {'target': 'vertices', 'line': ('L1', line)})
    except Rerun:
        pass
    return messages[-1], traces[-1][3]['matches']


class SurveyOutputTests(unittest.TestCase):
    def test_output_matches_selection(self):
        faces = grid(1, 1)
        vertices = list(set(faces[0].vertices))
        native_map = SimpleNamespace(vertices=vertices, faces=faces, bounds=(1, 1))
        a, b, off = vertices[:3]
        line = tools.draw(a, b)
        names = {a: 'v1', off: 'v2', b: 'v3'}
        message, hits = survey_query(native_map, line, [a, off, b], names)
        self.assertEqual(hits, ['v1', 'v3'])
        self.assertIn('2 of 3', message)
