"""Проверки задачи 2.1 и воспроизводимый протокол RESULTS.md."""

from pathlib import Path
import shlex
import subprocess
import sys
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parent
FIXTURES = Path("tests/linear")


def main():
    report = ["# Результаты задачи 2.1", "", "Во всех случайных экспериментах использован seed=6."]

    def run(title, *args, expected="", exit_code=0, time_limit=None):
        command = ["main.py", *map(str, args)]
        result = subprocess.run(
            [sys.executable, "-B", *command], cwd=ROOT, capture_output=True,
            text=True, timeout=time_limit,
        )
        if (result.returncode != exit_code or expected not in result.stdout + result.stderr
                or "Traceback" in result.stderr):
            raise AssertionError(f"{title}: {result.returncode}\n{result.stdout}{result.stderr}")
        report.extend(["", f"## {title}", "", "```text",
                       "$ python3 " + shlex.join(command).replace(str(scratch), "<tmp>")])
        report.extend((result.stdout + result.stderr).rstrip().splitlines())
        report.extend([f"Код возврата: {result.returncode}", "```"])
        return result.stdout

    with TemporaryDirectory() as directory:
        scratch = Path(directory)
        tiny, variant, large = (scratch / f"{name}.json" for name in ("tiny", "variant", "large"))
        received = scratch / "received.txt"
        run("Вариант", "--variant", expected="s=6 n=34 k=18 r=16")
        run("Ручной пример [6,3]", "t1", "build", "--matrix", FIXTURES / "g63.txt",
            "--p", "0.02", "--out", tiny, "--leaders", expected="111 → 100001")
        run("Явная ошибка", "t1", "send", tiny, FIXTURES / "message.txt", "--error",
            FIXTURES / "error.txt", "--out", received, expected="Принятый вектор: 111011")
        if received.read_bytes() != (ROOT / FIXTURES / "received.txt").read_bytes():
            raise AssertionError("выход канала отличается от ручного примера")
        run("Синдромное декодирование", "t1", "decode", tiny, received, expected="Сообщение: 101")
        run("Передача без ошибок", "t1", "send", tiny, FIXTURES / "message.txt",
            expected="Ошибки: 000000")
        random_send = ["t1", "send", tiny, FIXTURES / "message.txt", "--p", "1/3", "--seed", 6]
        first = run("Случайные ошибки", *random_send)
        if run("Повтор с тем же seed", *random_send) != first:
            raise AssertionError("стандартный вывод не воспроизводится")
        run("Код с нулевым столбцом H", "t1", "build", "--matrix", FIXTURES / "parity-only.txt",
            "--p", "1/50", "--out", scratch / "degenerate.json", expected="d=1 t=0")
        run("Код [2,1] с равными столбцами H", "t1", "build", "--matrix",
            FIXTURES / "repetition.txt", "--p", "1/50", "--out", scratch / "repeat.json",
            expected="d=2 t=0")
        run("Несистематическая матрица", "t1", "build", "--matrix", FIXTURES / "bad-matrix.txt",
            "--p", "1/50", "--out", scratch / "bad.json", expected="должен быть I_k", exit_code=2)
        run("Неверная длина принятого вектора", "t1", "decode", tiny, FIXTURES / "message.txt",
            expected="строка длины 6", exit_code=2)
        run("Недопустимая вероятность", "t1", "send", tiny, FIXTURES / "message.txt",
            "--p", "1/2", "--seed", 6, expected="интервале (0, 1/2)", exit_code=2)
        run("Недопустимое число проверок", "t1", "build", "--n", 63, "--k", 46, "--p", "1/50",
            "--seed", 6, "--out", scratch / "bad.json", expected="превышает 16", exit_code=2)
        run("Оценка Пранжа для БЧХ варианта 6", "t1", "--prange-bound", 127, 14, 2,
            expected="1143/13")
        run("Оценка Пранжа при w=0", "t1", "--prange-bound", 6, 3, 0,
            expected="Нижняя оценка A: 1")
        run("Построение [34,18]", "t1", "build", "--n", 34, "--k", 18, "--p", "1/50",
            "--seed", 6, "--out", variant, expected="Сумма спектра: 65536", time_limit=30)
        for epsilon in ("1/100", "1/10"):
            run(f"Подбор скорости при ε={epsilon}", "t1", "search", "--n", 34, "--p", "1/50",
                "--epsilon", epsilon, "--seed", 6, expected="Наибольшее найденное k=", time_limit=120)
        run("Подбор скорости без подходящего кода", "t1", "search", "--n", 2, "--p", "1/50",
            "--epsilon", "1/100", "--seed", 6, expected="нет подходящего")
        for size in (1_000, 10_000, 100_000):
            run(f"Симуляция T={size}", "t1", "--simulate", size, "--code", variant, "--seed", 6,
                expected="Модуль отклонения:")
        run("Некорректный размер симуляции", "t1", "--simulate", 0, "--code", variant, "--seed", 6,
            expected="требуется T ≥ 1", exit_code=2)
        run("Замер построения [63,47]", "t1", "build", "--n", 63, "--k", 47, "--p", "1/50",
            "--seed", 6, "--out", large, expected="Сумма спектра: 65536", time_limit=30)
        run("Замер подбора скорости при n=63", "t1", "search", "--n", 63, "--p", "1/50",
            "--epsilon", "1/100", "--seed", 6, expected="k | P ошибки", time_limit=120)

    # Начало фрагмента, сгенерированного Codex для задачи 2.2.
    path = ROOT / "RESULTS.md"
    heading = "\n# Результаты задачи 2.2"
    previous = path.read_text(encoding="utf-8") if path.exists() else ""
    _, separator, later_sections = previous.partition(heading)
    path.write_text("\n".join(report) + "\n" + separator + later_sections, encoding="utf-8")
    # Конец фрагмента, сгенерированного Codex для задачи 2.2.
    print("Проверки задачи 2.1 прошли. Протокол записан в RESULTS.md.")


if __name__ == "__main__":
    main()
