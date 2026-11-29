def build_suffix_array(text: str) -> list[int]:
    """
    Строит суффиксный массив для заданной строки, используя алгоритм
    префиксного удвоения (Prefix Doubling) и поразрядную сортировку (Radix Sort).

    :param text: Входная строка.
    :return: Список индексов, представляющих отсортированные суффиксы.
    """
    if not text:
        return []

    # 1. Подготовка данных и добавление.sentinel (символа-терминатора)
    # Маппим все уникальные символы в целые числа для ускорения сортировки.
    # Это также позволяет корректно работать с любым Unicode.
    unique_chars: list[str] = sorted(set(text))
    char_map: dict[str, int] = {char: i for i, char in enumerate(unique_chars)}

    # Преобразуем строку в массив целых чисел
    s: list[int] = [char_map[c] for c in text]

    # Добавляем sentinel (символ конца строки).
    # Он должен быть строго меньше любого другого символа, поэтому берем -1.
    s.append(-1)
    n: int = len(s)

    # 2. Начальная сортировка (k = 1)
    # Сортируем суффиксы по первому символу с помощью Counting Sort.
    max_char: int = max(s)
    count: list[int] = [0] * (max_char + 2)  # +2, чтобы сдвинуть -1 в 0

    for char in s:
        count[char + 1] += 1

    # Считаем префиксные суммы
    for i in range(1, max_char + 2):
        count[i] += count[i - 1]

    # p - это наш суффиксный массив (индексы отсортированных суффиксов)
    p: list[int] = [0] * n
    # Идем с конца для сохранения стабильности сортировки
    for i in range(n - 1, -1, -1):
        count[s[i] + 1] -= 1
        p[count[s[i] + 1]] = i

    # c - массив эквивалентности (рангов).
    # Одинаковые символы получают одинаковый ранг.
    c: list[int] = [0] * n
    classes: int = 1
    c[p[0]] = 0

    for i in range(1, n):
        if s[p[i]] != s[p[i - 1]]:
            classes += 1
        c[p[i]] = classes - 1

    # 3. Основной цикл префиксного удвоения
    k: int = 1
    while classes < n:
        # На каждом шаге мы сортируем суффиксы по парам рангов:
        # (c[i], c[i + k]).
        # Используем Radix Sort (два прохода Counting Sort) для сортировки пар за O(N).
        p = _radix_sort_pairs(p, c, k, n, classes - 1)

        # Пересчитываем классы эквивалентности для новых пар
        new_c: list[int] = [0] * n
        classes = 1
        new_c[p[0]] = 0

        for i in range(1, n):
            # Текущая пара
            curr1: int = c[p[i]]
            curr2: int = c[p[i] + k] if p[i] + k < n else -1

            # Предыдущая пара
            prev1: int = c[p[i - 1]]
            prev2: int = c[p[i - 1] + k] if p[i - 1] + k < n else -1

            # Если пары различаются, увеличиваем номер класса
            if curr1 != prev1 or curr2 != prev2:
                classes += 1
            new_c[p[i]] = classes - 1

        c = new_c
        k *= 2  # Удваиваем длину сравниваемого префикса

    # 4. Финализация
    # Первый элемент в p всегда указывает на sentinel (индекс n-1),
    # так как он самый маленький. Убираем его из результата.
    return p[1:]


def _radix_sort_pairs(
    p: list[int], c: list[int], k: int, n: int, max_rank: int
) -> list[int]:
    """
    Вспомогательная функция для поразрядной сортировки пар (c[i], c[i+k]).
    Сортировка выполняется за O(N) с использованием Counting Sort.

    :param p: Текущий суффиксный массив.
    :param c: Текущие классы эквивалентности (ранги).
    :param k: Текущий шаг удвоения.
    :param n: Длина строки с sentinel.
    :param max_rank: Максимальное значение ранга.
    :return: Новый отсортированный суффиксный массив.
    """
    # --- Проход 1: Сортировка по ВТОРОМУ ключу (c[i + k]) ---
    # Если i + k >= n, ключ равен -1. Сдвигаем все значения на +1,
    # чтобы диапазон был [0, max_rank + 1].
    count2: list[int] = [0] * (max_rank + 2)
    for i in p:
        key2: int = c[i + k] + 1 if i + k < n else 0
        count2[key2] += 1

    for i in range(1, max_rank + 2):
        count2[i] += count2[i - 1]

    p2: list[int] = [0] * n
    for i in reversed(p):
        key2 = c[i + k] + 1 if i + k < n else 0
        count2[key2] -= 1
        p2[count2[key2]] = i

    # --- Проход 2: Сортировка по ПЕРВОМУ ключу (c[i]) ---
    # Диапазон значений [0, max_rank]
    count1: list[int] = [0] * (max_rank + 1)
    for i in p2:
        count1[c[i]] += 1

    for i in range(1, max_rank + 1):
        count1[i] += count1[i - 1]

    p3: list[int] = [0] * n
    for i in reversed(p2):
        count1[c[i]] -= 1
        p3[count1[c[i]]] = i

    return p3


# ==========================================
# Пример использования и тестирование
# ==========================================
if __name__ == "__main__":
    text = "abaab"
    sa = build_suffix_array(text)

    print(f"Строка: '{text}'")
    print(f"Суффиксный массив: {sa}")

    # Проверка: выведем сами отсортированные суффиксы
    print("\nОтсортированные суффиксы:")
    for index in sa:
        print(f"{index}: {text[index:]}")
