# ДЗ №2. Помехоустойчивое кодирование

Задачи 2.1 и 2.2 запускаются из каталога `w13` на Python 3.11+ со стандартной библиотекой.

```sh
python3 main.py --variant
python3 main.py t1 build --n 34 --k 18 --p 1/50 --seed 6 --out code.json
python3 main.py t1 search --n 34 --p 1/50 --epsilon 1/100 --seed 6
python3 main.py t1 --simulate 10000 --code code.json --seed 6
python3 main.py t1 --prange-bound 127 14 2
```

Команды для ручного примера из отчёта:

```sh
python3 main.py t1 build --matrix tests/linear/g63.txt --p 0.02 --out small.json --leaders
python3 main.py t1 send small.json tests/linear/message.txt --error tests/linear/error.txt --out received.txt
python3 main.py t1 decode small.json received.txt
```

В режиме `send` можно заменить `--error FILE` на `--p P --seed SEED`.
Без этих ключей передача идёт без ошибок. В режиме `--simulate` по умолчанию
берётся вероятность из описания кода, которую можно переопределить ключом `--p`.

Матрицы и векторы записываются строками из `0` и `1`. Первая координата стоит слева.
Матрица для `build --matrix` должна иметь вид `(I | G₀)`. В файле описания кода
`G` содержит массив строк матрицы, а `p` — точную вероятность в строковой форме.
Описание достаточно для восстановления `H` и таблицы лидеров.

`python3 run_linear_tests.py` обновляет раздел 2.1 в `RESULTS.md`.
Некорректный вход даёт диагностику и код возврата 2. Замеры работы пишутся в stderr.

## 2.2. Конечное поле и код БЧХ

```sh
python3 main.py t2 field 4 --table
python3 main.py t2 calc 4 'a^3' 0100
python3 main.py t2 build 4 2 --out bch15.json --spectrum
python3 main.py t2 encode bch15.json tests/bch/message.txt
python3 main.py t2 build 7 2 --out bch127.json
```

Для ввода элемента поля используются координаты от младшей степени к старшей,
`a^i` или `α^i` с показателем в допустимом диапазоне, либо `0`.
У команд `field`, `calc` и `build` можно заменить `primitive_polynomials.json`
через `--config FILE`. Целые числа в этом файле и в полях `modulus` и `g`
описания кода представляют многочлены. Бит с номером i хранит коэффициент
при степени i.

`python3 run_bch_tests.py` обновляет раздел 2.2 в `RESULTS.md`.

## 2.3. Передача текста, синдромы и регистр сдвига

```sh
python3 main.py t2 build 4 2 --out bch15.json
python3 main.py t3 send bch15.json tests/decoder/text.txt --p 1/50 --seed 0 --out received.json
python3 main.py t3 decode bch15.json received.json --out restored.txt
python3 main.py t3 --syndrome bch15.json 'a^4' 'a^8' 'a^14' 'a^1'
python3 main.py t3 --lfsr 4 1 0 1 0 1 0
python3 main.py t2 build 7 2 --out bch127.json
python3 main.py t3 --simulate 10000 --code bch127.json --p 1/50 --seed 6
python3 -m unittest discover -s tests/decoder -v
```

`--syndrome` принимает ровно 2t элементов поля в порядке S₁, …, S₂ₜ.
Позиции ошибок нумеруются с нуля. `--lfsr` принимает степень расширения и
последовательность элементов, а при необходимости и `--config FILE`.
В обеих командах доступны координаты, степени `a^i` или `α^i` и сокращения
`0` и `1`. При неединственном решении для кратчайшего регистра свободные
коэффициенты полагаются равными нулю.

`send` читает UTF-8 побайтно и передаёт биты каждого байта от старшего к
младшему. Последний блок дополняется нулями справа. Файл канала содержит
`byte_count` и массив строк `received` с координатами кодовых слов от
младшей степени к старшей. Пустой файл передаётся без блоков.
`decode` сохраняет результат как байты, отбрасывая дополнение по исходному
числу байтов. При отказе используются информационные позиции принятого
слова. Если восстановленные байты повреждены и не образуют UTF-8, команда
сообщает об этом и сохраняет их в выходной файл.

`--simulate B` передаёт B случайных блоков и считает успехи, отказы и ложные
исправления. Если у кода не больше 16 проверочных разрядов, те же принятые
блоки декодируются по таблице синдромов. Время симуляции выводится в stderr.
`python3 run_decoder_tests.py` воспроизводит сравнение обоих декодеров,
замеры для m=8, t=4 и обновляет раздел 2.3 в `RESULTS.md`.
