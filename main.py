"""Неинтерактивный запуск заданий ДЗ №2."""

import argparse
from fractions import Fraction
import json
from math import comb, log2
from pathlib import Path
from random import Random
import re
import sys
from time import perf_counter

# Начало фрагмента, сгенерированного Codex для задачи 2.2.
from cli_bch import add_commands as add_bch_commands
# Конец фрагмента, сгенерированного Codex для задачи 2.2.
# Начало фрагмента, сгенерированного Codex для задачи 2.3.
import cli_decoder
# Конец фрагмента, сгенерированного Codex для задачи 2.3.
from linear import (
    MAX_CHECKS, LinearCode, bits, channel_error, distance_bounds, error_probability,
    leader_spectrum, minimum_distance, parse_bits, syndrome, syndrome_leaders,
)


VARIANT = 6


def probability(value: str, *, upper: Fraction = Fraction(1, 2)) -> Fraction:
    if not re.fullmatch(r"[+-]?(?:[0-9]+/[0-9]+|[0-9]+(?:\.[0-9]*)?|\.[0-9]+)", value):
        raise ValueError("ожидается обыкновенная дробь или десятичное число с точкой")
    result = Fraction(value)
    if not 0 < result < upper:
        raise ValueError(f"требуется вероятность в интервале (0, {upper})")
    return result


def decimal(value: Fraction) -> str:
    return f"{float(value):.12g}"


def save_code(path: Path, code: LinearCode, p: Fraction) -> None:
    data = {"p": str(p), "G": [bits(row, code.n) for row in code.rows]}
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def load_code(path: Path) -> tuple[LinearCode, Fraction]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("p"), str):
        raise ValueError("в описании кода ожидается строковое поле p")
    rows = data.get("G")
    if not isinstance(rows, list) or not all(isinstance(row, str) for row in rows):
        raise ValueError("в описании кода ожидается массив двоичных строк G")
    return LinearCode.from_rows(rows), probability(data["p"])


def read_word(path: Path, width: int) -> int:
    return parse_bits(path.read_text(encoding="utf-8").strip(), width)


def build(args: argparse.Namespace) -> None:
    start = perf_counter()
    p = probability(args.p)
    if args.matrix is not None:
        if args.k is not None or args.seed is not None:
            raise ValueError("для матрицы из файла параметры --k и --seed не нужны")
        code = LinearCode.from_rows(args.matrix.read_text(encoding="utf-8").splitlines())
    else:
        if args.k is None or args.seed is None:
            raise ValueError("вместе с --n укажите --k и --seed")
        code = LinearCode.random(args.n, args.k, args.seed)
    columns = code.check_columns()
    leaders = syndrome_leaders(columns, code.r)
    spectrum = leader_spectrum(leaders, code.n)
    distance = minimum_distance(columns, code.r)
    error = error_probability(spectrum, p)
    hamming, singleton, vg = distance_bounds(code.n, code.r)
    save_code(args.out, code, p)

    print(f"n={code.n} k={code.k} r={code.r} p={p}")
    print(f"d={distance} t={(distance - 1) // 2}")
    print("G:")
    for row in code.rows:
        print(bits(row, code.n))
    print("H:")
    for i in range(code.r):
        print("".join(str((column >> i) & 1) for column in columns))
    print(f"Спектр лидеров (индекс = вес): {spectrum}")
    print(f"Сумма спектра: {sum(spectrum)} = 2^{code.r}")
    print(f"P ошибки: {error} ≈ {decimal(error)}")
    print(f"Верхние границы d: Хэмминг {hamming}, Синглтон {singleton}")
    print(f"Варшамов–Гильберт: существует код с d ≥ {vg}")
    if args.leaders:
        print("Синдром → лидер:")
        for value in range(len(leaders)):
            index = int(bits(value, code.r), 2)
            print(f"{bits(index, code.r)} → {bits(leaders[index], code.n)}")
    print(f"Время построения: {perf_counter() - start:.6f} с", file=sys.stderr)


