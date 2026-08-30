import random
import sys
import unittest
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from evaluator import ExpressionError, SafeEvaluator
from expression_builder import ExpressionBuilder
from game_state import GameState
from math_engine import Root, format_number, sqrt_fn


class MathEngineTests(unittest.TestCase):
    def test_sqrt_simplifies(self):
        self.assertEqual(str(sqrt_fn(Fraction(20))), "2√5")
        self.assertEqual(sqrt_fn(Fraction(9, 16)), Fraction(3, 4))

    def test_root_arithmetic(self):
        root = Root(Fraction(1), 8)
        self.assertEqual(str(root), "2√2")
        self.assertEqual(root + Root(Fraction(1), 2), Root(Fraction(3), 2))
        self.assertEqual(root * Root(Fraction(1), 2), Fraction(4))
        self.assertEqual(format_number(root / Root(Fraction(1), 2)), "2")


class EvaluatorTests(unittest.TestCase):
    def setUp(self):
        self.evaluator = SafeEvaluator()
        self.values = {"e0": Fraction(5), "e1": Fraction(2), "e2": Fraction(8)}

    def test_basic_and_advanced_operations(self):
        self.assertEqual(self.evaluator.evaluate("e0 * e1", self.values)[0], 10)
        self.assertEqual(self.evaluator.evaluate("perm(e0, e1)", self.values)[0], 20)
        self.assertEqual(self.evaluator.evaluate("comb(e0, e1)", self.values)[0], 10)
        self.assertEqual(self.evaluator.evaluate("log(e1, e2)", self.values)[0], 3)
        self.assertEqual(self.evaluator.evaluate("fact(e0)", self.values)[0], 120)

    def test_rejects_literals_duplicates_and_unsafe_code(self):
        for expression in ("12", "e0 + e0", "__import__('os')", "e0.__class__"):
            with self.subTest(expression=expression):
                with self.assertRaises(ExpressionError):
                    self.evaluator.evaluate(expression, self.values)

    def test_division_and_domain_errors(self):
        with self.assertRaises(ExpressionError):
            self.evaluator.evaluate("e0 / (e1 - e1)", self.values)
        with self.assertRaises(ExpressionError):
            self.evaluator.evaluate("sqrt(-e0)", self.values)


class BuilderTests(unittest.TestCase):
    def test_prevents_adjacent_elements(self):
        builder = ExpressionBuilder()
        self.assertTrue(builder.add_element("e0", "1"))
        self.assertFalse(builder.add_element("e1", "2"))
        self.assertTrue(builder.add_operator("+", "+"))
        self.assertTrue(builder.add_element("e1", "2"))
        self.assertEqual(builder.internal, "e0 + e1")

    def test_binary_function(self):
        builder = ExpressionBuilder()
        builder.add_element("e0", "5")
        self.assertTrue(builder.binary_function("perm", "P"))
        builder.add_element("e1", "2")
        builder.close_parenthesis()
        self.assertEqual(builder.internal, "perm(e0, e1)")
        self.assertTrue(builder.complete)


class GameStateTests(unittest.TestCase):
    def test_apply_undo_and_reset(self):
        random.seed(1)
        state = GameState()
        state.new_game(3, 10, 10)
        original = tuple(state.elements)
        used = {original[0].key, original[1].key}
        state.apply_result(Fraction(9), used, "e0 + e1", "3 + 6")
        self.assertEqual(len(state.elements), 2)
        snapshot = state.undo()
        self.assertIsNotNone(snapshot)
        self.assertEqual(tuple(state.elements), original)
        state.apply_result(Fraction(9), used, "e0 + e1", "3 + 6")
        state.reset()
        self.assertEqual(tuple(state.elements), original)


if __name__ == "__main__":
    unittest.main()
