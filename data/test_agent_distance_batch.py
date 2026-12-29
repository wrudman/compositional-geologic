"""Regression coverage through the same dispatcher used for model tool calls."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "geo_agent"))
from geo_agent import dispatch
from geo_env import Env
from Graph import Vector, Vertex


class AgentDistanceTest(unittest.TestCase):
    def test_reference_to_each_target_in_selection_order(self):
        env = Env(5, 6100)
        labels = [env.point_name(Vertex(Vector(x, y)))
                  for x, y in [(0, 0), (3, 4), (0, 7), (8, 0)]]
        for selection, expected in [(labels[:2], 5), (labels, [5, 7, 8]),
                                    ([labels[0], labels[3], labels[1]], [8, 5])]:
            with self.subTest(selection=selection):
                dispatch(env, "measure", {"what": "distance", "vertices": selection})
                self.assertEqual(env.tool_calls[-1]["output"], expected)
