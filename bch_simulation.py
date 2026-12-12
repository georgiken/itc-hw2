# Начало фрагмента, сгенерированного Codex.
"""Измерение качества декодеров БЧХ на общих принятых блоках."""

from argparse import Namespace
from fractions import Fraction
from math import comb, sqrt
from random import Random
import sys
from time import perf_counter

from bch import BCHCode
from bch_decoder import decode_block
from cli_bch import load_code
from field import polynomial_remainder
from linear import MAX_CHECKS, channel_error, probability, syndrome_leaders


def remainder_columns(code: BCHCode) -> tuple[int, ...]:
    columns = []
    rest = 1
    for _ in range(code.n):
        columns.append(rest)
        rest = polynomial_remainder(rest << 1, code.generator)
    return tuple(columns)


def tail_probability(n: int, t: int, p: Fraction) -> Fraction:
    a, b = p.numerator, p.denominator
    numerator = sum(comb(n, weight) * a**weight * (b - a)**(n - weight)
                    for weight in range(t + 1, n + 1))
    return Fraction(numerator, b**n)


def show_frequency(label: str, count: int, blocks: int, *, reference: Fraction | None = None) -> None:
    frequency = Fraction(count, blocks)
    estimate = frequency if reference is None else reference
    standard_error = sqrt(estimate * (1 - estimate) / blocks)
    print(f"{label}: {count}/{blocks} = {float(frequency):.12g}, SE={standard_error:.12g}")


def simulate(args: Namespace) -> None:
    start = perf_counter()
    blocks = args.simulate
    if blocks < 1:
        raise ValueError("требуется B ≥ 1")
    code = load_code(args.simulation_code)
    p = probability(args.simulation_p)
    rng = Random(args.simulation_seed)
    leaders = syndrome_leaders(remainder_columns(code), code.r) if code.r <= MAX_CHECKS else None

    successes = refusals = miscorrections = table_failures = heavy_errors = disagreements = 0
    for _ in range(blocks):
        sent = code.encode(rng.getrandbits(code.k))
        error = channel_error(code.n, p, rng)
        received = sent ^ error
        result = decode_block(received, code)
        if result.corrected is None:
            refusals += 1
        elif result.corrected != sent:
            miscorrections += 1
        else:
            successes += 1

        too_many_errors = error.bit_count() > code.t
        heavy_errors += too_many_errors
        disagreements += (result.corrected != sent) != too_many_errors
        if leaders is not None:
            rest = polynomial_remainder(received, code.generator)
            table_failures += (received ^ leaders[rest]) != sent

    exact = tail_probability(code.n, code.t, p)
    print(f"N={code.n} K={code.k} t={code.t} B={blocks} p={p} seed={args.simulation_seed}")
    show_frequency("Успех БЧХ", successes, blocks, reference=1 - exact)
    show_frequency("Отказ БЧХ", refusals, blocks)
    show_frequency("Ложное исправление БЧХ", miscorrections, blocks)
    show_frequency("Неуспех БЧХ", refusals + miscorrections, blocks, reference=exact)
    print(f"Точная Pr[wt(e) > t]: {exact} ≈ {float(exact):.12g}")
    print(f"Блоков с wt(e) > t: {heavy_errors}/{blocks}")
    print(f"Поблочная проверка неуспеха: несовпадений {disagreements} из {blocks}")
    if leaders is None:
        print(f"Таблица синдромов: N − K={code.r} > {MAX_CHECKS}")
    else:
        show_frequency("Ошибка по таблице синдромов", table_failures, blocks)
    print(f"Время симуляции: {perf_counter() - start:.6f} с", file=sys.stderr)
    if disagreements:
        raise ValueError("поблочная проверка неуспеха обнаружила несовпадения")
# Конец фрагмента, сгенерированного Codex.
