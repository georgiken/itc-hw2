# Начало фрагмента, сгенерированного Codex.
"""Арифметика двоичных многочленов и полей GF(2^m)."""

from math import gcd


def polynomial_remainder(value: int, divisor: int) -> int:
    if divisor == 0:
        raise ZeroDivisionError("деление на нулевой многочлен")
    while value.bit_length() >= divisor.bit_length():
        value ^= divisor << (value.bit_length() - divisor.bit_length())
    return value


def polynomial_text(value: int) -> str:
    terms = []
    for degree in range(value.bit_length() - 1, -1, -1):
        if value & (1 << degree):
            terms.append("1" if degree == 0 else "x" if degree == 1 else f"x^{degree}")
    return " + ".join(terms) or "0"


class BinaryField:
    def __init__(self, m: int, modulus: int):
        if not 3 <= m <= 10:
            raise ValueError("требуется 3 ≤ m ≤ 10")
        if type(modulus) is not int or modulus < 0 or modulus.bit_length() != m + 1:
            raise ValueError(f"многочлен должен иметь степень {m}")

        # У приводимого многочлена есть ненулевой монический делитель
        # степени не выше половины степени самого многочлена.
        for divisor in range(2, 1 << (m // 2 + 1)):
            if polynomial_remainder(modulus, divisor) == 0:
                raise ValueError("многочлен приводим над GF(2)")

        self.m = m
        self.modulus = modulus
        self.order = (1 << m) - 1
        self.powers = []
        self.logs = [-1] * (1 << m)
        value = 1
        for exponent in range(self.order):
            if self.logs[value] != -1:
                raise ValueError("корень неприводимого многочлена не примитивен")
            self.logs[value] = exponent
            self.powers.append(value)
            value <<= 1
            if value & (1 << m):
                value ^= modulus

    def multiply(self, left: int, right: int) -> int:
        if left == 0 or right == 0:
            return 0
        return self.powers[(self.logs[left] + self.logs[right]) % self.order]

    def divide(self, left: int, right: int) -> int:
        if right == 0:
            raise ZeroDivisionError("деление на нуль")
        if left == 0:
            return 0
        return self.powers[(self.logs[left] - self.logs[right]) % self.order]

    def square_root(self, value: int) -> int:
        return self.powers[(self.logs[value] * (1 << (self.m - 1))) % self.order] if value else 0

    def multiplicative_order(self, value: int) -> int:
        if value == 0:
            raise ValueError("порядок нуля не определён")
        return self.order // gcd(self.order, self.logs[value])
# Конец фрагмента, сгенерированного Codex.
