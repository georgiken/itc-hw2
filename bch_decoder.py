# Начало фрагмента, сгенерированного Codex.
"""Синдромное декодирование одиночного блока БЧХ."""

from dataclasses import dataclass

from bch import BCHCode
from field import BinaryField, polynomial_remainder
from linear import set_positions


def syndromes(word: int, code: BCHCode) -> tuple[int, ...]:
    """Значения y(α), …, y(α^(2t))."""
    rest = polynomial_remainder(word, code.generator)
    return _syndromes_from_remainder(rest, code)


def _syndromes_from_remainder(rest: int, code: BCHCode) -> tuple[int, ...]:
    field = code.field
    positions = tuple(set_positions(rest))
    values = []
    for exponent in range(1, 2 * code.t + 1):
        if exponent % 2:
            value = 0
            for position in positions:
                value ^= field.powers[exponent * position % code.n]
        else:
            # Двоичные коэффициенты дают S_(2j) = S_j².
            half = values[exponent // 2 - 1]
            value = field.multiply(half, half)
        values.append(value)
    return tuple(values)


def solve_recurrence(
    sequence: tuple[int, ...], length: int, field: BinaryField
) -> tuple[int, ...] | None:
    """Решает систему для заданного L. Свободные переменные равны нулю."""
    rows = [
        [sequence[j - i] for i in range(1, length + 1)] + [sequence[j]]
        for j in range(length, len(sequence))
    ]
    pivots = []
    for column in range(length):
        rank = len(pivots)
        pivot = next((i for i in range(rank, len(rows)) if rows[i][column]), None)
        if pivot is None:
            continue
        rows[rank], rows[pivot] = rows[pivot], rows[rank]
        pivot_row = rows[rank]
        for row in rows[rank + 1:]:
            if row[column]:
                factor = field.divide(row[column], pivot_row[column])
                for i in range(column, length + 1):
                    row[i] ^= field.multiply(factor, pivot_row[i])
        pivots.append(column)

    if any(row[-1] for row in rows[len(pivots):]):
        return None

    coefficients = [0] * length
    for row, column in reversed(list(zip(rows, pivots))):
        value = row[-1]
        for i in range(column + 1, length):
            value ^= field.multiply(row[i], coefficients[i])
        coefficients[column] = field.divide(value, row[column])
    return tuple(coefficients)


def shortest_recurrence(
    sequence: tuple[int, ...], limit: int, field: BinaryField
) -> tuple[int, ...] | None:
    for length in range(limit + 1):
        coefficients = solve_recurrence(sequence, length, field)
        if coefficients is not None:
            return coefficients
    return None


def error_positions(coefficients: tuple[int, ...], field: BinaryField) -> tuple[int, ...]:
    """Ищет корни монического локатора Λ среди α^i."""
    if not coefficients:
        return ()
    positions = []
    for position, root in enumerate(field.powers):
        value = 1
        for coefficient in coefficients:
            value = field.multiply(value, root) ^ coefficient
        if value == 0:
            positions.append(position)
    return tuple(positions)


@dataclass(frozen=True)
class BlockDecode:
    status: str
    corrected: int | None = None
    error: int | None = None
    reason: str | None = None


def decode_block(received: int, code: BCHCode) -> BlockDecode:
    if not 0 <= received < 1 << code.n:
        raise ValueError(f"принятый вектор должен помещаться в N={code.n} бит")

    rest = polynomial_remainder(received, code.generator)
    if rest == 0:
        return BlockDecode("без изменений", corrected=received, error=0)

    values = _syndromes_from_remainder(rest, code)
    coefficients = shortest_recurrence(values, code.t, code.field)
    if coefficients is None:
        return BlockDecode("отказ", reason="нет совместной системы при L ≤ t")

    positions = error_positions(coefficients, code.field)
    if len(positions) != len(coefficients):
        return BlockDecode("отказ", reason="число корней локатора отличается от L")

    error = sum(1 << i for i in positions)
    corrected = received ^ error
    if polynomial_remainder(corrected, code.generator):
        return BlockDecode("отказ", reason="исправленное слово не делится на g(x)")
    return BlockDecode("исправлено", corrected=corrected, error=error)
# Конец фрагмента, сгенерированного Codex.
