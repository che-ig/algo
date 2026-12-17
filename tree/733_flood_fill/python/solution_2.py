class Solution:
    def floodFill(
        self,
        image: list[list[int]],
        sr: int,
        sc: int,
        color: int,
    ) -> list[list[int]]:
        """
        Выполняет заливку (flood fill) связной области пикселей через DFS (поиск в глубину).

        Рекурсивно посещает всех соседей стартового пикселя того же цвета
        и перекрашивает их.

        Args:
            image: Двумерный список целых чисел, представляющий изображение.
            sr: Индекс строки стартового пикселя.
            sc: Индекс столбца стартового пикселя.
            color: Новый цвет для заливки.

        Returns:
            Изменённое изображение после выполнения заливки.
        """
        original_color = image[sr][sc]

        # Edge case: если цвет не меняется — выходим сразу
        if original_color == color:
            return image

        rows = len(image)
        cols = len(image[0])

        def dfs(r: int, c: int) -> None:
            """
            Рекурсивная функция DFS для заливки связной области.

            Args:
                r: Индекс строки текущего пикселя.
                c: Индекс столбца текущего пикселя.
            """
            # Перекрашиваем текущий пиксель
            image[r][c] = color

            # Направления: вверх, вниз, влево, вправо
            directions = [(-1, 0), (1, 0), (0, -1), (0, 1)]

            for dr, dc in directions:
                nr, nc = r + dr, c + dc

                # Проверяем границы матрицы и цвет соседа
                if (
                    0 <= nr < rows
                    and 0 <= nc < cols
                    and image[nr][nc] == original_color
                ):
                    dfs(nr, nc)

        # Запускаем DFS со стартовой точки
        dfs(sr, sc)

        return image