def transmit(args: argparse.Namespace) -> None:
    code, _ = load_code(args.code)
    message = read_word(args.message, code.k)
    sent = code.encode(message)
    if args.p is not None:
        if args.seed is None:
            raise ValueError("для случайных ошибок укажите --seed")
        error = channel_error(code.n, probability(args.p), Random(args.seed))
    else:
        if args.seed is not None:
            raise ValueError("--seed применяется вместе с --p")
        error = read_word(args.error, code.n) if args.error is not None else 0
    received = bits(sent ^ error, code.n)
    if args.out is not None:
        args.out.write_text(received + "\n", encoding="utf-8")
    print(f"Кодовое слово: {bits(sent, code.n)}")
    print(f"Ошибки: {bits(error, code.n)}")
    print(f"Принятый вектор: {received}")


def decode(args: argparse.Namespace) -> None:
    code, _ = load_code(args.code)
    received = read_word(args.received, code.n)
    columns = code.check_columns()
    value = syndrome(received, columns)
    leader = syndrome_leaders(columns, code.r)[value]
    corrected = received ^ leader
    print(f"Синдром: {bits(value, code.r)}")
    print(f"Лидер: {bits(leader, code.n)}")
    print(f"Кодовое слово: {bits(corrected, code.n)}")
    print(f"Сообщение: {bits(corrected, code.n)[:code.k]}")


def capacity(p: Fraction) -> float:
    x = float(p)
    return 1 + x * log2(x) + (1 - x) * log2(1 - x) if x else 1.0


def search(args: argparse.Namespace) -> None:
    start = perf_counter()
    p = probability(args.p)
    epsilon = probability(args.epsilon, upper=Fraction(1))
    if args.n < 2:
        raise ValueError("требуется n ≥ 2")
    best = None
    print(f"n={args.n} p={p} epsilon={epsilon} seed={args.seed}")
    print("k | P ошибки (точно) | P ошибки (приближённо)")
    for k in range(args.n - 1, max(1, args.n - MAX_CHECKS) - 1, -1):
        code = LinearCode.random(args.n, k, args.seed)
        leaders = syndrome_leaders(code.check_columns(), code.r)
        error = error_probability(leader_spectrum(leaders, code.n), p)
        print(f"{k} | {error} | {decimal(error)}")
        if best is None and error <= epsilon:
            best = k
    if best is None:
        print("Среди построенных кодов нет подходящего.")
    else:
        rate = Fraction(best, args.n)
        limit = capacity(p)
        print(f"Наибольшее найденное k={best}")
        print(f"Скорость {rate} ≈ {decimal(rate)}, c(p) ≈ {limit:.12g}, разность k/n − c(p) ≈ {float(rate) - limit:.12g}")
    print(f"Время подбора скорости: {perf_counter() - start:.6f} с", file=sys.stderr)


def simulate(args: argparse.Namespace) -> None:
    if args.simulate < 1:
        raise ValueError("требуется T ≥ 1")
    code, stored_p = load_code(args.simulation_code)
    p = probability(args.simulation_p) if args.simulation_p is not None else stored_p
    columns = code.check_columns()
    leaders = syndrome_leaders(columns, code.r)
    rng = Random(args.simulation_seed)
    failures = 0
    for _ in range(args.simulate):
        message = rng.getrandbits(code.k)
        sent = code.encode(message)
        received = sent ^ channel_error(code.n, p, rng)
        corrected = received ^ leaders[syndrome(received, columns)]
        failures += corrected != sent
    frequency = Fraction(failures, args.simulate)
    exact = error_probability(leader_spectrum(leaders, code.n), p)
    print(f"T={args.simulate} p={p} seed={args.simulation_seed}")
    print(f"Ошибок: {failures}")
    print(f"Частота ошибки: {frequency} ≈ {decimal(frequency)}")
    print(f"P ошибки: {exact} ≈ {decimal(exact)}")
    print(f"Модуль отклонения: {decimal(abs(frequency - exact))}")


