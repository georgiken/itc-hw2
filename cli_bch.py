# Начало фрагмента, сгенерированного Codex.
"""Команды задачи 2.2."""

from argparse import ArgumentParser, Namespace
import json
from pathlib import Path
import re

from bch import BCHCode, build_code
from field import BinaryField, polynomial_text
from linear import bits, parse_bits


DEFAULT_FIELD_CONFIG = Path(__file__).with_name("primitive_polynomials.json")


def load_field(m: int, path: Path) -> BinaryField:
    if not 3 <= m <= 10:
        raise ValueError("требуется 3 ≤ m ≤ 10")
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or str(m) not in data:
        raise ValueError(f"в конфигурации отсутствует многочлен для m={m}")
    return BinaryField(m, data[str(m)])


def parse_element(field: BinaryField, word: str) -> int:
    if word == "0":
        return 0
    exponent = re.fullmatch(r"(?:a|α)\^([0-9]+)", word)
    if exponent:
        power = int(exponent[1])
        if power >= field.order:
            raise ValueError(f"показатель степени должен быть от 0 до {field.order - 1}")
        return field.powers[power]
    return parse_bits(word, field.m)


def element_text(field: BinaryField, value: int) -> str:
    coordinates = bits(value, field.m)
    return f"{coordinates} = α^{field.logs[value]}" if value else f"{coordinates} (нуль)"


def show_field(args: Namespace) -> None:
    field = load_field(args.m, args.config)
    print(f"m={field.m}, f(x)={polynomial_text(field.modulus)}, ord(α)={field.order}")
    if args.table:
        for exponent, value in enumerate(field.powers):
            print(f"α^{exponent}: {bits(value, field.m)}")


def calculate(args: Namespace) -> None:
    field = load_field(args.m, args.config)
    beta = parse_element(field, args.beta)
    gamma = parse_element(field, args.gamma)
    print(f"β + γ: {element_text(field, beta ^ gamma)}")
    print(f"β · γ: {element_text(field, field.multiply(beta, gamma))}")
    quotient = element_text(field, field.divide(beta, gamma)) if gamma else "деление на нуль"
    print(f"β / γ: {quotient}")
    print(f"√β: {element_text(field, field.square_root(beta))}")
    order = field.multiplicative_order(beta) if beta else "не определён"
    print(f"Порядок β: {order}")


def save_code(path: Path, code: BCHCode) -> None:
    data = {"m": code.field.m, "modulus": code.field.modulus, "t": code.t,
            "N": code.n, "K": code.k, "g": code.generator}
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def load_code(path: Path) -> BCHCode:
    data = json.loads(path.read_text(encoding="utf-8"))
    fields = ("m", "modulus", "t", "N", "K", "g")
    if not isinstance(data, dict) or any(type(data.get(name)) is not int for name in fields):
        raise ValueError("описание БЧХ должно содержать целые m, modulus, t, N, K, g")
    code, _ = build_code(BinaryField(data["m"], data["modulus"]), data["t"])
    if (data["N"], data["K"], data["g"]) != (code.n, code.k, code.generator):
        raise ValueError("поля N, K и g не соответствуют параметрам кода БЧХ")
    return code


def show_spectrum(code: BCHCode) -> None:
    counts = code.weight_spectrum()
    distance = next(weight for weight, count in enumerate(counts) if weight and count)
    print(f"Весовой спектр (индекс = вес): {counts}")
    print(f"Сумма спектра: {sum(counts)} = 2^{code.k}")
    print(f"d={distance}, δ={2 * code.t + 1}")


def build(args: Namespace) -> None:
    field = load_field(args.m, args.config)
    code, classes = build_code(field, args.t)
    for root_class in classes:
        duplicate = ""
        if root_class.first_exponent != root_class.exponent:
            duplicate = f" (совпадает с классом {root_class.first_exponent})"
        print(f"j={root_class.exponent}, класс {list(root_class.orbit)}{duplicate}, "
              f"M(x)={polynomial_text(root_class.polynomial)}")
    print(f"g(x)={polynomial_text(code.generator)}")
    print(f"m={field.m}, t={code.t}, N={code.n}, K={code.k}, δ={2 * code.t + 1}")
    if args.spectrum:
        show_spectrum(code)
    save_code(args.out, code)


def encode(args: Namespace) -> None:
    code = load_code(args.code)
    message = parse_bits(args.message.read_text(encoding="utf-8").strip(), code.k)
    word = bits(code.encode(message), code.n)
    if args.out is not None:
        args.out.write_text(word + "\n", encoding="utf-8")
    print(f"Кодовое слово: {word}")


def spectrum(args: Namespace) -> None:
    show_spectrum(load_code(args.code))


def field_options(command: ArgumentParser) -> None:
    command.add_argument("m", type=int)
    command.add_argument("--config", type=Path, default=DEFAULT_FIELD_CONFIG)


def add_commands(tasks) -> None:
    task = tasks.add_parser("t2", help="2.2: конечное поле и код БЧХ")
    modes = task.add_subparsers(dest="mode", required=True)
    command = modes.add_parser("field", help="режим 1: проверка и таблица поля")
    field_options(command)
    command.add_argument("--table", action="store_true")
    command.set_defaults(action=show_field)

    command = modes.add_parser("calc", help="режим 2: операции с элементами поля")
    field_options(command)
    command.add_argument("beta")
    command.add_argument("gamma")
    command.set_defaults(action=calculate)

    command = modes.add_parser("build", help="режим 3: построение кода БЧХ")
    field_options(command)
    command.add_argument("t", type=int)
    command.add_argument("--out", type=Path, required=True)
    command.add_argument("--spectrum", action="store_true")
    command.set_defaults(action=build)

    command = modes.add_parser("encode", help="режим 4: систематическое кодирование")
    command.add_argument("code", type=Path)
    command.add_argument("message", type=Path)
    command.add_argument("--out", type=Path)
    command.set_defaults(action=encode)

    command = modes.add_parser("spectrum", help="весовой спектр сохранённого кода")
    command.add_argument("code", type=Path)
    command.set_defaults(action=spectrum)
# Конец фрагмента, сгенерированного Codex.
