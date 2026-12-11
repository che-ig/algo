"""
Промышленная реализация алгоритмов максимального потока.

Включает:
  - Dinic: алгоритм Диница с оптимизацией current arc (O(V^2 * E)).
  - PushRelabel: алгоритм проталкивания предпотока с эвристиками
    highest-label, global relabeling и gap relabeling (O(V^2 * sqrt(E))).

Оба алгоритма используют структуру «прямое + обратное ребро» в одном
объекте, что даёт константный доступ к обратному ребру по индексу.
"""

from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass, field
from typing import Final, Protocol, runtime_checkable

# ---------------------------------------------------------------------------
# Типы
# ---------------------------------------------------------------------------

Vertex = int
Capacity = int  # Для практических задач используем int; float требует осторожности
Flow = int


# ---------------------------------------------------------------------------
# Структура ребра
# ---------------------------------------------------------------------------


@dataclass(slots=True)
class _Edge:
    """
    Ребро в остаточной сети.

    Прямое и обратное рёбра хранятся парами в списке рёбер графа:
    прямое ребро имеет чётный индекс 2*i, обратное — нечётный 2*i + 1.
    Доступ к обратному ребру: graph[to][rev].

    Атрибуты:
        to:   конечная вершина ребра.
        cap:  остаточная пропускная способность.
        flow: текущий поток по ребру (для восстановления ответа).
        rev:  индекс обратного ребра в списке смежности вершины `to`.
    """

    to: Vertex
    cap: Capacity
    flow: Flow = 0
    rev: int = 0


# ---------------------------------------------------------------------------
# Протокол для единообразного интерфейса
# ---------------------------------------------------------------------------


@runtime_checkable
class MaxFlowSolver(Protocol):
    """Протокол решателя задачи о максимальном потоке."""

    def add_edge(self, u: Vertex, v: Vertex, capacity: Capacity) -> None: ...
    def max_flow(self, source: Vertex, sink: Vertex) -> Flow: ...
    def get_flow_on_edge(self, u: Vertex, v: Vertex) -> Flow: ...
    def get_min_cut(self, source: Vertex) -> set[Vertex]: ...


# ---------------------------------------------------------------------------
# Алгоритм Диница
# ---------------------------------------------------------------------------


