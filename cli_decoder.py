# Начало фрагмента, сгенерированного Codex.
"""Команды декодирования БЧХ."""

from argparse import Namespace
from pathlib import Path

from bch_decoder import DecodingFailure, locate_errors, solve_recurrence, syndromes
from bch_simulation import simulate
from bch_text import restore_text, send_text
from cli_bch import DEFAULT_FIELD_CONFIG, load_code, load_field, parse_element
from field import BinaryField


def parse_sequence(field: BinaryField, values: list[str]) -> tuple[int, ...]:
    return tuple(1 if value == "1" else parse_element(field, value) for value in values)


def format_polynomial(
    field: BinaryField, terms: list[tuple[int, int]], variable: str
) -> str:
    pieces = []
    for degree, coefficient in terms:
        if coefficient == 0:
            continue
        scalar = "1" if coefficient == 1 else f"α^{field.logs[coefficient]}"
        if degree == 0:
            pieces.append(scalar)
        else:
            monomial = variable if degree == 1 else f"{variable}^{degree}"
            pieces.append(monomial if coefficient == 1 else f"{scalar}·{monomial}")
    return " + ".join(pieces) or "0"


def show_syndrome_solution(args: Namespace) -> None:
    path, *elements = args.syndrome
    code = load_code(Path(path))
    if len(elements) != 2 * code.t:
        raise ValueError(f"ожидается ровно {2 * code.t} синдромов")
    values = parse_sequence(code.field, elements)
    try:
        coefficients, positions = locate_errors(values, code)
        error = sum(1 << position for position in positions)
        if syndromes(error, code) != values:
            raise DecodingFailure("синдромы найденного вектора не совпадают с входными")
    except DecodingFailure as error:
        print(f"отказ: {error}")
        return

    length = len(coefficients)
    terms = [(length, 1)] + [(length - i, c) for i, c in enumerate(coefficients, 1)]
    print(f"L={length}")
    print(f"Λ(X) = {format_polynomial(code.field, terms, 'X')}")
    print("Позиции ошибок:", " ".join(map(str, positions)) if positions else "нет")


def show_shift_register(args: Namespace) -> None:
    degree, *elements = args.lfsr
    if not elements:
        raise ValueError("после степени укажите элементы последовательности")
    field = load_field(int(degree), args.config or DEFAULT_FIELD_CONFIG)
    sequence = parse_sequence(field, elements)
    for length in range(len(sequence) + 1):
        solution = solve_recurrence(sequence, length, field)
        if solution is None:
            print(f"L={length}: система несовместна")
            continue
        print(f"L={length}: система совместна")
        terms = list(enumerate((1,) + solution.coefficients))
        print(f"C(z) = {format_polynomial(field, terms, 'z')}")
        if not solution.unique:
            print("Решение не единственно. Свободные переменные положены равными нулю.")
        return


def add_commands(tasks) -> None:
    task = tasks.add_parser("t3", help="2.3: декодирование БЧХ")
    mode = task.add_mutually_exclusive_group()
    mode.add_argument("--syndrome", nargs="+", metavar="ARG", help="найти ошибки по CODE S1 ... S2t")
    mode.add_argument("--lfsr", nargs="+", metavar="ARG", help="найти кратчайший регистр для M S1 ... Sn")
    mode.add_argument("--simulate", type=int, metavar="B", help="измерить частоты ошибок на B блоках")
    task.add_argument("--config", type=Path, metavar="FILE", help="конфигурация поля для --lfsr")
    task.add_argument("--code", dest="simulation_code", type=Path, metavar="FILE")
    task.add_argument("--p", dest="simulation_p", metavar="P")
    task.add_argument("--seed", dest="simulation_seed", type=int, metavar="SEED")
    modes = task.add_subparsers(dest="mode")

    send = modes.add_parser("send", help="передать UTF-8 по каналу")
    send.add_argument("code", type=Path)
    send.add_argument("text", type=Path)
    send.add_argument("--p", required=True)
    send.add_argument("--seed", type=int, required=True)
    send.add_argument("--out", type=Path, required=True)
    send.set_defaults(action=send_text)

    decode = modes.add_parser("decode", help="восстановить текст из принятых блоков")
    decode.add_argument("code", type=Path)
    decode.add_argument("received", type=Path)
    decode.add_argument("--out", type=Path, required=True)
    decode.set_defaults(action=restore_text)


def run(args: Namespace) -> None:
    if args.config is not None and args.lfsr is None:
        raise ValueError("--config используется только с --lfsr")
    simulation_options = (args.simulation_code, args.simulation_p, args.simulation_seed)
    if args.simulate is None and any(option is not None for option in simulation_options):
        raise ValueError("перед названием режима ключи --code, --p и --seed применяются только с --simulate")
    if args.mode is not None:
        if args.syndrome is not None or args.lfsr is not None or args.simulate is not None:
            raise ValueError("укажите один режим задачи 2.3")
        args.action(args)
    elif args.syndrome is not None:
        show_syndrome_solution(args)
    elif args.lfsr is not None:
        show_shift_register(args)
    elif args.simulate is not None:
        if any(option is None for option in simulation_options):
            raise ValueError("для --simulate укажите --code, --p и --seed")
        simulate(args)
    else:
        raise ValueError("укажите send, decode, --syndrome, --lfsr или --simulate")
# Конец фрагмента, сгенерированного Codex.
