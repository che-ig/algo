class Solution_classic:
    def uniquePaths(self, m: int, n: int) -> int:
        # вся таблица сразу 1: первая строка и столбец — базовые
        dp = [[1] * n for _ in range(m)]
        for i in range(1, m):
            for j in range(1, n):
                # сверху + слева
                dp[i][j] = dp[i - 1][j] + dp[i][j - 1]
        return dp[m - 1][n - 1]


class Solution:
    def uniquePaths(self, m: int, n: int) -> int:
        # Храним только одну строку dp длиной n
        dp = [1] * n

        for i in range(1, m):
            for j in range(1, n):
                dp[j] = dp[j] + dp[j - 1]
                # dp[j] (старое) = значение сверху (из предыдущей строки)
                # dp[j-1] (новое) = значение слева (из текущей строки)

        return dp[n - 1]


# --- Примеры использования и тестирования ---
if __name__ == "__main__":
    solution = Solution()

    # Пример 1: сетка 3 x 7
    m1, n1 = 3, 7
    # Ожидаемый вывод: 28
    print(f"Пример 1 (m={m1}, n={n1}): {solution.uniquePaths(m1, n1)}")

    # Пример 2: сетка 3 x 2
    m2, n2 = 3, 2
    # Ожидаемый вывод: 3
    print(f"Пример 2 (m={m2}, n={n2}): {solution.uniquePaths(m2, n2)}")

    # Пример 3: квадратная сетка 3 x 3
    m3, n3 = 3, 3
    # Ожидаемый вывод: 6
    print(f"Пример 3 (m={m3}, n={n3}): {solution.uniquePaths(m3, n3)}")

    # Пример 4: минимальная сетка 1 x 1
    m4, n4 = 1, 1
    # Ожидаемый вывод: 1 (робот уже на месте)
    print(f"Пример 4 (m={m4}, n={n4}): {solution.uniquePaths(m4, n4)}")
