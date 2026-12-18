from collections import deque


# Определение узла бинарного дерева (стандартное для LeetCode)
class TreeNode:
    """Узел бинарного дерева."""

    def __init__(
        self,
        val: int = 0,
        left: "TreeNode | None" = None,
        right: "TreeNode | None" = None,
    ) -> None:
        """
        Инициализирует узел бинарного дерева.

        Args:
            val: Значение, хранящееся в узле.
            left: Ссылка на левого потомка (или None).
            right: Ссылка на правого потомка (или None).
        """
        self.val = val
        self.left = left
        self.right = right


class Solution:
    def levelOrderBottom(self, root: TreeNode | None) -> list[list[int]]:
        """
        Возвращает обход бинарного дерева по уровням снизу вверх (от листьев к корню).

        Использует алгоритм BFS (поиск в ширину) для последовательного обхода
        каждого уровня дерева сверху вниз. Затем результат переворачивается,
        чтобы удовлетворить требованию задачи.

        Args:
            root: Корень бинарного дерева (или None, если дерево пустое).

        Returns:
            Список списков целых чисел, где каждый внутренний список содержит
            значения узлов одного уровня. Уровни расположены от листьев к корню.
        """
        # Edge case: если дерево пустое, возвращаем пустой список
        if root is None:
            return []

        # Итоговый список уровней (пока заполняется сверху вниз)
        levels: list[list[int]] = []

        # Инициализируем очередь для BFS.
        # На каждом шаге храним все узлы текущего уровня.
        queue: deque[TreeNode] = deque()
        queue.append(root)

        # Основной цикл BFS: обрабатываем дерево уровень за уровнем
        while queue:
            # Количество узлов на текущем уровне (фиксировано в начале итерации,
            # так как в процессе мы будем добавлять детей следующего уровня)
            level_size = len(queue)

            # Список для хранения значений узлов текущего уровня
            current_level: list[int] = []

            # Обрабатываем все узлы текущего уровня
            for _ in range(level_size):
                # Извлекаем узел из начала очереди
                node = queue.popleft()

                # Добавляем его значение в список текущего уровня
                current_level.append(node.val)

                # Если есть левый потомок — добавляем его в очередь
                # (он будет обработан на следующем уровне)
                if node.left is not None:
                    queue.append(node.left)

                # Если есть правый потомок — добавляем его в очередь
                if node.right is not None:
                    queue.append(node.right)

            # Добавляем заполненный уровень в результат
            levels.append(current_level)

        # Переворачиваем список уровней: из [корень, ..., листья]
        # получаем [листья, ..., корень]
        levels.reverse()

        return levels


# --- Примеры использования и тестирования ---
if __name__ == "__main__":
    solution = Solution()

    # Пример 1: root = [3, 9, 20, null, null, 15, 7]
    #         3
    #        / \
    #       9   20
    #          /  \
    #         15   7
    root1 = TreeNode(3)
    root1.left = TreeNode(9)
    root1.right = TreeNode(20, TreeNode(15), TreeNode(7))
    # Ожидаемый вывод: [[15, 7], [9, 20], [3]]
    print(f"Пример 1: {solution.levelOrderBottom(root1)}")

    # Пример 2: root = [1]
    root2 = TreeNode(1)
    # Ожидаемый вывод: [[1]]
    print(f"Пример 2: {solution.levelOrderBottom(root2)}")

    # Пример 3: root = [] (пустое дерево)
    # Ожидаемый вывод: []
    print(f"Пример 3: {solution.levelOrderBottom(None)}")
