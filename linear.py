"""Двоичные линейные коды и синдромное декодирование."""

from collections import deque
from dataclasses import dataclass
from fractions import Fraction
from math import comb
from random import Random
import re


MAX_CHECKS = 16


def probability(value: str, *, upper: Fraction = Fraction(1, 2)) -> Fraction:
    if not re.fullmatch(r"[+-]?(?:[0-9]+/[0-9]+|[0-9]+(?:\.[0-9]*)?|\.[0-9]+)", value):
        raise ValueError("ожидается обыкновенная дробь или десятичное число с точкой")
    result = Fraction(value)
    if not 0 < result < upper:
        raise ValueError(f"требуется вероятность в интервале (0, {upper})")
    return result


def bits(value: int, width: int) -> str:
    """Координата i хранится в бите 2**i и печатается слева направо."""
    return format(value, f"0{width}b")[::-1]


def parse_bits(value: str, width: int) -> int:
    if len(value) != width or set(value) - {"0", "1"}:
        raise ValueError(f"ожидается двоичная строка длины {width}")
    return int(value[::-1], 2)


def set_positions(word: int):
    while word:
        lowest_bit = word & -word
        yield lowest_bit.bit_length() - 1
        word ^= lowest_bit


def syndrome(word: int, columns: tuple[int, ...]) -> int:
    result = 0
    for position in set_positions(word):
        result ^= columns[position]
    return result


def syndrome_leaders(columns: tuple[int, ...], r: int) -> list[int]:
    """Минимальные лидеры в исходных координатах произвольной H ранга r."""
    if not 1 <= r <= MAX_CHECKS:
        raise ValueError(f"число проверок должно быть от 1 до {MAX_CHECKS}")
    size = 1 << r
    if any(not 0 <= column < size for column in columns):
        raise ValueError("столбец H выходит за пределы r битов")

    # Нулевой столбец не сокращает путь. Среди равных столбцов берём первый.
    steps = {}
    for position, column in enumerate(columns):
        if column:
            steps.setdefault(column, 1 << position)

    leaders = [-1] * size
    leaders[0] = 0
    pending = deque([0])
    missing = size - 1
    while pending and missing:
        current = pending.popleft()
        for column, bit in steps.items():
            neighbor = current ^ column
            if leaders[neighbor] == -1:
                leaders[neighbor] = leaders[current] ^ bit
                pending.append(neighbor)
                missing -= 1
    if missing:
        raise ValueError("проверочная матрица H не имеет полного строчного ранга")
    return leaders


def minimum_distance(columns: tuple[int, ...], r: int) -> int:
    """Минимальный вес непустого поднабора столбцов с XOR, равным нулю."""
    unreachable = len(columns) + 1
    distance = unreachable
    weights = [unreachable] * (1 << r)
    weights[0] = 0
    for column in columns:
        # Добавив текущий столбец к предыдущему поднабору с таким же XOR,
        # получаем непустой поднабор с нулевым синдромом.
        distance = min(distance, weights[column] + 1)
        if distance == 1:
            break
        next_weights = weights.copy()
        for current, weight in enumerate(weights):
            neighbor = current ^ column
            if weight + 1 < next_weights[neighbor]:
                next_weights[neighbor] = weight + 1
        weights = next_weights
    return distance


def check_dimensions(n: int, k: int) -> None:
    if not 1 <= k < n:
        raise ValueError("требуется 1 ≤ k < n")
    if n - k > MAX_CHECKS:
        raise ValueError(f"число проверок n − k превышает {MAX_CHECKS}")


@dataclass(frozen=True)
class LinearCode:
    n: int
    rows: tuple[int, ...]

    @classmethod
    def from_rows(cls, rows: list[str]) -> "LinearCode":
        if not rows:
            raise ValueError("порождающая матрица пуста")
        n, k = len(rows[0]), len(rows)
        check_dimensions(n, k)
        packed = tuple(parse_bits(row, n) for row in rows)
        mask = (1 << k) - 1
        if any(row & mask != 1 << i for i, row in enumerate(packed)):
            raise ValueError("левый блок порождающей матрицы должен быть I_k")
        return cls(n, packed)

    @classmethod
    def random(cls, n: int, k: int, seed: int) -> "LinearCode":
        check_dimensions(n, k)
        rng = Random(seed)
        rows = tuple((1 << i) | (rng.getrandbits(n - k) << k) for i in range(k))
        return cls(n, rows)

    @property
    def k(self) -> int:
        return len(self.rows)

    @property
    def r(self) -> int:
        return self.n - self.k

    def check_columns(self) -> tuple[int, ...]:
        return tuple(row >> self.k for row in self.rows) + tuple(1 << i for i in range(self.r))

    def encode(self, message: int) -> int:
        return syndrome(message, self.rows)


def leader_spectrum(leaders: list[int], n: int) -> list[int]:
    counts = [0] * (n + 1)
    for leader in leaders:
        counts[leader.bit_count()] += 1
    return counts


def error_probability(spectrum: list[int], p: Fraction) -> Fraction:
    n = len(spectrum) - 1
    a, b = p.numerator, p.denominator
    success = sum(count * a**i * (b - a)**(n - i)
                  for i, count in enumerate(spectrum) if count)
    return 1 - Fraction(success, b**n)


def distance_bounds(n: int, r: int) -> tuple[int, int, int]:
    size = 1 << r
    volume = 0
    for radius in range(n + 1):
        volume += comb(n, radius)
        if volume > size:
            break

    guarantee = 2
    volume = 1
    for distance in range(3, n + 1):
        volume += comb(n - 1, distance - 2)
        if volume >= size:
            break
        guarantee = distance
    return 2 * (radius - 1) + 2, r + 1, guarantee


def channel_error(n: int, p: Fraction, rng: Random) -> int:
    numerator, denominator = p.numerator, p.denominator
    error = 0
    for position in range(n):
        if rng.randrange(denominator) < numerator:
            error |= 1 << position
    return error
