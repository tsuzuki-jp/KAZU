"""Whitelist-based AST evaluator for game expressions."""

from __future__ import annotations

import ast
import math
import operator
from collections import Counter
from fractions import Fraction

from simpleeval import InvalidExpression, SimpleEval

from math_engine import Number, Root, is_integer, sqrt_fn


class ExpressionError(ValueError):
    pass


MAX_AST_NODES = 100
MAX_FACTORIAL = 500
MAX_EXPONENT = 20
MAX_BITS = 4096


class SafeEvaluator:
    """Validate with AST, then evaluate via a restricted ``simpleeval`` instance."""

    def evaluate(self, expression: str, values: dict[str, Number]) -> tuple[Number, set[str]]:
        try:
            tree = ast.parse(expression, mode="eval")
        except SyntaxError as exc:
            raise ExpressionError("式が未完成です") from exc
        nodes = list(ast.walk(tree))
        if len(nodes) > MAX_AST_NODES:
            raise ExpressionError("式が複雑すぎます")

        references = [node.id for node in nodes if isinstance(node, ast.Name) and node.id in values]
        duplicate = next((name for name, count in Counter(references).items() if count > 1), None)
        if duplicate:
            raise ExpressionError("同じ要素は1つの式で1回だけ使えます")
        if not references:
            raise ExpressionError("使える数字を1つ以上選んでください")

        self._validate_tree(nodes, values)
        evaluator = SimpleEval(
            names=values,
            functions={
                "sqrt": lambda *args: self._call("sqrt", list(args)),
                "fact": lambda *args: self._call("fact", list(args)),
                "perm": lambda *args: self._call("perm", list(args)),
                "comb": lambda *args: self._call("comb", list(args)),
                "log": lambda *args: self._call("log", list(args)),
            },
            operators={
                ast.Add: self._checked_operator(operator.add),
                ast.Sub: self._checked_operator(operator.sub),
                ast.Mult: self._checked_operator(operator.mul),
                ast.Div: self._checked_operator(operator.truediv),
                ast.Pow: self._power,
                ast.UAdd: operator.pos,
                ast.USub: operator.neg,
            },
        )
        try:
            # Reuse the tree which was validated above instead of parsing twice.
            result = evaluator.eval(expression, previously_parsed=tree.body)
        except ExpressionError:
            raise
        except InvalidExpression as exc:
            raise ExpressionError("式に使用できない構文が含まれています") from exc
        except (ArithmeticError, OverflowError, TypeError, ValueError) as exc:
            raise ExpressionError(str(exc) or "計算できません") from exc
        self._check_size(result)
        return result, set(references)

    @staticmethod
    def _validate_tree(nodes: list[ast.AST], values: dict[str, Number]) -> None:
        allowed_functions = {"sqrt", "fact", "perm", "comb", "log"}
        allowed_types = (
            ast.Expression,
            ast.BinOp,
            ast.UnaryOp,
            ast.Name,
            ast.Load,
            ast.Call,
            ast.Add,
            ast.Sub,
            ast.Mult,
            ast.Div,
            ast.Pow,
            ast.UAdd,
            ast.USub,
        )
        for node in nodes:
            if isinstance(node, ast.Constant):
                raise ExpressionError("数字は上の緑色ボタンから入力してください")
            if not isinstance(node, allowed_types):
                raise ExpressionError("式に使用できない構文が含まれています")
            if isinstance(node, ast.Name) and node.id not in set(values) | allowed_functions:
                raise ExpressionError("許可されていない名前です")
            if isinstance(node, ast.Call):
                if (
                    not isinstance(node.func, ast.Name)
                    or node.func.id not in allowed_functions
                    or node.keywords
                ):
                    raise ExpressionError("その関数呼び出しは使えません")

    def _checked_operator(self, function):
        def calculate(left: Number, right: Number) -> Number:
            result = function(left, right)
            self._check_size(result)
            return result

        return calculate

    def _power(self, left: Number, right: Number) -> Number:
        if not is_integer(right):
            raise ExpressionError("指数は整数にしてください")
        exponent = right.numerator
        if abs(exponent) > MAX_EXPONENT:
            raise ExpressionError(f"指数は±{MAX_EXPONENT}以内にしてください")
        if left == 0 and exponent < 0:
            raise ExpressionError("0を負の数乗にはできません")
        return left**exponent

    def _call(self, name: str, args: list[Number]) -> Number:
        if name == "sqrt" and len(args) == 1:
            return sqrt_fn(args[0])
        if name == "fact" and len(args) == 1:
            n = self._natural(args[0], "階乗")
            if n > MAX_FACTORIAL:
                raise ExpressionError(f"階乗は{MAX_FACTORIAL}以下にしてください")
            return Fraction(math.factorial(n))
        if name in {"perm", "comb"} and len(args) == 2:
            n = self._natural(args[0], "P/C")
            r = self._natural(args[1], "P/C")
            if n > MAX_FACTORIAL or r > n:
                raise ExpressionError(f"0 ≤ r ≤ n ≤ {MAX_FACTORIAL} にしてください")
            fn = math.perm if name == "perm" else math.comb
            return Fraction(fn(n, r))
        if name == "log" and len(args) == 2:
            base = self._positive_float(args[0], "logの底")
            argument = self._positive_float(args[1], "logの真数")
            if abs(base - 1.0) < 1e-15:
                raise ExpressionError("logの底を1にはできません")
            raw = math.log(argument, base)
            nearest = round(raw)
            if abs(raw - nearest) < 1e-12:
                return Fraction(nearest)
            return Fraction.from_float(raw).limit_denominator(10**9)
        expected = {"sqrt": 1, "fact": 1, "perm": 2, "comb": 2, "log": 2}
        if name in expected:
            raise ExpressionError(f"{name} の引数は{expected[name]}個必要です")
        raise ExpressionError("その関数は使えません")

    @staticmethod
    def _natural(value: Number, label: str) -> int:
        if not is_integer(value) or value < 0:
            raise ExpressionError(f"{label}には0以上の整数を使ってください")
        return value.numerator

    @staticmethod
    def _positive_float(value: Number, label: str) -> float:
        result = float(value)
        if result <= 0:
            raise ExpressionError(f"{label}は正の数にしてください")
        return result

    @staticmethod
    def _check_size(value: Number) -> None:
        if isinstance(value, Fraction):
            if value.numerator.bit_length() > MAX_BITS or value.denominator.bit_length() > MAX_BITS:
                raise ExpressionError("計算結果が大きすぎます")
        elif isinstance(value, Root) and value.radicand.bit_length() > MAX_BITS:
            raise ExpressionError("計算結果が大きすぎます")
