"""
BWT с использованием Radix Sort (Prefix Doubling) — реализация на Python 3.12

Модуль содержит:
  - Radix sort для сортировки пар целых чисел
  - Алгоритм prefix doubling для построения суффиксного массива за O(n log n)
  - Построение BWT на основе суффиксного массива
  - Построение вспомогательных структур FM-индекса (C и Occ)
  - Обратный поиск (backward search) подстроки
  - Восстановление исходной строки через LF-отображение
"""

from __future__ import annotations

# ====================================================================== #
#                         Radix Sort                                     #
# ====================================================================== #


def radix_sort_pairs(pairs: list[tuple[int, int]], max_val: int) -> list[int]:
    """
    Сортирует пары целых чисел (a, b) с помощью radix sort.

    Алгоритм:
      1. Сортируем по второму элементу (b) с помощью counting sort.
      2. Сортируем по первому элементу (a) с помощью counting sort (стабильно).

    :param pairs: список пар (a, b).
    :param max_val: максимальное значение в парах (для counting sort).
    :return: список индексов отсортированных пар.
    """
    n = len(pairs)
    if n == 0:
        return []

    # Инициализируем массив индексов.
    indices = list(range(n))

    # Шаг 1: Сортировка по второму элементу (b).
    count = [0] * (max_val + 2)
    for i in range(n):
        count[pairs[i][1] + 1] += 1

    # Префиксные суммы.
    for i in range(1, len(count)):
        count[i] += count[i - 1]

    # Размещаем индексы в отсортированном порядке.
    temp = [0] * n
    for i in range(n):
        idx = indices[i]
        b_val = pairs[idx][1]
        temp[count[b_val]] = idx
        count[b_val] += 1

    indices = temp

    # Шаг 2: Сортировка по первому элементу (a) — стабильная.
    count = [0] * (max_val + 2)
    for i in range(n):
        count[pairs[i][0] + 1] += 1

    for i in range(1, len(count)):
        count[i] += count[i - 1]

    temp = [0] * n
    for i in range(n):
        idx = indices[i]
        a_val = pairs[idx][0]
        temp[count[a_val]] = idx
        count[a_val] += 1

    return temp


# ====================================================================== #
#              Построение суффиксного массива (Prefix Doubling)          #
# ====================================================================== #


def build_suffix_array_radix(text: str) -> list[int]:
    """
    Строит суффиксный массив с помощью алгоритма prefix doubling и radix sort.

    Алгоритм:
      1. Начинаем с сортировки суффиксов по первому символу.
      2. На каждом шаге удваиваем длину сравниваемых префиксов.
      3. Сортируем суффиксы по парам рангов (rank[i], rank[i + k]).
      4. Повторяем, пока все суффиксы не будут уникально отсортированы.

    Сложность: O(n log n) времени, O(n) памяти.

    :param text: строка с терминатором (терминатор должен быть уникальным
                 и лексикографически наименьшим символом).
    :return: суффиксный массив.
    """
    n = len(text)
    if n == 0:
        return []
    if n == 1:
        return [0]

    # Преобразуем строку в массив рангов (начальные ранги = коды символов).
    # Терминатор '$' должен иметь ранг 0.
    rank = [0 if ch == "$" else ord(ch) + 1 for ch in text]

    # Суффиксный массив (индексы суффиксов в отсортированном порядке).
    sa = list(range(n))

    # Текущая длина сравниваемых префиксов.
    k = 1

    while k < n:
        # Создаём пары рангов для сортировки.
        # Для суффикса i: (rank[i], rank[i + k])
        # Если i + k >= n, то второй ранг = 0 (терминатор).
        pairs = [(rank[i], rank[i + k] if i + k < n else 0) for i in range(n)]

        # Сортируем пары с помощью radix sort.
        max_rank = max(rank)
        sorted_indices = radix_sort_pairs(pairs, max_rank)

        # Обновляем суффиксный массив.
        sa = sorted_indices

        # Пересчитываем ранги.
        new_rank = [0] * n
        new_rank[sa[0]] = 1

        for i in range(1, n):
            prev = sa[i - 1]
            curr = sa[i]

            # Если пары одинаковые, ранг не меняется.
            if pairs[prev] == pairs[curr]:
                new_rank[curr] = new_rank[prev]
            else:
                new_rank[curr] = new_rank[prev] + 1

        rank = new_rank

        # Если все ранги уникальны, сортировка завершена.
        if rank[sa[-1]] == n:
            break

        # Удваиваем длину.
        k *= 2

    return sa


# ====================================================================== #
#                         FM-индекс                                      #
# ====================================================================== #


