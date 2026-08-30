"""Mutable puzzle state, kept independent from tkinter for easy testing."""

from __future__ import annotations

import random
from dataclasses import dataclass
from fractions import Fraction

from math_engine import Number, approximately_equal


@dataclass(frozen=True)
class Element:
    key: str
    value: Number


@dataclass(frozen=True)
class Snapshot:
    elements: tuple[Element, ...]
    expression: str
    display_expression: str


class GameState:
    def __init__(self) -> None:
        self.elements: list[Element] = []
        self.target = 10
        self.history: list[Snapshot] = []
        self._initial_elements: tuple[Element, ...] = ()
        self._next_id = 0

    def new_game(self, count: int, target_min: int, target_max: int) -> None:
        if not 2 <= count <= 8:
            raise ValueError("要素数は2〜8にしてください")
        if target_min < 1 or target_max < target_min:
            raise ValueError("目標値は1以上で、最小値≦最大値にしてください")
        self._next_id = 0
        self.elements = [self._new_element(Fraction(random.randint(1, 13))) for _ in range(count)]
        self.target = random.randint(target_min, target_max)
        self.history.clear()
        self._initial_elements = tuple(self.elements)

    def apply_result(
        self,
        result: Number,
        used_keys: set[str],
        expression: str,
        display_expression: str,
    ) -> None:
        current_keys = {element.key for element in self.elements}
        if not used_keys or not used_keys <= current_keys:
            raise ValueError("現在使えない要素が含まれています")
        self.history.append(Snapshot(tuple(self.elements), expression, display_expression))
        self.elements = [element for element in self.elements if element.key not in used_keys]
        self.elements.append(self._new_element(result))

    def undo(self) -> Snapshot | None:
        if not self.history:
            return None
        snapshot = self.history.pop()
        self.elements = list(snapshot.elements)
        return snapshot

    def reset(self) -> None:
        self.elements = list(self._initial_elements)
        self.history.clear()

    def can_check(self) -> bool:
        return len(self.elements) == 1

    def is_solved(self) -> bool:
        return self.can_check() and approximately_equal(self.elements[0].value, self.target)

    def values(self) -> dict[str, Number]:
        return {element.key: element.value for element in self.elements}

    def _new_element(self, value: Number) -> Element:
        element = Element(f"e{self._next_id}", value)
        self._next_id += 1
        return element
