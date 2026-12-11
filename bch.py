# Начало фрагмента, сгенерированного Codex.
"""Построение двоичных примитивных кодов БЧХ в узком смысле."""

from dataclasses import dataclass

from field import BinaryField, polynomial_remainder


def binary_product(left: int, right: int) -> int:
    result = 0
    while right:
        if right & 1:
            result ^= left
        left <<= 1
        right >>= 1
    return result


def cyclotomic_class(exponent: int, length: int) -> tuple[int, ...]:
    orbit = [exponent]
    current = 2 * exponent % length
    while current != exponent:
        orbit.append(current)
        current = 2 * current % length
    return tuple(orbit)


def minimal_polynomial(field: BinaryField, orbit: tuple[int, ...]) -> int:
    coefficients = [1]
    for exponent in orbit:
        root = field.powers[exponent]
        updated = [0] * (len(coefficients) + 1)
        for i, coefficient in enumerate(coefficients):
            updated[i] ^= field.multiply(coefficient, root)
            updated[i + 1] ^= coefficient
        coefficients = updated
    if any(coefficient not in (0, 1) for coefficient in coefficients):
        raise ValueError("коэффициенты минимального многочлена должны лежать в GF(2)")
    return sum(coefficient << i for i, coefficient in enumerate(coefficients))


@dataclass(frozen=True)
class RootClass:
    exponent: int
    orbit: tuple[int, ...]
    polynomial: int
    first_exponent: int


@dataclass(frozen=True)
class BCHCode:
    field: BinaryField
    t: int
    generator: int

    @property
    def n(self) -> int:
        return self.field.order

    @property
    def r(self) -> int:
        return self.generator.bit_length() - 1

    @property
    def k(self) -> int:
        return self.n - self.r

    def encode(self, message: int) -> int:
        if not 0 <= message < 1 << self.k:
            raise ValueError(f"сообщение должно содержать K={self.k} бит")
        shifted = message << self.r
        word = shifted ^ polynomial_remainder(shifted, self.generator)
        if polynomial_remainder(word, self.generator):
            raise ValueError("кодовое слово не делится на g(x)")
        return word

    def weight_spectrum(self) -> list[int]:
        if self.k > 21:
            raise ValueError("весовой спектр вычисляется только при K ≤ 21")
        basis = [self.encode(1 << i) for i in range(self.k)]
        counts = [0] * (self.n + 1)
        counts[0] = 1
        word = 0
        for i in range(1, 1 << self.k):
            # В последовательности Грея меняется только бит при младшей единице i.
            position = (i & -i).bit_length() - 1
            word ^= basis[position]
            counts[word.bit_count()] += 1
        return counts


def build_code(field: BinaryField, t: int) -> tuple[BCHCode, list[RootClass]]:
    if not 1 <= t or 2 * t >= field.order:
        raise ValueError(f"требуется 1 ≤ t и 2t < {field.order}")
    by_exponent = {}
    classes = []
    generator = 1
    for exponent in range(1, 2 * t, 2):
        if exponent in by_exponent:
            previous = by_exponent[exponent]
            root_class = RootClass(exponent, previous.orbit, previous.polynomial, previous.exponent)
        else:
            orbit = cyclotomic_class(exponent, field.order)
            polynomial = minimal_polynomial(field, orbit)
            root_class = RootClass(exponent, orbit, polynomial, exponent)
            for power in orbit:
                by_exponent[power] = root_class
            # Различные минимальные многочлены неприводимы и взаимно просты.
            generator = binary_product(generator, polynomial)
        classes.append(root_class)

    code = BCHCode(field, t, generator)
    if code.k < 1:
        raise ValueError(f"размерность кода K={code.k} меньше 1")
    return code, classes
# Конец фрагмента, сгенерированного Codex.
