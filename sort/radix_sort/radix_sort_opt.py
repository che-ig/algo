"""
Оптимизированный LSD Radix Sort (основание 256) для Python 3.12.

Идея: сортируем не числа целиком, а по 8 бит за проход,
используя устойчивую сортировку подсчётом как подпрограмму.
Сложность: O(p * n), где p = ceil(bit_length(max - min) / 8).
Память:    O(n + 256).
"""

from itertools import accumulate, repeat
from typing import Final

# Размер "разряда": 8 бит -> 256 бакетов.
# Основание 256 оптимально для Python: проходов мало (4 для 32 бит),
# а массив счётчиков (256 элементов) всё ещё дёшево обнулять.
_BITS: Final[int] = 8
_BASE: Final[int] = 1 << _BITS  # 256
_MASK: Final[int] = _BASE - 1  # 255 — для быстрого взятия остатка


def radix_sort(arr: list[int]) -> list[int]:
    """
    Устойчивая поразрядная сортировка списка целых чисел.

    Поддерживает отрицательные числа, дубликаты, пустой список.
    Исходный список не изменяется.

    :param arr: список целых чисел (произвольной разрядности).
    :return: новый отсортированный список.
    """
    n: int = len(arr)
    if n < 2:
        return arr.copy()

    min_val: int = min(arr)
    max_val: int = max(arr)
    span: int = max_val - min_val  # ширина диапазона значений

    # Все элементы одинаковы — сортировать нечего.
    if span == 0:
        return arr.copy()

    # --- Приём 1: сдвиг в неотрицательную область -------------------------
    # Решает сразу две задачи:
    #   1) убирает отрицательные числа (Radix работает только с >= 0);
    #   2) сжимает диапазон: например, для [1_000_000_000, 1_000_000_050]
    #      span = 50, и хватит ОДНОГО прохода вместо 4.
    # List comprehension выполняется в C — это дешёвый O(n).
    src: list[int] = [x - min_val for x in arr]

    # --- Приём 2: точное число проходов из битовой длины диапазона --------
    # ceil(bit_length / 8) без float-арифметики.
    passes: int = (span.bit_length() + _BITS - 1) // _BITS

    # --- Приём 3: fast path для одного прохода ---------------------------
    # Если весь диапазон влезает в один байт, значение однозначно
    # определяется своим "разрядом". Значит, scatter не нужен вовсе:
    # просто разворачиваем счётчики. repeat + list comp работают в C.
    if passes == 1:
        count: list[int] = [0] * _BASE
        for v in src:
            count[v] += 1  # shift = 0, mask не нужен: v < 256
        return [
            value
            for digit, freq in enumerate(count)
            for value in repeat(digit + min_val, freq)
        ]

    # --- Приём 4: два буфера вместо аллокации на каждом проходе ----------
    # На каждой итерации читаем из src, пишем в dst, потом меняем их местами.
    dst: list[int] = [0] * n
    shift: int = 0

    for _ in range(passes):
        # 1) Подсчёт частот текущего байта.
        count = [0] * _BASE
        for v in src:
            count[(v >> shift) & _MASK] += 1

        # 2) --- Приём 5: пропуск вырожденного прохода --------------------
        # Если все n элементов попали в один бакет, проход не изменит порядок.
        # `n in count` — скан 256 элементов на уровне C, зато экономим
        # полноценный O(n) scatter. Часто срабатывает на реальных данных
        # (старшие байты у чисел одного порядка одинаковы).
        if n in count:
            shift += _BITS
            continue

        # 3) Стартовые индексы бакетов (не конечные!).
        # accumulate(count, initial=0) -> [0, c0, c0+c1, ...], len = 257.
        # pos[d] = сколько элементов имеют байт строго меньше d.
        # --- Приём 6: префиксные суммы считает C, а не Python-цикл --------
        pos: list[int] = list(accumulate(count, initial=0))

        # 4) Scatter. Со СТАРТОВЫМИ индексами можно идти слева направо,
        # и устойчивость при этом сохраняется (равные ключи кладутся
        # в порядке появления). Прямой обход `for v in src` заметно
        # быстрее, чем reversed(range(...)) с индексацией.
        for v in src:
            d: int = (v >> shift) & _MASK
            dst[pos[d]] = v
            pos[d] += 1

        # 5) Ping-pong: результат становится источником для следующего байта.
        src, dst = dst, src
        shift += _BITS

    # Возвращаем сдвиг обратно. Если min_val == 0, src уже готов
    # (и это всегда копия, а не сам arr — алиасинга нет).
    return [v + min_val for v in src] if min_val else src


# ======================================================================
# Проверка корректности + бенчмарк
# ======================================================================
if __name__ == "__main__":
    import random
    from time import perf_counter

    # --- Корректность: сверяемся с эталонным sorted() на случайных данных ---
    edge_cases: list[list[int]] = [
        [],
        [1],
        [-1],
        [7, 7, 7],
        [0, 0, -1, 1],
        [-5, 43, -12, 0, 99, -100, 15, -5, 8],
        [170, 45, 75, 90, 802, 24, 2, 66],
        [2**80, -(2**80), 0, 2**79 + 1],  # произвольная разрядность
        [1_000_000_000, 1_000_000_050, 1_000_000_003],  # узкий span, большие значения
        list(range(300, 0, -1)),
    ]
    for case in edge_cases:
        assert radix_sort(case) == sorted(case), f"провал на {case[:10]}"

    for _ in range(300):
        n: int = random.randint(0, 500)
        lo: int = random.randint(-(10**6), 0)
        hi: int = random.randint(0, 10**6)
        data: list[int] = [random.randint(lo, hi) for _ in range(n)]
        original: list[int] = data.copy()
        assert radix_sort(data) == sorted(data)
        assert data == original, "исходный список был изменён!"
    print("Все тесты пройдены ✔")

    # --- Бенчмарк ---
    def bench(label: str, data: list[int]) -> None:
        t0: float = perf_counter()
        r1: list[int] = radix_sort(data)
        t1: float = perf_counter()
        r2: list[int] = sorted(data)
        t2: float = perf_counter()
        assert r1 == r2
        print(f"{label:<28} radix: {t1 - t0:7.3f}s   sorted: {t2 - t1:7.3f}s")

    size: int = 1_000_000
    bench("random 32-bit", [random.randint(0, 2**31) for _ in range(size)])
    bench("random 64-bit", [random.randint(0, 2**63) for _ in range(size)])
    bench("узкий span (0..255)", [random.randint(0, 255) for _ in range(size)])
    bench("почти одинаковые", [random.randint(10**9, 10**9 + 300) for _ in range(size)])
