"""Regression checks for the v35 survey's unordered answer families."""
import unittest

from survey_label_scoring import matches_unordered_labels


class SurveyLabelScoringTests(unittest.TestCase):
    def test_permutation_and_keyboard_input(self):
        self.assertTrue(matches_unordered_labels("K, J, I, G, B, A.", "A, B, G, I, J, K"))
        self.assertTrue(matches_unordered_labels("e_4 e2", "e₂, e₄"))
        self.assertTrue(matches_unordered_labels("{u, B}", "B, U"))

    def test_exact_membership(self):
        for submitted in ("A", "A, C", "A, B, C", "B, A, B", "", "None"):
            with self.subTest(submitted=submitted):
                self.assertFalse(matches_unordered_labels(submitted, "A, B"))
        self.assertTrue(matches_unordered_labels("none.", "None"))
        self.assertFalse(matches_unordered_labels("", "None"))
