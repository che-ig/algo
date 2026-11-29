"""
FM-index с алгоритмом SA-IS — реализация на Python 3.12

Модуль содержит:
  - Алгоритм SA-IS для построения суффиксного массива за O(n)
  - Построение BWT на основе суффиксного массива
  - Построение вспомогательных структур FM-индекса (C и Occ)
  - Обратный поиск (backward search) подстроки
  - Восстановление исходной строки через LF-отображение
"""

from __future__ import annotations

from typing import Optional

# ====================================================================== #
#                         Алгоритм SA-IS                                 #
# ====================================================================== #


class SAIS:
    """
    Алгоритм SA-IS (Suffix Array by Induced Sorting).

    Строит суффиксный массив за линейное время O(n) в среднем случае.

    Основная идея:
      1. Классифицируем суффиксы на S-type (smaller) и L-type (larger).
      2. Находим LMS-суффиксы (Left-Most S-type) — ключевые позиции.
      3. Сортируем LMS-подстроки с помощью индуцированной сортировки.
      4. Рекурсивно решаем задачу для уменьшенной строки из имён LMS-подстрок.
      5. Финально сортируем все суффиксы.
    """

    def __init__(self, text: str) -> None:
        """
        Инициализация SA-IS.

        :param text: строка с терминатором (терминатор должен быть уникальным
                     и лексикографически наименьшим символом).
        """
        self.text = text
        self.n = len(text)

        # Преобразуем строку в массив целых чисел для удобства.
        # Терминатор должен иметь код 0 (наименьший).
        self.s = self._text_to_ints(text)

        # Строим суффиксный массив.
        self.sa = self._sa_is(self.s)

    def _text_to_ints(self, text: str) -> list[int]:
        """
        Преобразует строку в массив целых чисел.
        Терминатор '$' получает код 0, остальные символы — их ASCII-коды + 1.

        :param text: исходная строка.
        :return: массив целых чисел.
        """
        return [0 if ch == "$" else ord(ch) + 1 for ch in text]

    def _classify_types(self, s: list[int]) -> list[bool]:
        """
        Классифицирует каждый суффикс как S-type или L-type.

        S-type (True): суффикс лексикографически меньше следующего суффикса.
        L-type (False): суффикс лексикографически больше следующего суффикса.

        Последний суффикс (только терминатор) всегда S-type.

        :param s: массив целых чисел (строка).
        :return: массив типов (True = S-type, False = L-type).
        """
        n = len(s)
        types = [False] * n

        # Последний суффикс — S-type.
        types[n - 1] = True

        # Идём справа налево.
        for i in range(n - 2, -1, -1):
            if s[i] < s[i + 1]:
                types[i] = True
            elif s[i] > s[i + 1]:
                types[i] = False
            else:
                # Если символы равны, тип такой же, как у следующего суффикса.
                types[i] = types[i + 1]

        return types

    def _get_lms_positions(self, types: list[bool]) -> list[int]:
        """
        Находит позиции LMS-суффиксов (Left-Most S-type).

        LMS-суффикс — это S-суффикс, предыдущий символ которого является L-суффиксом.

        :param types: массив типов суффиксов.
        :return: список позиций LMS-суффиксов.
        """
        lms_positions = []
        for i in range(1, len(types)):
            if types[i] and not types[i - 1]:
                lms_positions.append(i)
        return lms_positions

    def _is_lms_substring_equal(
        self, s: list[int], types: list[bool], i: int, j: int
    ) -> bool:
        """
        Проверяет, равны ли две LMS-подстроки, начинающиеся в позициях i и j.

        LMS-подстрока — это подстрока от LMS-позиции до следующей LMS-позиции (включительно).

        :param s: массив целых чисел.
        :param types: массив типов.
        :param i: начало первой LMS-подстроки.
        :param j: начало второй LMS-подстроки.
        :return: True, если подстроки равны.
        """
        if i == j:
            return True

        # Идём по символам, пока не достигнем конца LMS-подстроки.
        while True:
            # Проверяем, является ли текущая позиция LMS.
            is_lms_i = types[i] and (i == 0 or not types[i - 1])
            is_lms_j = types[j] and (j == 0 or not types[j - 1])

            # Если обе позиции LMS (и это не начало), то подстроки закончились.
            if i > 0 and j > 0 and is_lms_i and is_lms_j:
                return True
            # Если только одна позиция LMS, то подстроки разной длины.
            elif is_lms_i or is_lms_j:
                return False

            # Сравниваем символы и типы.
            if s[i] != s[j] or types[i] != types[j]:
                return False

            i += 1
            j += 1

            # Защита от выхода за границы.
            if i >= len(s) or j >= len(s):
                return False

    def _induced_sort(
        self, s: list[int], types: list[bool], lms_positions: list[int], sa: list[int]
    ) -> None:
        """
        Индуцированная сортировка LMS-суффиксов.

        Алгоритм:
          1. Помещаем LMS-суффиксы в SA в обратном порядке (стабильная сортировка).
          2. Индуцируем сортировку L-суффиксов (слева направо).
          3. Индуцируем сортировку S-суффиксов (справа налево).

        :param s: массив целых чисел.
        :param types: массив типов.
        :param lms_positions: позиции LMS-суффиксов.
        :param sa: суффиксный массив (будет заполнен).
        """
        n = len(s)

        # Инициализируем SA значениями -1 (не отсортировано).
        for i in range(n):
            sa[i] = -1

        # Шаг 1: Помещаем LMS-суффиксы в SA.
        # Идём в обратном порядке для стабильности.
        for pos in reversed(lms_positions):
            sa[self._get_bucket(s[pos])] = pos

        # Шаг 2: Индуцируем L-суффиксы (слева направо).
        for i in range(n):
            if sa[i] > 0 and not types[sa[i] - 1]:
                # Если sa[i] — S-суффикс, то sa[i]-1 — L-суффикс.
                # Помещаем его в соответствующую корзину.
                pos = sa[i] - 1
                bucket = self._get_bucket(s[pos])

                # Находим первую свободную позицию в корзине.
                while bucket < n and sa[bucket] != -1:
                    bucket += 1

                if bucket < n:
                    sa[bucket] = pos

        # Шаг 3: Индуцируем S-суффиксы (справа налево).
        for i in range(n - 1, -1, -1):
            if sa[i] > 0 and types[sa[i] - 1]:
                # Если sa[i] — L-суффикс, то sa[i]-1 — S-суффикс.
                pos = sa[i] - 1
                bucket = self._get_bucket(s[pos])

                # Находим последнюю свободную позицию в корзине.
                while bucket >= 0 and sa[bucket] != -1:
                    bucket -= 1

                if bucket >= 0:
                    sa[bucket] = pos

    def _get_bucket(self, char: int) -> int:
        """
        Возвращает индекс корзины для данного символа.
        В упрощённой версии просто возвращаем сам символ.

        :param char: символ (целое число).
        :return: индекс корзины.
        """
        return char

    def _name_lms_substrings(
        self, s: list[int], types: list[bool], lms_positions: list[int], sa: list[int]
    ) -> list[int]:
        """
        Присваивает имена LMS-подстрокам.

        Одинаковые LMS-подстроки получают одинаковые имена.

        :param s: массив целых чисел.
        :param types: массив типов.
        :param lms_positions: позиции LMS-суффиксов.
        :param sa: отсортированный суффиксный массив LMS-суффиксов.
        :return: массив имён для каждой LMS-подстроки.
        """
        n = len(s)
        names = [-1] * n

        current_name = 0
        prev_lms = -1

        # Проходим по отсортированным LMS-суффиксам.
        for i in range(n):
            if sa[i] in lms_positions:
                pos = sa[i]

                # Если это первая LMS-подстрока или она отличается от предыдущей.
                if prev_lms == -1 or not self._is_lms_substring_equal(
                    s, types, prev_lms, pos
                ):
                    current_name += 1

                names[pos] = current_name
                prev_lms = pos

        return names

    def _sa_is(self, s: list[int]) -> list[int]:
        """
        Главный алгоритм SA-IS.

        :param s: массив целых чисел (строка с терминатором).
        :return: суффиксный массив.
        """
        n = len(s)

        # Базовый случай: если строка очень короткая, используем простую сортировку.
        if n <= 2:
            sa = list(range(n))
            sa.sort(key=lambda i: s[i:])
            return sa

        # Шаг 1: Классифицируем типы суффиксов.
        types = self._classify_types(s)

        # Шаг 2: Находим LMS-позиции.
        lms_positions = self._get_lms_positions(types)

        # Шаг 3: Индуцированная сортировка LMS-суффиксов.
        sa = [-1] * n
        self._induced_sort(s, types, lms_positions, sa)

        # Шаг 4: Присваиваем имена LMS-подстрокам.
        names = self._name_lms_substrings(s, types, lms_positions, sa)

        # Шаг 5: Создаём уменьшенную строку из имён LMS-подстрок.
        reduced_s = [names[pos] for pos in lms_positions if names[pos] != -1]

        # Если все LMS-подстроки уникальны, то мы уже отсортировали все суффиксы.
        if len(set(reduced_s)) == len(reduced_s):
            return sa

        # Шаг 6: Рекурсивно решаем задачу для уменьшенной строки.
        reduced_sa = self._sa_is(reduced_s)

        # Шаг 7: Используем результат рекурсии для финальной сортировки LMS-суффиксов.
        sorted_lms = [lms_positions[i] for i in reduced_sa]

        # Шаг 8: Финальная индуцированная сортировка всех суффиксов.
        self._induced_sort(s, types, sorted_lms, sa)

        return sa


# ====================================================================== #
#                         FM-индекс                                      #
# ====================================================================== #


class FMIndex:
    """
    FM-индекс — самоиндексирующаяся структура данных.

    Использует SA-IS для построения суффиксного массива за O(n).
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

        # Строим BWT и суффиксный массив с помощью SA-IS.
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
        Строит BWT и суффиксный массив с помощью SA-IS.

        :param text: строка с терминатором.
        :return: кортеж (bwt, sa).
        """
        # Используем SA-IS для построения суффиксного массива.
        sais = SAIS(text)
        sa = sais.sa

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
    """Демонстрация работы FM-индекса с SA-IS."""
    text = "mississippi"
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
