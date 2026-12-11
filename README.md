# ДЗ №2. Помехоустойчивое кодирование

Задача 2.1 запускается из каталога `w13` на Python 3.11+ со стандартной библиотекой.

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

`python3 run_linear_tests.py` прогоняет проверки и обновляет `RESULTS.md`.
Некорректный вход даёт диагностику и код возврата 2. Замеры работы пишутся в stderr.
