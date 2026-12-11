"""
Реализация алгоритма Эдмондса — Карпа для поиска максимального потока.

Алгоритм является частным случаем метода Форда — Фалкерсона, в котором
дополняющий путь выбирается кратчайшим по числу рёбер (поиск в ширину, BFS).

Сложность: O(V * E^2) — строго полиномиальная, не зависит от величин ёмкостей.
Гарантия завершения: для любых рациональных пропускных способностей.

Пример использования:
    solver = EdmondsKarp(n=6)
    solver.add_edge(0, 1, 16)
    solver.add_edge(0, 2, 13)
    ...
    flow = solver.max_flow(source=0, sink=5)
"""

from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass
from typing import Final

# ---------------------------------------------------------------------------
# Типы
# ---------------------------------------------------------------------------

Vertex = int
Capacity = int
Flow = int


# ---------------------------------------------------------------------------
# Структура ребра (единообразно с Dinic и PushRelabel)
# ---------------------------------------------------------------------------


@dataclass(slots=True)
class _Edge:
    """
    Ребро в остаточной сети.

    Прямое и обратное рёбра хранятся парами:
      - прямое ребро имеет чётный индекс 2*i,
      - обратное ребро — нечётный индекс 2*i + 1.
    Доступ к обратному ребру: edges[edge.rev].

    Атрибуты:
        to:   конечная вершина ребра.
        cap:  пропускная способность ребра.
        flow: текущий поток по ребру (может быть отрицательным для обратных).
        rev:  индекс обратного ребра в списке _edges.
    """

    to: Vertex
    cap: Capacity
    flow: Flow = 0
    rev: int = 0


# ---------------------------------------------------------------------------
# Алгоритм Эдмондса — Карпа
# ---------------------------------------------------------------------------


class EdmondsKarp:
    """
    Алгоритм Эдмондса — Карпа для поиска максимального потока.

    На каждой итерации BFS находит кратчайший (по числу рёбер) дополняющий
    путь из истока в сток в остаточной сети. Поток вдоль пути увеличивается
    на величину «узкого места» — минимальной остаточной пропускной способности
    рёбер пути.

    Свойства:
      - Строго полиномиальная сложность O(V * E^2).
      - Число итераций ограничено O(V * E).
      - Корректен для любых рациональных пропускных способностей.
      - Прост в реализации и отладке.

    Ограничения:
      - На больших разреженных графах уступает алгоритму Диница.
      - На плотных графах уступает push–relabel.
    """

    def __init__(self, n: Vertex) -> None:
        """
        Инициализирует граф на n вершинах (нумерация 0..n-1).

        Аргументы:
            n: количество вершин в графе.

        Исключения:
            ValueError: если n <= 0.
        """
        if n <= 0:
            raise ValueError(f"Количество вершин должно быть положительным: {n}")
        self._n: Final[Vertex] = n
        # Список смежности: для каждой вершины — список индексов рёбер в _edges.
        self._graph: list[list[int]] = [[] for _ in range(n)]
        # Все рёбра графа (прямые и обратные парами).
        self._edges: list[_Edge] = []

    def add_edge(self, u: Vertex, v: Vertex, capacity: Capacity) -> None:
        """
        Добавляет ориентированное ребро u -> v с заданной пропускной способностью.

        Автоматически создаёт обратное ребро v -> u с нулевой ёмкостью.
        Поддерживает параллельные рёбра (суммирует ёмкости).

        Аргументы:
            u:        начало ребра (0 <= u < n).
            v:        конец ребра (0 <= v < n).
            capacity: пропускная способность (>= 0).

        Исключения:
            ValueError: если u или v вне диапазона, capacity < 0, или u == v.
        """
        if not (0 <= u < self._n and 0 <= v < self._n):
            raise ValueError(f"Вершина вне диапазона: u={u}, v={v}, n={self._n}")
        if u == v:
            raise ValueError("Петли не поддерживаются")
        if capacity < 0:
            raise ValueError(f"Отрицательная пропускная способность: {capacity}")

        # Индексы прямого и обратного рёбер в списке _edges.
        idx_forward: Final[int] = len(self._edges)
        idx_backward: Final[int] = idx_forward + 1

        self._edges.append(_Edge(to=v, cap=capacity, rev=idx_backward))
        self._edges.append(_Edge(to=u, cap=0, rev=idx_forward))

        self._graph[u].append(idx_forward)
        self._graph[v].append(idx_backward)

    def _bfs(
        self,
        source: Vertex,
        sink: Vertex,
    ) -> tuple[list[int], list[int]]:
        """
        Ищет кратчайший дополняющий путь из source в sink методом BFS.

        Аргументы:
            source: вершина-исток.
            sink:   вершина-сток.

        Возвращает:
            Кортеж (parent_edge, path_flow), где:
              - parent_edge[v] — индекс ребра, по которому мы пришли в вершину v
                (для восстановления пути); -1, если вершина недостижима.
              - path_flow[v]   — максимальный поток, который можно протолкнуть
                по найденному пути от source до v.
        """
        parent_edge: list[int] = [-1] * self._n
        path_flow: list[Flow] = [0] * self._n
        path_flow[source] = math.inf

        queue: deque[Vertex] = deque([source])

        while queue:
            u = queue.popleft()
            for edge_idx in self._graph[u]:
                edge = self._edges[edge_idx]
                v = edge.to
                # Ребро доступно, если остаточная пропускная способность > 0
                # и вершина v ещё не посещена.
                residual = edge.cap - edge.flow
                if residual > 0 and parent_edge[v] == -1 and v != source:
                    parent_edge[v] = edge_idx
                    # Поток до v ограничен минимумом потока до u и ёмкости ребра.
                    path_flow[v] = min(path_flow[u], residual)
                    if v == sink:
                        # Сток достигнут — путь найден, можно завершать BFS.
                        return parent_edge, path_flow
                    queue.append(v)

        return parent_edge, path_flow

    def max_flow(self, source: Vertex, sink: Vertex) -> Flow:
        """
        Вычисляет максимальный поток из source в sink.

        Аргументы:
            source: вершина-исток.
            sink:   вершина-сток.

        Возвращает:
            Величину максимального потока.

        Исключения:
            ValueError: если source == sink или вершины вне диапазона.

        Сложность:
            Время:  O(V * E^2).
            Память: O(V + E).
        """
        if source == sink:
            raise ValueError("Источник и сток не могут совпадать")
        if not (0 <= source < self._n and 0 <= sink < self._n):
            raise ValueError("Вершина вне диапазона")

        total_flow: Flow = 0

        # Повторяем поиск кратчайшего дополняющего пути, пока он существует.
        while True:
            parent_edge, path_flow = self._bfs(source, sink)

            # Если сток недостижим — поток максимален.
            if parent_edge[sink] == -1:
                break

            # Величина потока вдоль найденного пути.
            pushed: Flow = path_flow[sink]
            total_flow += pushed

            # Обновляем потоки по всем рёбрам пути (от стока к истоку).
            v: Vertex = sink
            while v != source:
                edge_idx = parent_edge[v]
                edge = self._edges[edge_idx]
                # Увеличиваем поток по прямому ребру.
                edge.flow += pushed
                # Уменьшаем поток по обратному ребру (это позволяет «отменить»
                # ранее принятое решение — ключевая идея Форда — Фалкерсона).
                self._edges[edge.rev].flow -= pushed
                # Переходим к предыдущей вершине пути.
                v = self._edges[edge.rev].to

        return total_flow

    def get_flow_on_edge(self, u: Vertex, v: Vertex) -> Flow:
        """
        Возвращает суммарный поток по всем рёбрам u -> v.

        Если между u и v несколько параллельных рёбер, возвращает их сумму.
        Если рёбер нет или поток нулевой, возвращает 0.
        """
        total: Flow = 0
        for edge_idx in self._graph[u]:
            edge = self._edges[edge_idx]
            if edge.to == v and edge.flow > 0:
                total += edge.flow
        return total

    def get_min_cut(self, source: Vertex) -> set[Vertex]:
        """
        Возвращает множество вершин S минимального разреза (source ∈ S).

        Вычисляется как множество вершин, достижимых из source в остаточной
        сети после нахождения максимального потока (по теореме Форда — Фалкерсона).

        Аргументы:
            source: вершина-исток.

        Возвращает:
            Множество вершин S, образующих одну сторону минимального разреза.
        """
        visited: set[Vertex] = set()
        queue: deque[Vertex] = deque([source])
        visited.add(source)

        while queue:
            u = queue.popleft()
            for edge_idx in self._graph[u]:
                edge = self._edges[edge_idx]
                if edge.cap - edge.flow > 0 and edge.to not in visited:
                    visited.add(edge.to)
                    queue.append(edge.to)

        return visited

    @property
    def num_edges(self) -> int:
        """Возвращает количество прямых рёбер (без обратных)."""
        return len(self._edges) // 2


