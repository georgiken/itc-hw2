# Начало фрагмента, сгенерированного Codex.
"""Передача байтов UTF-8 по двоичному симметричному каналу с кодом БЧХ."""

from argparse import Namespace
import json
from pathlib import Path
from random import Random
import sys

from bch import BCHCode
from bch_decoder import decode_block
from cli_bch import load_code
from linear import bits, channel_error, parse_bits, probability


def send_text(args: Namespace) -> None:
    code = load_code(args.code)
    p = probability(args.p)
    payload = args.text.read_bytes()
    try:
        payload.decode("utf-8")
    except UnicodeDecodeError as error:
        raise ValueError(f"входной файл не в UTF-8: ошибка у байта {error.start}") from error

    rng = Random(args.seed)
    bitstream = "".join(f"{byte:08b}" for byte in payload)
    received_words = []
    for offset in range(0, len(bitstream), code.k):
        message = bitstream[offset:offset + code.k].ljust(code.k, "0")
        sent = code.encode(parse_bits(message, code.k))
        error = channel_error(code.n, p, rng)
        received = bits(sent ^ error, code.n)
        received_words.append(received)
        print(f"Блок {len(received_words)}: сообщение={message}, "
              f"кодовое слово={bits(sent, code.n)}, ошибки={bits(error, code.n)}, "
              f"принятый вектор={received}")

    data = {"byte_count": len(payload), "received": received_words}
    args.out.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(f"Передано байтов: {len(payload)}. Блоков: {len(received_words)}.")


def load_received(path: Path, code: BCHCode) -> tuple[int, list[int]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("ожидается JSON-объект с byte_count и received")
    byte_count = data.get("byte_count")
    received = data.get("received")
    if type(byte_count) is not int or byte_count < 0:
        raise ValueError("byte_count должен быть неотрицательным целым числом")
    if not isinstance(received, list) or not all(isinstance(word, str) for word in received):
        raise ValueError("received должен быть массивом двоичных строк")
    expected = (8 * byte_count + code.k - 1) // code.k
    if len(received) != expected:
        raise ValueError(f"ожидается {expected} блоков для byte_count={byte_count}")
    return byte_count, [parse_bits(word, code.n) for word in received]


def restore_text(args: Namespace) -> None:
    code = load_code(args.code)
    byte_count, received_words = load_received(args.received, code)
    messages = []
    for index, received in enumerate(received_words, 1):
        result = decode_block(received, code)
        print(f"Блок {index}: принятый вектор={bits(received, code.n)}, статус={result.status}")
        if result.corrected is None:
            word = received
            print(f"Оценка ошибки и кодовое слово не найдены. Причина: {result.reason}.")
        else:
            word = result.corrected
            print(f"Оценка ошибки={bits(result.error, code.n)}, кодовое слово={bits(word, code.n)}")
        message = bits(word >> code.r, code.k)
        messages.append(message)
        print(f"Сообщение блока: {message}")

    bitstream = "".join(messages)[:8 * byte_count]
    payload = bytes(int(bitstream[i:i + 8], 2) for i in range(0, len(bitstream), 8))
    args.out.write_bytes(payload)
    print(f"Восстановлено байтов: {len(payload)}.")
    try:
        decoded = payload.decode("utf-8")
    except UnicodeDecodeError as error:
        print(f"Ошибка UTF-8 у байта {error.start}. Восстановленные байты сохранены.", file=sys.stderr)
    else:
        print("Восстановленный текст:")
        print(decoded, end="")
# Конец фрагмента, сгенерированного Codex.
