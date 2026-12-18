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
        Возвращает обход бинарного дерева по уровням снизу вверх через DFS.

        Args:
            root: Корень бинарного дерева (или None).

        Returns:
            Список списков целых чисел — значения узлов по уровням, от листьев к корню.
        """
        levels: list[list[int]] = []

        def dfs(node: TreeNode | None, depth: int) -> None:
            """
            Рекурсивный DFS-обход с отслеживанием глубины.

            Args:
                node: Текущий обрабатываемый узел.
                depth: Глубина текущего узла (0 для корня).
            """
            if node is None:
                return

            # Если мы достигли нового уровня, добавляем пустой список для него
            if depth == len(levels):
                levels.append([])

            # Добавляем значение узла в список соответствующего уровня
            levels[depth].append(node.val)

            # Рекурсивно обходим левого и правого потомков
            dfs(node.left, depth + 1)
            dfs(node.right, depth + 1)

        # Запускаем DFS с корня на глубине 0
        dfs(root, 0)

        # Переворачиваем результат: от листьев к корню
        levels.reverse()

        return levels