# ---------------------------------------------------------------------------
# Пример использования
# ---------------------------------------------------------------------------


def main() -> None:
    """Демонстрация работы алгоритма на классическом примере из CLRS."""

    # Граф: 6 вершин, рёбра (u, v, capacity).
    n: Final[Vertex] = 6
    edges: list[tuple[Vertex, Vertex, Capacity]] = [
        (0, 1, 16),
        (0, 2, 13),
        (1, 2, 10),
        (1, 3, 12),
        (2, 1, 4),
        (2, 4, 14),
        (3, 2, 9),
        (3, 5, 20),
        (4, 3, 7),
        (4, 5, 4),
    ]
    source: Final[Vertex] = 0
    sink: Final[Vertex] = 5

    solver = EdmondsKarp(n)
    for u, v, c in edges:
        solver.add_edge(u, v, c)

    flow = solver.max_flow(source, sink)

    print(f"Максимальный поток: {flow}")
    print(f"Количество прямых рёбер: {solver.num_edges}")
    print()
    print("Потоки по рёбрам:")
    for u, v, c in edges:
        f = solver.get_flow_on_edge(u, v)
        utilization = (f / c * 100) if c > 0 else 0.0
        print(f"  {u} -> {v}: поток {f:3d} / ёмкость {c:3d}  ({utilization:5.1f}%)")

    S = solver.get_min_cut(source)
    T = set(range(n)) - S
    print(f"\nМинимальный разрез: S = {sorted(S)}, T = {sorted(T)}")

    # Проверка: сумма потоков из истока должна равняться максимальному потоку.
    out_flow = sum(solver.get_flow_on_edge(source, v) for v in range(n))
    in_flow = sum(solver.get_flow_on_edge(v, sink) for v in range(n))
    print(f"\nПроверка баланса:")
    print(f"  Сумма потоков из истока: {out_flow}")
    print(f"  Сумма потоков в сток:    {in_flow}")
    print(f"  Максимальный поток:      {flow}")
    assert out_flow == in_flow == flow, "Нарушение баланса потока!"


if __name__ == "__main__":
    main()