class FMIndex:
    """
    FM-индекс — самоиндексирующаяся структура данных.

    Использует prefix doubling + radix sort для построения суффиксного массива за O(n log n).
    """

    TERMINATOR: str = "$"

    def __init__(self, text: str) -> None:
        """
        Инициализация FM-индекса.

        :param text: исходная строка.
        """
        if not text.endswith(self.TERMINATOR):
            text = text + self.TERMINATOR

        self.alphabet: list[str] = sorted(set(text))

        # Строим BWT и суффиксный массив с помощью prefix doubling + radix sort.
        self.bwt: str
        self.sa: list[int]
        self.bwt, self.sa = self._build_bwt(text)

        # Строим вспомогательные таблицы.
        self.C: dict[str, int]
        self.Occ: list[dict[str, int]]
        self.C, self.Occ = self._build_auxiliary()

        self.n: int = len(self.bwt)

    def _build_bwt(self, text: str) -> tuple[str, list[int]]:
        """
        Строит BWT и суффиксный массив с помощью prefix doubling + radix sort.

        :param text: строка с терминатором.
        :return: кортеж (bwt, sa).
        """
        # Используем prefix doubling + radix sort для построения суффиксного массива.
        sa = build_suffix_array_radix(text)

        # Строим BWT по суффиксному массиву.
        # BWT[i] = текст[(sa[i] - 1) % n]
        n = len(text)
        bwt = "".join(text[(sa[i] - 1) % n] for i in range(n))

        return bwt, sa

    def _build_auxiliary(self) -> tuple[dict[str, int], list[dict[str, int]]]:
        """
        Строит таблицы C и Occ.

        :return: кортеж (C, Occ).
        """
        freq: dict[str, int] = {ch: 0 for ch in self.alphabet}
        for ch in self.bwt:
            freq[ch] += 1

        C: dict[str, int] = {}
        running_total = 0
        for ch in self.alphabet:
            C[ch] = running_total
            running_total += freq[ch]

        Occ: list[dict[str, int]] = [{ch: 0 for ch in self.alphabet}]
        running: dict[str, int] = {ch: 0 for ch in self.alphabet}
        for ch in self.bwt:
            running[ch] += 1
            Occ.append(dict(running))

        return C, Occ

    def lf_mapping(self, i: int) -> int:
        """LF-отображение."""
        c = self.bwt[i]
        return self.C[c] + self.Occ[i][c]

    def search(self, pattern: str) -> tuple[int, int]:
        """Обратный поиск подстроки."""
        if not pattern:
            return (0, self.n - 1)

        for ch in pattern:
            if ch not in self.C:
                return (-1, -1)

        c = pattern[-1]
        sp: int = self.C[c]
        ep: int = self.C[c] + self.Occ[self.n][c] - 1

        for k in range(len(pattern) - 2, -1, -1):
            c = pattern[k]
            sp = self.C[c] + self.Occ[sp][c]
            ep = self.C[c] + self.Occ[ep + 1][c] - 1

            if sp > ep:
                return (-1, -1)

        return (sp, ep)

    def count(self, pattern: str) -> int:
        """Подсчёт вхождений."""
        sp, ep = self.search(pattern)
        if sp == -1:
            return 0
        return ep - sp + 1

    def locate(self, pattern: str) -> list[int]:
        """Поиск позиций вхождений."""
        sp, ep = self.search(pattern)
        if sp == -1:
            return []
        return sorted(self.sa[i] for i in range(sp, ep + 1))

    def recover(self) -> str:
        """Восстановление исходной строки."""
        idx: int = self.bwt.index(self.TERMINATOR)
        result: list[str] = []
        for _ in range(self.n):
            idx = self.lf_mapping(idx)
            result.append(self.bwt[idx])
        return "".join(result)


# ====================================================================== #
#                           Демонстрация                                 #
# ====================================================================== #


def demo() -> None:
    """Демонстрация работы FM-индекса с radix sort."""
    # text = "mississippi"
    text = "banana"
    print(f"Исходный текст: {text!r}\n")

    fm = FMIndex(text)

    print(f"BWT:            {fm.bwt!r}")
    print(f"Алфавит:        {fm.alphabet}")
    print(f"Массив C:       {fm.C}")
    print(f"Длина (n):      {fm.n}\n")

    patterns = ["issi", "ss", "ppi", "miss", "xyz", "si"]
    print("Поиск подстрок:")
    for p in patterns:
        cnt = fm.count(p)
        positions = fm.locate(p)
        print(f"  {p!r:10} → вхождений: {cnt}, позиции: {positions}")

    print(f"\nВосстановленная строка: {fm.recover()!r}")


if __name__ == "__main__":
    demo()
