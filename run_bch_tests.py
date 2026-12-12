# Начало фрагмента, сгенерированного Codex.
"""Проверки задачи 2.2 и дополнение к RESULTS.md."""

import json
from pathlib import Path
import shlex
import subprocess
import sys
from tempfile import TemporaryDirectory

from field import polynomial_remainder
from linear import parse_bits


ROOT = Path(__file__).resolve().parent
FIXTURES = Path("tests/bch")
HEADING = "# Результаты задачи 2.2"


def main() -> None:
    report = [HEADING]

    def run(title, *args, expected, exit_code=0):
        command = ["main.py", "t2", *map(str, args)]
        result = subprocess.run(
            [sys.executable, "-B", *command], cwd=ROOT, capture_output=True, text=True, timeout=30
        )
        output = result.stdout + result.stderr
        if result.returncode != exit_code or expected not in output or "Traceback" in output:
            raise AssertionError(f"{title}: {result.returncode}\n{output}")
        report.extend(["", f"## {title}", "", "```text",
                       "$ python3 " + shlex.join(command).replace(str(scratch), "<tmp>"),
                       output.rstrip(), f"Код возврата: {result.returncode}", "```"])
        return result.stdout

    with TemporaryDirectory() as directory:
        scratch = Path(directory)
        small, variant = scratch / "bch15.json", scratch / "bch127.json"
        run("Поле GF(16)", "field", 4, "--table", expected="α^14: 1001")
        run("Операции с ненулевыми элементами", "calc", 4, "a^3", "0100", expected="β / γ: 0010 = α^2")
        run("Операции с нулём", "calc", 4, "0", "0000", expected="Порядок β: не определён")
        for filename, message in (("wrong-degree.json", "степень 4"),
                                  ("reducible.json", "приводим над GF(2)"),
                                  ("not-primitive.json", "не примитивен")):
            run(filename, "field", 4, "--config", FIXTURES / filename, expected=message, exit_code=2)
        run("Построение БЧХ варианта 6", "build", 7, 2, "--out", variant, expected="N=127, K=113")
        run("Недопустимый t", "build", 3, 4, "--out", scratch / "bad.json",
            expected="2t < 7", exit_code=2)
        if (scratch / "bad.json").exists():
            raise AssertionError("для недопустимых параметров создан файл")
        expected_small = "[1, 0, 0, 0, 0, 18, 30, 15, 15, 30, 18, 0, 0, 0, 0, 1]"
        run("Спектр [15,7]", "build", 4, 2, "--out", small, "--spectrum", expected=expected_small)
        data = json.loads(small.read_text())
        if data["g"] != 0b111010001:
            raise AssertionError("g(x) отличается от эталона")
        for t, k, distance in ((2, 21, 5), (3, 16, 7), (4, 11, 11)):
            spectrum = run(f"Спектр [31,{k}]", "build", 5, t, "--out", scratch / f"bch31-{t}.json",
                           "--spectrum", expected=f"d={distance}, δ={2 * t + 1}")
            if f"Сумма спектра: {2**k} = 2^{k}" not in spectrum:
                raise AssertionError("число кодовых слов не равно 2^K")
        run("Спектр вне допустимых размеров", "spectrum", variant, expected="K ≤ 21", exit_code=2)
        word_path = scratch / "encoded.txt"
        run("Кодирование [15,7]", "encode", small, FIXTURES / "message.txt", "--out", word_path,
            expected="Кодовое слово:")
        word = word_path.read_text().strip()
        if word[8:] != "1011001" or polynomial_remainder(parse_bits(word, 15), data["g"]):
            raise AssertionError("нарушена систематичность или делимость на g(x)")
        run("Сообщение неверной длины", "encode", small, FIXTURES / "short-message.txt",
            expected="строка длины 7", exit_code=2)
        small.write_text(json.dumps({**data, "g": data["g"] ^ 1}))
        run("Несогласованное описание кода", "encode", small, FIXTURES / "message.txt",
            expected="N, K и g не соответствуют", exit_code=2)

    path = ROOT / "RESULTS.md"
    original = path.read_text(encoding="utf-8") if path.exists() else ""
    earlier, later_heading, later = original.partition("\n# Результаты задачи 2.3")
    previous = earlier.partition("\n" + HEADING)[0].rstrip()
    section = "\n".join(report) + "\n"
    path.write_text((previous + "\n\n" if previous else "") + section + later_heading + later,
                    encoding="utf-8")
    print("Проверки задачи 2.2 прошли. Протокол записан в RESULTS.md.")


if __name__ == "__main__":
    main()
# Конец фрагмента, сгенерированного Codex.
