from collections import deque


class Solution:
    def allPathsSourceTarget(self, graph: list[list[int]]) -> list[list[int]]:
        """
        Находит все пути от узла 0 к узлу n-1 через BFS.

        Args:
            graph: Список смежности графа.

        Returns:
            Список всех путей от 0 к n-1.
        """
        n = len(graph)
        target = n - 1

        # Очередь хранит полные пути (а не просто узлы)
        queue: deque[list[int]] = deque()
        queue.append([0])  # Начинаем с пути [0]

        all_paths: list[list[int]] = []

        while queue:
            # Извлекаем текущий путь из очереди
            current_path = queue.popleft()

            # Последний узел в текущем пути
            current_node = current_path[-1]

            # Если достигли целевого узла, сохраняем путь
            if current_node == target:
                all_paths.append(current_path)
                continue  # Не исследуем соседей целевого узла

            # Добавляем в очередь все пути, расширенные на одного соседа
            for neighbor in graph[current_node]:
                # Создаём новый путь (копию + сосед)
                new_path = current_path + [neighbor]
                queue.append(new_path)

        return all_paths
