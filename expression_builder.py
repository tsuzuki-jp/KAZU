"""Button-oriented expression builder.

The builder deliberately has no free-form text entry.  This prevents adjacent
element buttons from becoming a multi-digit literal and keeps expressions in
the evaluator's small, safe grammar.
"""

from __future__ import annotations


class ExpressionBuilder:
    def __init__(self) -> None:
        self.internal = ""
        self.display = ""
        self.expect_operand = True
        self.open_parentheses = 0

    @property
    def complete(self) -> bool:
        return bool(self.internal) and not self.expect_operand and self.open_parentheses == 0

    def clear(self) -> None:
        self.internal = ""
        self.display = ""
        self.expect_operand = True
        self.open_parentheses = 0

    def restore(self, internal: str, display: str) -> None:
        self.internal = internal
        self.display = display
        # Snapshots are made only when an expression is complete.
        self.expect_operand = False if internal else True
        self.open_parentheses = 0

    def add_element(self, key: str, label: str) -> bool:
        if not self.expect_operand:
            return False
        self.internal += key
        self.display += label
        self.expect_operand = False
        return True

    def add_operator(self, internal: str, display: str) -> bool:
        if self.expect_operand:
            # A leading minus, or a minus directly after another operator, is unary.
            if internal == "-":
                self.internal += "-"
                self.display += "−"
                return True
            return False
        self.internal += f" {internal} "
        self.display += f" {display} "
        self.expect_operand = True
        return True

    def open_parenthesis(self) -> bool:
        if not self.expect_operand:
            return False
        self.internal += "("
        self.display += "("
        self.open_parentheses += 1
        return True

    def close_parenthesis(self) -> bool:
        if self.expect_operand or self.open_parentheses <= 0:
            return False
        self.internal += ")"
        self.display += ")"
        self.open_parentheses -= 1
        return True

    def add_comma(self) -> bool:
        if self.expect_operand or self.open_parentheses <= 0:
            return False
        self.internal += ", "
        self.display += ", "
        self.expect_operand = True
        return True

    def square_root(self) -> bool:
        if self.complete:
            self.internal = f"sqrt({self.internal})"
            self.display = f"√({self.display})"
            return True
        if self.expect_operand:
            self.internal += "sqrt("
            self.display += "√("
            self.open_parentheses += 1
            return True
        return False

    def factorial(self) -> bool:
        if not self.complete:
            return False
        self.internal = f"fact({self.internal})"
        self.display = f"({self.display})!"
        return True

    def binary_function(self, function: str, label: str) -> bool:
        """Turn a complete LHS into function(LHS, ...), ready for the RHS."""
        if not self.complete:
            return False
        self.internal = f"{function}({self.internal}, "
        self.display = f"{label}({self.display}, "
        self.open_parentheses = 1
        self.expect_operand = True
        return True