class Dinic:
    """
    Алгоритм Диница для поиска максимального потока.

    Оптимизации:
      - BFS строит слоистую сеть (layered graph).
      - DFS ищет блокирующий поток с оптимизацией current arc (ptr),
        что исключает повторный просмотр насыщенных рёбер.
      - Раннее завершение, если сток недостижим.

    Сложность: O(V^2 * E); на практике значительно быстрее теоретической оценки.
    Для единичных сетей: O(E * sqrt(V)).

    Пример использования:
        solver = Dinic(n=6)
        solver.add_edge(0, 1, 16)
        solver.add_edge(0, 2, 13)
        ...
        flow = solver.max_flow(source=0, sink=5)
    """

    def __init__(self, n: Vertex) -> None:
        """
        Инициализирует граф на n вершинах (нумерация 0..n-1).

        Аргументы:
            n: количество вершин в графе.
        """
        self._n: Final[Vertex] = n
        # Список смежности: для каждой вершины — список индексов рёбер в _edges.
        self._graph: list[list[int]] = [[] for _ in range(n)]
        # Все рёбра графа (прямые и обратные парами).
        self._edges: list[_Edge] = []

    def add_edge(self, u: Vertex, v: Vertex, capacity: Capacity) -> None:
        """
        Добавляет ориентированное ребро u -> v с заданной пропускной способностью.

        Автоматически создаёт обратное ребро v -> u с нулевой ёмкостью.
        Поддерживает параллельные рёбра.

        Аргументы:
            u:        начало ребра (0 <= u < n).
            v:        конец ребра (0 <= v < n).
            capacity: пропускная способность (>= 0).

        Исключения:
            ValueError: если u или v вне диапазона, либо capacity < 0.
            ValueError: если u == v (петли не поддерживаются).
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

    def _bfs(self, source: Vertex, sink: Vertex) -> bool:
        """
        Строит слоистую сеть (вычисляет расстояния от истока).

        Возвращает True, если сток достижим из истока в остаточной сети.
        """
        self._level = [-1] * self._n
        self._level[source] = 0
        queue: deque[Vertex] = deque([source])

        while queue:
            u = queue.popleft()
            for edge_idx in self._graph[u]:
                edge = self._edges[edge_idx]
                # Ребро доступно, если остаточная пропускная способность > 0
                # и конечная вершина ещё не помечена уровнем.
                if edge.cap - edge.flow > 0 and self._level[edge.to] == -1:
                    self._level[edge.to] = self._level[u] + 1
                    queue.append(edge.to)

        return self._level[sink] != -1

    def _dfs(
        self,
        u: Vertex,
        sink: Vertex,
        pushed: Flow,
    ) -> Flow:
        """
        Ищет дополняющий путь в слоистой сети и проталкивает поток.

        Аргументы:
            u:      текущая вершина.
            sink:   сток.
            pushed: максимальный поток, который можно протолкнуть до u.

        Возвращает: величину фактически протолкнутого потока.
        """
        if pushed == 0:
            return 0
        if u == sink:
            return pushed

        # Оптимизация current arc: начинаем просмотр с последнего использованного ребра.
        while self._ptr[u] < len(self._graph[u]):
            edge_idx = self._graph[u][self._ptr[u]]
            edge = self._edges[edge_idx]
            v = edge.to

            # Проверяем: ребро в следующем слое и имеет остаточную ёмкость.
            if self._level[u] + 1 != self._level[v] or edge.cap - edge.flow == 0:
                self._ptr[u] += 1
                continue

            # Рекурсивно пытаемся протолкнуть поток дальше.
            tr = self._dfs(v, sink, min(pushed, edge.cap - edge.flow))
            if tr == 0:
                # Тупик: из v нельзя достичь стока с положительным потоком.
                self._ptr[u] += 1
                continue

            # Обновляем потоки по прямому и обратному рёбрам.
            edge.flow += tr
            self._edges[edge.rev].flow -= tr
            return tr

        return 0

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
        """
        if source == sink:
            raise ValueError("Источник и сток не могут совпадать")
        if not (0 <= source < self._n and 0 <= sink < self._n):
            raise ValueError("Вершина вне диапазона")

        total_flow: Flow = 0

        # Повторяем фазы, пока сток достижим в остаточной сети.
        while self._bfs(source, sink):
            # Инициализируем указатели current arc для каждой вершины.
            self._ptr = [0] * self._n
            # На каждой фазе ищем блокирующий поток.
            while True:
                pushed = self._dfs(source, sink, math.inf)
                if pushed == 0:
                    break
                total_flow += pushed

        return total_flow

    def get_flow_on_edge(self, u: Vertex, v: Vertex) -> Flow:
        """
        Возвращает поток по ребру u -> v.

        Если между u и v несколько рёбер, возвращает сумму потоков.
        Если ребра нет, возвращает 0.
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
        сети после нахождения максимального потока.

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


# ---------------------------------------------------------------------------
# Алгоритм Push–Relabel (Highest-Label с эвристиками)
# ---------------------------------------------------------------------------


class PushRelabel:
    """
    Алгоритм проталкивания предпотока (push–relabel) с эвристиками.

    Эвристики:
      - highest-label: всегда выбирается активная вершина с максимальной высотой.
      - global relabeling: периодическое пересчёт высот обратным BFS от стока.
      - gap relabeling: если на некоторой высоте нет вершин, все вершины выше
        этой высоты поднимаются на уровень n.

    Сложность: O(V^2 * sqrt(E)) с эвристиками; на практике быстрее Диница
    на плотных графах и графах с большими ёмкостями.

    Пример использования:
        solver = PushRelabel(n=6)
        solver.add_edge(0, 1, 16)
        ...
        flow = solver.max_flow(source=0, sink=5)
    """

    def __init__(self, n: Vertex) -> None:
        self._n: Final[Vertex] = n
        self._graph: list[list[int]] = [[] for _ in range(n)]
        self._edges: list[_Edge] = []

    def add_edge(self, u: Vertex, v: Vertex, capacity: Capacity) -> None:
        """Добавляет ориентированное ребро u -> v (аналогично Dinic)."""
        if not (0 <= u < self._n and 0 <= v < self._n):
            raise ValueError(f"Вершина вне диапазона: u={u}, v={v}, n={self._n}")
        if u == v:
            raise ValueError("Петли не поддерживаются")
        if capacity < 0:
            raise ValueError(f"Отрицательная пропускная способность: {capacity}")

        idx_forward = len(self._edges)
        idx_backward = idx_forward + 1

        self._edges.append(_Edge(to=v, cap=capacity, rev=idx_backward))
        self._edges.append(_Edge(to=u, cap=0, rev=idx_forward))

        self._graph[u].append(idx_forward)
        self._graph[v].append(idx_backward)

    def _global_relabel(self, source: Vertex, sink: Vertex) -> None:
        """
        Пересчитывает высоты всех вершин обратным BFS от стока.

        Вершины, недостижимые из стока в остаточной сети, получают высоту n
        (фактически исключаются из дальнейшей работы).
        """
        self._height = [self._n] * self._n
        self._height[sink] = 0
        queue: deque[Vertex] = deque([sink])

        while queue:
            v = queue.popleft()
            for edge_idx in self._graph[v]:
                edge = self._edges[edge_idx]
                # Обратное ребро: если по прямому ребру (u -> v) есть поток,
                # то в остаточной сети есть ребро v -> u.
                u = edge.to
                if self._height[u] == self._n and self._edges[edge.rev].flow > 0:
                    self._height[u] = self._height[v] + 1
                    queue.append(u)

        # Источник должен быть достижим; если нет — поток уже максимален.
        if self._height[source] == self._n:
            self._height[source] = self._n

    def _push(self, u: Vertex, edge_idx: int) -> None:
        """
        Проталкивает избыток из вершины u по ребру edge_idx.
        """
        edge = self._edges[edge_idx]
        v = edge.to
        # Величина проталкивания: минимум избытка u и остаточной ёмкости ребра.
        delta = min(self._excess[u], edge.cap - edge.flow)
        edge.flow += delta
        self._edges[edge.rev].flow -= delta
        self._excess[u] -= delta
        self._excess[v] += delta

        # Если v стала активной (и не источник/сток), добавляем в активный список.
        if 0 < self._excess[v] < math.inf and v != self._source and v != self._sink:
            if self._height[v] < self._n:
                self._active[self._height[v]].append(v)

    def _relabel(self, u: Vertex) -> None:
        """
        Повышает высоту вершины u на 1 выше минимальной высоты соседа
        с положительной остаточной ёмкостью.
        """
        min_height = math.inf
        for edge_idx in self._graph[u]:
            edge = self._edges[edge_idx]
            if edge.cap - edge.flow > 0:
                min_height = min(min_height, self._height[edge.to])
        self._height[u] = min_height + 1

    def _gap_relabel(self, h: int) -> None:
        """
        Gap relabeling: если на высоте h нет вершин, все вершины с высотой > h
        поднимаются на уровень n (они больше не смогут проталкивать поток к стоку).
        """
        for v in range(self._n):
            if self._height[v] > h and self._height[v] < self._n:
                self._height[v] = self._n

    def max_flow(self, source: Vertex, sink: Vertex) -> Flow:
        """
        Вычисляет максимальный поток из source в sink.

        Аргументы:
            source: вершина-исток.
            sink:   вершина-сток.

        Возвращает:
            Величину максимального потока.
        """
        if source == sink:
            raise ValueError("Источник и сток не могут совпадать")
        if not (0 <= source < self._n and 0 <= sink < self._n):
            raise ValueError("Вершина вне диапазона")

        self._source = source
        self._sink = sink

        # Инициализация: высота источника = n, высота стока = 0.
        self._height = [0] * self._n
        self._height[source] = self._n

        # Избытки: насыщаем все рёбра из источника.
        self._excess = [0] * self._n
        for edge_idx in self._graph[source]:
            edge = self._edges[edge_idx]
            if edge.cap > 0:
                self._push(source, edge_idx)

        # Активные вершины по высотам (bucket structure).
        self._active: list[list[Vertex]] = [[] for _ in range(self._n + 1)]
        for v in range(self._n):
            if 0 < self._excess[v] < math.inf and v != source and v != sink:
                self._active[self._height[v]].append(v)

        # Счётчик для периодического global relabeling.
        relabel_counter = 0
        relabel_period = max(1, self._n // 2)

        # Основной цикл: обрабатываем активные вершины от максимальной высоты.
        current_height = self._n
        while current_height > 0:
            # Global relabeling каждые relabel_period операций.
            relabel_counter += 1
            if relabel_counter >= relabel_period:
                self._global_relabel(source, sink)
                # Перестраиваем активные списки.
                self._active = [[] for _ in range(self._n + 1)]
                for v in range(self._n):
                    if (
                        0 < self._excess[v] < math.inf
                        and v != source
                        and v != sink
                        and self._height[v] < self._n
                    ):
                        self._active[self._height[v]].append(v)
                current_height = self._n
                relabel_counter = 0

            # Ищем активную вершину на текущей высоте.
            while current_height > 0 and not self._active[current_height]:
                current_height -= 1
            if current_height == 0:
                break

            u = self._active[current_height].pop()

            # Пытаемся протолкнуть избыток.
            pushed = False
            for edge_idx in self._graph[u]:
                edge = self._edges[edge_idx]
                v = edge.to
                if edge.cap - edge.flow > 0 and self._height[u] == self._height[v] + 1:
                    self._push(u, edge_idx)
                    pushed = True
                    if self._excess[u] == 0:
                        break

            # Если не удалось протолкнуть — повышаем высоту.
            if self._excess[u] > 0:
                old_height = self._height[u]
                self._relabel(u)
                new_height = self._height[u]
                # Gap relabeling: если на старой высоте больше нет вершин.
                if not self._active[old_height] and old_height < self._n:
                    # Проверяем, есть ли ещё вершины на этой высоте.
                    has_vertex = False
                    for v in range(self._n):
                        if (
                            self._height[v] == old_height
                            and 0 < self._excess[v] < math.inf
                        ):
                            has_vertex = True
                            break
                    if not has_vertex:
                        self._gap_relabel(old_height)
                # Добавляем вершину в новый активный список.
                if new_height < self._n:
                    self._active[new_height].append(u)
                    current_height = max(current_height, new_height)

        return self._excess[sink]

    def get_flow_on_edge(self, u: Vertex, v: Vertex) -> Flow:
        """Возвращает поток по ребру u -> v (сумма по параллельным рёбрам)."""
        total: Flow = 0
        for edge_idx in self._graph[u]:
            edge = self._edges[edge_idx]
            if edge.to == v and edge.flow > 0:
                total += edge.flow
        return total

    def get_min_cut(self, source: Vertex) -> set[Vertex]:
        """Возвращает множество вершин S минимального разреза."""
        # После выполнения алгоритма S — вершины с высотой < n.
        return {v for v in range(self._n) if self._height[v] < self._n}


# ---------------------------------------------------------------------------
# Фабричная функция
# ---------------------------------------------------------------------------


def create_max_flow_solver(
    n: Vertex,
    *,
    algorithm: str = "dinic",
) -> MaxFlowSolver:
    """
    Создаёт решатель задачи о максимальном потоке.

    Аргументы:
        n:         количество вершин в графе.
        algorithm: "dinic" (по умолчанию) или "push_relabel".

    Возвращает:
        Экземпляр решателя, реализующий протокол MaxFlowSolver.

    Рекомендации по выбору:
      - "dinic": разреженные графы, умеренные ёмкости, олимпиадные задачи.
      - "push_relabel": плотные графы, большие ёмкости, решёточные структуры
        (сегментация изображений, компьютерное зрение).
    """
    if algorithm == "dinic":
        return Dinic(n)
    elif algorithm == "push_relabel":
        return PushRelabel(n)
    else:
        raise ValueError(
            f"Неизвестный алгоритм: {algorithm}. Используйте 'dinic' или 'push_relabel'."
        )


# ---------------------------------------------------------------------------
# Пример использования
# ---------------------------------------------------------------------------


def main() -> None:
    """Демонстрация работы на классическом примере из CLRS."""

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

    print("=" * 60)
    print("Алгоритм Диница")
    print("=" * 60)
    solver_dinic = create_max_flow_solver(n, algorithm="dinic")
    for u, v, c in edges:
        solver_dinic.add_edge(u, v, c)

    flow = solver_dinic.max_flow(source, sink)
    print(f"Максимальный поток: {flow}")
    print("Потоки по рёбрам:")
    for u, v, c in edges:
        f = solver_dinic.get_flow_on_edge(u, v)
        print(f"  {u} -> {v}: поток {f} / ёмкость {c}")

    S = solver_dinic.get_min_cut(source)
    print(f"Минимальный разрез: S = {S}, T = {set(range(n)) - S}")

    print()
    print("=" * 60)
    print("Алгоритм Push–Relabel")
    print("=" * 60)
    solver_pr = create_max_flow_solver(n, algorithm="push_relabel")
    for u, v, c in edges:
        solver_pr.add_edge(u, v, c)

    flow = solver_pr.max_flow(source, sink)
    print(f"Максимальный поток: {flow}")
    print("Потоки по рёбрам:")
    for u, v, c in edges:
        f = solver_pr.get_flow_on_edge(u, v)
        print(f"  {u} -> {v}: поток {f} / ёмкость {c}")

    S = solver_pr.get_min_cut(source)
    print(f"Минимальный разрез: S = {S}, T = {set(range(n)) - S}")


if __name__ == "__main__":
    main()
