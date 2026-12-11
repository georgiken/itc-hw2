# Начало фрагмента, сгенерированного Codex.
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[2]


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


if __name__ == "__main__":
    unittest.main()
# Конец фрагмента, сгенерированного Codex.
