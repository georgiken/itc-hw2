# Начало фрагмента, сгенерированного Codex.
import unittest
from fractions import Fraction
from itertools import combinations
from random import Random

from bch import build_code
from bch_decoder import Recurrence, decode_block, solve_recurrence, syndromes
from bch_simulation import remainder_columns, tail_probability
from cli_bch import DEFAULT_FIELD_CONFIG, load_field
from field import polynomial_remainder
from linear import syndrome


class DecoderTests(unittest.TestCase):
    def test_all_error_patterns_for_bch15(self):
        field = load_field(4, DEFAULT_FIELD_CONFIG)
        code, _ = build_code(field, 2)
        sent = code.encode(0b1011001)
        refusals = set()
        wrong_corrections = 0

        for error in range(1 << code.n):
            result = decode_block(sent ^ error, code)
            self.assertEqual(result.corrected == sent, error.bit_count() <= code.t)
            if result.corrected is None:
                self.assertEqual(result.status, "отказ")
                self.assertIsNone(result.error)
                refusals.add(result.reason)
            else:
                self.assertEqual(result.corrected, sent ^ error ^ result.error)
                self.assertLessEqual(result.error.bit_count(), code.t)
                self.assertEqual(polynomial_remainder(result.corrected, code.generator), 0)
                wrong_corrections += result.corrected != sent

        self.assertTrue(refusals)
        self.assertGreater(wrong_corrections, 0)
        clean = decode_block(sent, code)
        self.assertEqual((clean.status, clean.error), ("без изменений", 0))

    def test_all_correctable_patterns_for_variant(self):
        field = load_field(7, DEFAULT_FIELD_CONFIG)
        code, _ = build_code(field, 2)
        sent = code.encode((1 << 110) | 0b10111001)
        for weight in range(code.t + 1):
            for positions in combinations(range(code.n), weight):
                error = sum(1 << i for i in positions)
                result = decode_block(sent ^ error, code)
                self.assertEqual((result.corrected, result.error), (sent, error))

    def test_syndromes_against_direct_evaluation(self):
        field = load_field(8, DEFAULT_FIELD_CONFIG)
        code, _ = build_code(field, 4)
        rng = Random(6)
        for _ in range(20):
            word = rng.getrandbits(code.n)
            values = []
            for root in field.powers[1:2 * code.t + 1]:
                value = 0
                for degree in range(code.n - 1, -1, -1):
                    value = field.multiply(value, root) ^ ((word >> degree) & 1)
                values.append(value)
            self.assertEqual(syndromes(word, code), tuple(values))

            sent = code.encode(rng.getrandbits(code.k))
            error = sum(1 << i for i in rng.sample(range(code.n), 4))
            self.assertEqual(decode_block(sent ^ error, code).corrected, sent)

    def test_inconsistent_and_underdetermined_systems(self):
        field = load_field(4, DEFAULT_FIELD_CONFIG)
        self.assertIsNone(solve_recurrence((0, 1), 1, field))
        self.assertEqual(solve_recurrence((1,), 1, field), Recurrence((0,), unique=False))
        self.assertEqual(solve_recurrence((1, 1), 1, field), Recurrence((1,), unique=True))

    def test_syndrome_columns_and_binomial_tail(self):
        field = load_field(5, DEFAULT_FIELD_CONFIG)
        code, _ = build_code(field, 2)
        columns = remainder_columns(code)
        for i, column in enumerate(columns):
            self.assertEqual(column, polynomial_remainder(1 << i, code.generator))
        rng = Random(6)
        for _ in range(20):
            word = rng.getrandbits(code.n)
            self.assertEqual(syndrome(word, columns), polynomial_remainder(word, code.generator))
        self.assertEqual(tail_probability(3, 1, Fraction(1, 3)), Fraction(7, 27))


if __name__ == "__main__":
    unittest.main()
# Конец фрагмента, сгенерированного Codex.
