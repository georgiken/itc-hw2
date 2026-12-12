# Начало фрагмента, сгенерированного Codex.
"""Проверки, эксперименты и протокол задачи 2.3."""

from pathlib import Path
import shlex
import subprocess
import sys
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parent
HEADING = "# Результаты задачи 2.3"


def main() -> None:
    report = [HEADING]

    def run(title, *args, timeout=60):
        command = list(map(str, args))
        result = subprocess.run(
            [sys.executable, "-B", *command], cwd=ROOT, capture_output=True,
            text=True, timeout=timeout, check=True,
        )
        output = result.stdout + result.stderr
        report.extend(["", f"## {title}", "", "```text",
                       "$ python3 " + shlex.join(command).replace(str(scratch), "<tmp>"),
                       output.rstrip(), "```"])
        return output

    with TemporaryDirectory() as directory:
        scratch = Path(directory)
        run("Тесты декодера", "-m", "unittest", "discover", "-s", "tests/decoder", "-v")
        code15 = scratch / "bch15.json"
        received = scratch / "received.json"
        restored = scratch / "restored.txt"
        run("Контрольный БЧХ [15,7]", "main.py", "t2", "build", 4, 2, "--out", code15)
        run("Передача UTF-8", "main.py", "t3", "send", code15, "tests/decoder/text.txt",
            "--p", "1/50", "--seed", 0, "--out", received)
        run("Восстановление UTF-8", "main.py", "t3", "decode", code15, received, "--out", restored)
        if restored.read_bytes() != (ROOT / "tests/decoder/text.txt").read_bytes():
            raise AssertionError("выходные байты отличаются от исходного текста")
        run("Известные синдромы", "main.py", "t3", "--syndrome", code15, "a^4", "a^8", "a^14", "a^1")
        run("Кратчайший регистр", "main.py", "t3", "--lfsr", 4, 1, 0, 1, 0, 1, 0)
        for m, t, label in ((5, 2, "[31,21]"), (7, 2, "[127,113]"), (8, 4, "[255,223]")):
            code = scratch / f"bch{m}-{t}.json"
            run(f"Построение {label}", "main.py", "t2", "build", m, t, "--out", code)
            probabilities = ("1/100", "1/50", "1/25") if m != 8 else ("1/100", "1/50", "1/30", "1/20")
            for p in probabilities:
                output = run(f"Симуляция {label} при p={p}", "main.py", "t3", "--simulate", 10000,
                             "--code", code, "--p", p, "--seed", 6)
                if "несовпадений 0 из 10000" not in output:
                    raise AssertionError("нет успешной поблочной проверки")
                if m != 8 and "Ошибка по таблице синдромов:" not in output:
                    raise AssertionError("пропущено сравнение декодеров")

    path = ROOT / "RESULTS.md"
    previous = path.read_text(encoding="utf-8").partition("\n" + HEADING)[0].rstrip() if path.exists() else ""
    section = "\n".join(report) + "\n"
    path.write_text((previous + "\n\n" if previous else "") + section, encoding="utf-8")
    print("Проверки и измерения задачи 2.3 прошли. Протокол записан в RESULTS.md.")


if __name__ == "__main__":
    main()
# Конец фрагмента, сгенерированного Codex.
