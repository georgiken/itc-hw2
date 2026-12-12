# Начало фрагмента, сгенерированного Codex.
import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "tests" / "decoder"


class DecoderCommandsTests(unittest.TestCase):
    def run_cli(self, *args, exit_code=0):
        result = subprocess.run(
            [sys.executable, "-B", "main.py", *map(str, args)],
            cwd=ROOT, capture_output=True, text=True, timeout=10,
        )
        self.assertEqual(result.returncode, exit_code, result.stdout + result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        return result.stdout + result.stderr

    def test_syndrome_solution_and_refusals(self):
        with TemporaryDirectory() as directory:
            code = Path(directory) / "bch15.json"
            self.run_cli("t2", "build", 4, 2, "--out", code)
            command = ("t3", "--syndrome", code)
            output = self.run_cli(*command, "a^4", "α^8", "a^14", "a^1")
            self.assertIn("Λ(X) = X^2 + α^4·X + α^1", output)
            self.assertIn("Позиции ошибок: 0 1", output)
            output = self.run_cli(*command, "0", "0", "0", "0")
            self.assertIn("Λ(X) = 1", output)
            self.assertIn("Позиции ошибок: нет", output)

            for elements, diagnostic in (
                (("0", "0", "0", "1"), "нет совместной системы"),
                (("0", "1", "0", "0"), "число корней локатора"),
                (("0", "1", "1", "0"), "не совпадают с входными"),
            ):
                with self.subTest(elements=elements):
                    output = self.run_cli(*command, *elements)
                    self.assertTrue(output.startswith("отказ:"))
                    self.assertIn(diagnostic, output)

            output = self.run_cli(*command, "0", "0", exit_code=2)
            self.assertIn("ожидается ровно 4 синдромов", output)

    def test_shift_register(self):
        command = ("t3", "--lfsr", 4)
        output = self.run_cli(*command, "1", "0", "1", "0", "1", "0")
        self.assertEqual(output.splitlines(), [
            "L=0: система несовместна",
            "L=1: система несовместна",
            "L=2: система совместна",
            "C(z) = 1 + z^2",
        ])
        self.assertIn("Решение не единственно", self.run_cli(*command, "0", "1"))
        self.assertIn("L=0: система совместна", self.run_cli(*command, "0", "0000"))
        self.assertIn("C(z) = 1 + α^1·z", self.run_cli(*command, "1", "0100", "a^2"))
        self.assertIn("показатель степени", self.run_cli(*command, "a^15", exit_code=2))

    def test_text_round_trip_with_two_bit_errors(self):
        with TemporaryDirectory() as directory:
            path = Path(directory)
            code, received, restored = (path / name for name in ("code.json", "received.json", "restored.txt"))
            self.run_cli("t2", "build", 4, 2, "--out", code)
            text = FIXTURES / "text.txt"
            command = ("t3", "send", code, text, "--p", "1/50", "--seed", 0, "--out", received)
            first = self.run_cli(*command)
            saved = received.read_bytes()
            self.assertEqual(self.run_cli(*command), first)
            self.assertEqual(received.read_bytes(), saved)
            data = json.loads(saved)
            self.assertEqual(set(data), {"byte_count", "received"})
            self.assertEqual(data["byte_count"], 8)
            self.assertEqual(len(data["received"]), 10)

            output = self.run_cli("t3", "decode", code, received, "--out", restored)
            self.assertIn("статус=исправлено", output)
            self.assertIn("статус=без изменений", output)
            self.assertIn("Сообщение блока: 0000000", output)
            self.assertIn(text.read_text(), output)
            self.assertEqual(restored.read_bytes(), text.read_bytes())

    def test_empty_text_and_invalid_inputs(self):
        with TemporaryDirectory() as directory:
            path = Path(directory)
            code, received, restored = (path / name for name in ("code.json", "received.json", "restored.txt"))
            source = path / "input.txt"
            self.run_cli("t2", "build", 4, 2, "--out", code)
            source.write_bytes(b"")
            command = ("t3", "send", code, source, "--p", "0.02", "--seed", 0, "--out", received)
            self.assertIn("Блоков: 0", self.run_cli(*command))
            self.assertEqual(json.loads(received.read_bytes()), {"byte_count": 0, "received": []})
            self.run_cli("t3", "decode", code, received, "--out", restored)
            self.assertEqual(restored.read_bytes(), b"")
            source.write_bytes(b"\xff")
            self.assertIn("входной файл не в UTF-8", self.run_cli(*command, exit_code=2))
            received.write_text('{"byte_count": 1, "received": []}')
            output = self.run_cli("t3", "decode", code, received, "--out", restored, exit_code=2)
            self.assertIn("ожидается 2 блоков", output)
            self.assertEqual(restored.read_bytes(), b"")

    def test_refusal_keeps_received_information_and_preserves_invalid_utf8(self):
        with TemporaryDirectory() as directory:
            path = Path(directory)
            code = path / "code.json"
            restored = path / "restored.bin"
            self.run_cli("t2", "build", 4, 2, "--out", code)
            output = self.run_cli("t3", "decode", code, FIXTURES / "refusal.json", "--out", restored)
            self.assertIn("статус=отказ", output)
            self.assertIn("Сообщение блока: 1000000", output)
            self.assertIn("Ошибка UTF-8", output)
            self.assertEqual(restored.read_bytes(), b"\x80")

    def test_simulation(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "code.json"
            self.run_cli("t2", "build", 5, 2, "--out", path)
            options = ("--code", path, "--p", "1/20", "--seed", 6)
            command = ("t3", "--simulate", 100, *options)
            first = self.run_cli(*command).partition("Время симуляции:")[0]
            self.assertEqual(first, self.run_cli(*command).partition("Время симуляции:")[0])
            self.assertIn("Поблочная проверка неуспеха: несовпадений 0 из 100", first)
            self.assertIn("Ошибка по таблице синдромов:", first)
            output = self.run_cli("t3", "--simulate", 0, *options, exit_code=2)
            self.assertIn("требуется B ≥ 1", output)


if __name__ == "__main__":
    unittest.main()
# Конец фрагмента, сгенерированного Codex.
