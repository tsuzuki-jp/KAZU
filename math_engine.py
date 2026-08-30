"""Exact-ish numeric types used by the Make Number game.

Rational arithmetic is always performed with fractions.Fraction.  Simple
quadratic surds are represented by Root.  Operations which leave that small
number system (for example sqrt(2) + sqrt(3)) deliberately fall back to a
high precision rational approximation.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from math import isqrt
from typing import TypeAlias, Union


Number: TypeAlias = Union[Fraction, "Root"]
APPROX_DENOMINATOR = 10**9


def _as_fraction(value: int | Fraction) -> Fraction:
    return value if isinstance(value, Fraction) else Fraction(value)


def _approx(value: float) -> Fraction:
    return Fraction.from_float(value).limit_denominator(APPROX_DENOMINATOR)


def _square_free(value: int) -> tuple[int, int]:
    """Return (outside, inside) such that sqrt(value)=outside*sqrt(inside)."""
    if value < 0:
        raise ValueError("負の数の平方根は扱えません")
    if value == 0:
        return 0, 1
    outside = 1
    inside = value
    factor = 2
    while factor * factor <= inside:
        square = factor * factor
        while inside % square == 0:
            outside *= factor
            inside //= square
        factor += 1
    return outside, inside


@dataclass(frozen=True)
class Root:
    """A quadratic surd represented as coefficient * sqrt(radicand)."""

    coefficient: Fraction
    radicand: int

    def __post_init__(self) -> None:
        coefficient = _as_fraction(self.coefficient)
        outside, inside = _square_free(self.radicand)
        object.__setattr__(self, "coefficient", coefficient * outside)
        object.__setattr__(self, "radicand", inside)

    def __float__(self) -> float:
        return float(self.coefficient) * (self.radicand**0.5)

    def __neg__(self) -> "Root":
        return Root(-self.coefficient, self.radicand)

    def __add__(self, other: object) -> Number:
        if isinstance(other, Root) and self.radicand == other.radicand:
            return _normalise_root(self.coefficient + other.coefficient, self.radicand)
        if isinstance(other, (int, Fraction, Root)):
            return _approx(float(self) + float(other))
        return NotImplemented

    def __radd__(self, other: object) -> Number:
        return self + other

    def __sub__(self, other: object) -> Number:
        if isinstance(other, Root) and self.radicand == other.radicand:
            return _normalise_root(self.coefficient - other.coefficient, self.radicand)
        if isinstance(other, (int, Fraction, Root)):
            return _approx(float(self) - float(other))
        return NotImplemented

    def __rsub__(self, other: object) -> Number:
        if isinstance(other, (int, Fraction, Root)):
            return (-self) + other
        return NotImplemented

    def __mul__(self, other: object) -> Number:
        if isinstance(other, Root):
            return _scale(sqrt_fn(self.radicand * other.radicand), self.coefficient * other.coefficient)
        if isinstance(other, (int, Fraction)):
            return _normalise_root(self.coefficient * other, self.radicand)
        return NotImplemented

    def __rmul__(self, other: object) -> Number:
        return self * other

    def __truediv__(self, other: object) -> Number:
        if isinstance(other, Root):
            if other.coefficient == 0:
                raise ZeroDivisionError("0では割れません")
            # sqrt(a)/sqrt(b) = sqrt(a*b)/b
            factor = self.coefficient / (other.coefficient * other.radicand)
            return _scale(sqrt_fn(self.radicand * other.radicand), factor)
        if isinstance(other, (int, Fraction)):
            if other == 0:
                raise ZeroDivisionError("0では割れません")
            return _normalise_root(self.coefficient / other, self.radicand)
        return NotImplemented

    def __rtruediv__(self, other: object) -> Number:
        if self.coefficient == 0:
            raise ZeroDivisionError("0では割れません")
        if isinstance(other, (int, Fraction)):
            # x/(c*sqrt(r)) = x*sqrt(r)/(c*r)
            return _normalise_root(_as_fraction(other) / (self.coefficient * self.radicand), self.radicand)
        if isinstance(other, Root):
            return other / self
        return NotImplemented

    def __pow__(self, exponent: object) -> Number:
        if isinstance(exponent, Fraction) and exponent.denominator != 1:
            return _approx(float(self) ** float(exponent))
        if isinstance(exponent, (int, Fraction)):
            power = int(exponent)
            if power == 0:
                return Fraction(1)
            if power < 0:
                return Fraction(1) / (self ** -power)
            coefficient = self.coefficient**power
            if power % 2 == 0:
                return coefficient * (self.radicand ** (power // 2))
            return _normalise_root(
                coefficient * (self.radicand ** (power // 2)), self.radicand
            )
        return NotImplemented

    def __str__(self) -> str:
        if self.coefficient == 0:
            return "0"
        sign = "-" if self.coefficient < 0 else ""
        absolute = abs(self.coefficient)
        if absolute == 1:
            coefficient = ""
        elif absolute.denominator == 1:
            coefficient = str(absolute.numerator)
        else:
            coefficient = f"({absolute.numerator}/{absolute.denominator})"
        return f"{sign}{coefficient}√{self.radicand}"


def _normalise_root(coefficient: Fraction, radicand: int) -> Number:
    root = Root(_as_fraction(coefficient), radicand)
    if root.coefficient == 0:
        return Fraction(0)
    if root.radicand == 1:
        return root.coefficient
    return root


def _scale(value: Number, factor: Fraction) -> Number:
    return value * factor


def sqrt_fn(value: int | Fraction | Root) -> Number:
    """Return an exact square root when it fits Fraction/Root."""
    if isinstance(value, Root):
        if float(value) < 0:
            raise ValueError("負の数の平方根は扱えません")
        return _approx(float(value) ** 0.5)
    fraction = _as_fraction(value)
    if fraction < 0:
        raise ValueError("負の数の平方根は扱えません")
    numerator_root = isqrt(fraction.numerator)
    denominator_root = isqrt(fraction.denominator)
    if numerator_root**2 == fraction.numerator and denominator_root**2 == fraction.denominator:
        return Fraction(numerator_root, denominator_root)
    # sqrt(n/d) = sqrt(n*d)/d
    return _normalise_root(Fraction(1, fraction.denominator), fraction.numerator * fraction.denominator)


def format_number(value: Number | int) -> str:
    if isinstance(value, Root):
        return str(value)
    fraction = _as_fraction(value)
    if fraction.denominator == 1:
        return str(fraction.numerator)
    return f"{fraction.numerator}/{fraction.denominator}"


def is_integer(value: Number) -> bool:
    return isinstance(value, Fraction) and value.denominator == 1


def approximately_equal(value: Number, target: int, tolerance: float = 1e-9) -> bool:
    if isinstance(value, Fraction):
        return value == target
    return abs(float(value) - target) <= tolerance