def prange_bound(args: argparse.Namespace) -> None:
    n, r, w = args.prange_bound
    if not 1 <= r < n or not 0 <= w <= r:
        raise ValueError("требуется 1 ≤ r < n и 0 ≤ w ≤ r")
    rows = 1 << r
    bound = Fraction(comb(n, w), comb(r, w))
    print(f"Строк в таблице: {rows}")
    print(f"Хранение лидеров: {n * rows} бит")
    print(f"Нижняя оценка A: {bound}")
    print(f"Условный показатель A·r²·n: {bound * r**2 * n}")


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(description=__doc__)
    root.add_argument("--variant", action="store_true", help="показать параметры варианта")
    tasks = root.add_subparsers(dest="task")
    task = tasks.add_parser("t1", help="2.1: линейный код")
    special = task.add_mutually_exclusive_group()
    special.add_argument("--simulate", type=int, metavar="T")
    special.add_argument("--prange-bound", nargs=3, type=int, metavar=("N", "R", "W"))
    task.add_argument("--code", dest="simulation_code", type=Path, metavar="CODE")
    task.add_argument("--seed", dest="simulation_seed", type=int, metavar="SEED")
    task.add_argument("--p", dest="simulation_p", metavar="P")
    modes = task.add_subparsers(dest="mode")
    mode = modes.add_parser("build", help="режим 1: построение кода")
    source = mode.add_mutually_exclusive_group(required=True)
    source.add_argument("--matrix", type=Path)
    source.add_argument("--n", type=int)
    mode.add_argument("--k", type=int)
    mode.add_argument("--seed", type=int)
    mode.add_argument("--p", required=True)
    mode.add_argument("--out", type=Path, required=True)
    mode.add_argument("--leaders", action="store_true", help="вывести всю таблицу синдромов")
    mode.set_defaults(action=build)

    mode = modes.add_parser("send", help="режим 2: кодирование и канал")
    mode.add_argument("code", type=Path)
    mode.add_argument("message", type=Path)
    error = mode.add_mutually_exclusive_group()
    error.add_argument("--error", type=Path)
    error.add_argument("--p")
    mode.add_argument("--seed", type=int)
    mode.add_argument("--out", type=Path)
    mode.set_defaults(action=transmit)

    mode = modes.add_parser("decode", help="режим 3: синдромное декодирование")
    mode.add_argument("code", type=Path)
    mode.add_argument("received", type=Path)
    mode.set_defaults(action=decode)

    mode = modes.add_parser("search", help="режим 4: подбор скорости")
    mode.add_argument("--n", type=int, required=True)
    mode.add_argument("--p", required=True)
    mode.add_argument("--epsilon", required=True)
    mode.add_argument("--seed", type=int, required=True)
    mode.set_defaults(action=search)
    # Начало фрагмента, сгенерированного Codex для задачи 2.2.
    add_bch_commands(tasks)
    # Конец фрагмента, сгенерированного Codex для задачи 2.2.
    # Начало фрагмента, сгенерированного Codex для задачи 2.3.
    cli_decoder.add_commands(tasks)
    # Конец фрагмента, сгенерированного Codex для задачи 2.3.
    return root


def main() -> None:
    cli = parser()
    args = cli.parse_args()
    try:
        if args.variant:
            if args.task is not None:
                raise ValueError("--variant используется отдельно")
            s = VARIANT
            r = 10 + s % 7
            n = 2 * r + 1 + s % 5
            m = 5 + s % 4
            p = (Fraction(1, 100), Fraction(1, 50), Fraction(1, 30), Fraction(1, 20))[3 - s % 4]
            t = 2 + s % 3
            print(f"s={s} n={n} k={n - r} r={r} m={m} N={(1 << m) - 1} "
                  f"p={p} t={t} delta={2 * t + 1} epsilon=1/{10**t}")
        elif args.task == "t1":
            simulation_options = (args.simulation_code, args.simulation_seed, args.simulation_p)
            if args.simulate is None and any(option is not None for option in simulation_options):
                raise ValueError("перед названием режима ключи --code, --seed и --p применяются только с --simulate")
            if args.mode is not None:
                if args.simulate is not None or args.prange_bound is not None:
                    raise ValueError("укажите один режим работы")
                args.action(args)
            elif args.simulate is not None:
                if args.simulation_code is None or args.simulation_seed is None:
                    raise ValueError("для --simulate укажите --code и --seed")
                simulate(args)
            elif args.prange_bound is not None:
                prange_bound(args)
            else:
                raise ValueError("укажите режим задачи 2.1")
        # Начало фрагмента, сгенерированного Codex для задачи 2.2.
        elif args.task == "t2":
            args.action(args)
        # Конец фрагмента, сгенерированного Codex для задачи 2.2.
        # Начало фрагмента, сгенерированного Codex для задачи 2.3.
        elif args.task == "t3":
            cli_decoder.run(args)
        # Конец фрагмента, сгенерированного Codex для задачи 2.3.
        else:
            cli.error("укажите задачу или --variant")
    except (ValueError, OSError, ZeroDivisionError, RecursionError) as error:
        cli.error(str(error))


if __name__ == "__main__":
    main()
