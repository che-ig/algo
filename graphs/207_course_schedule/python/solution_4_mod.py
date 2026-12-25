class Solution:
    def canTakeInOrder(
        self,
        graph: dict[int, list[int]],
        order: list[int],
        strict: bool = False,
    ) -> bool:
        """
        Проверяет, можно ли пройти курсы в заданном порядке (справа налево),
        используя DFS. Обнаруживает циклы в графе и проверяет согласованность
        рёбер с заданным порядком.

        Args:
            graph: Словарь смежности графа зависимостей.
            order: Список курсов в порядке СПРАВА НАЛЕВО
                   (последний элемент — первый пройденный курс).
            strict: Режим строгой проверки (учитывает пререквизиты вне плана).

        Returns:
            True, если порядок прохождения валиден и в графе нет циклов
            среди курсов плана, иначе False.
        """
        # Фактическая последовательность прохождения (реверс порядка)
        sequence = order[::-1]

        # Позиция каждого курса в последовательности
        position: dict[int, int] = {course: idx for idx, course in enumerate(sequence)}

        # Множество курсов плана (для строгого режима)
        courses_set: set[int] = set(sequence)

        # Флаг валидности (используем список для изменения из замыкания)
        valid = [True]

        # Состояния узлов DFS:
        # 0 — не посещён
        # 1 — в процессе обхода (в текущем пути) — встреча такого узла = ЦИКЛ
        # 2 — полностью обработан
        state: dict[int, int] = {node: 0 for node in graph}

        def dfs(node: int) -> None:
            """
            Рекурсивный DFS-обход с обнаружением циклов и проверкой порядка.

            Args:
                node: Текущий узел для обхода.
            """
            # Ранний выход, если уже нашли нарушение
            if not valid[0]:
                return

            # --- ОБНАРУЖЕНИЕ ЦИКЛА ---
            # Если узел уже в состоянии 1, мы вернулись к нему по пути обхода —
            # это означает наличие цикла в графе.
            if state[node] == 1:
                valid[0] = False
                return

            # Если узел уже полностью обработан в другой ветви — пропускаем
            if state[node] == 2:
                return

            # Помечаем узел как «в процессе обхода»
            state[node] = 1

            # Обходим всех соседей (курсы, доступные после node)
            for neighbor in graph[node]:
                # --- Проверка согласованности ребра с порядком ---
                # Если оба конца ребра есть в плане, но node идёт ПОЗЖЕ neighbor —
                # это обратное ребро, нарушающее заданный порядок.
                if node in position and neighbor in position:
                    if position[node] >= position[neighbor]:
                        valid[0] = False
                        return

                # --- Строгий режим: пререквизит вне плана ---
                if strict and neighbor in courses_set and node not in courses_set:
                    valid[0] = False
                    return

                # Рекурсивный спуск в соседа
                if neighbor in state:
                    dfs(neighbor)

                # Ранний выход после рекурсии, если цикл/нарушение уже найдены
                if not valid[0]:
                    return

            # Узел полностью обработан — помечаем как завершённый
            state[node] = 2

        # Запускаем DFS от каждого узла (граф может быть несвязным)
        for node in graph:
            if state[node] == 0:
                dfs(node)
            if not valid[0]:
                break

        return valid[0]


# --- Примеры использования и тестирования ---
if __name__ == "__main__":
    solution = Solution()

    # НОВЫЙ граф с циклом 1 ↔ 3
    graph_with_cycle = {
        0: [1, 2, 5],
        1: [3, 5],
        2: [3],
        3: [1, 4, 5],  # ← обратное ребро 3 → 1 создаёт цикл
        4: [],
        5: [],
    }

    # Запрос: порядок [3, 1, 0] СПРАВА НАЛЕВО => фактическое прохождение 0 → 1 → 3
    order = [3, 1, 0]

    print(f"Граф с циклом, порядок {order}:")
    print(f"  Режим подмножества: {solution.canTakeInOrder(graph_with_cycle, order)}")
    # Вывод: False — обнаружен цикл 1 → 3 → 1

    print(
        f"  Строгий режим:      {solution.canTakeInOrder(graph_with_cycle, order, strict=True)}"
    )
    # Вывод: False — и цикл, и непройденный пререквизит 2 для курса 3
