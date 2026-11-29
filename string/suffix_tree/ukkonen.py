from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterator


@dataclass(slots=True)
class SuffixNode:
    """Узел суффиксного дерева.

    Атрибуты:
        children:     Словарь «символ → дочерний узел».
        suffix_link:  Суффиксная ссылка.
        start, end:   Индексы ребра [start, end] в исходной строке.
                      end == -1 означает «открытое» ребро (лист).
    """

    children: dict[str, SuffixNode] = field(default_factory=dict)
    suffix_link: SuffixNode | None = None
    start: int = -1
    end: int = -1


class SuffixTree:
    """Суффиксное дерево по алгоритму Укконена (полностью итеративное).

    Все методы итеративные — нет рекурсии, нет риска RecursionError.
    """

    def __init__(self, text: str) -> None:
        if not text:
            raise ValueError("Текст не может быть пустым")

        # Добавляем уникальный терминатор
        if not text.endswith("$"):
            text = text + "$"
        self._text: str = text
        self._n: int = len(text)

        # Корень
        self.root: SuffixNode = SuffixNode()
        self.root.suffix_link = self.root

        # Active point
        self._active_node: SuffixNode = self.root
        self._active_edge: int = -1
        self._active_length: int = 0

        # Индекс последнего добавленного символа
        self._last_e: int = -1

        # Последний созданный внутренний узел (для суф. ссылок)
        self._internal_node: SuffixNode | None = None

        # Строим дерево
        self._build()

        # Финализируем: устанавливаем end для всех «открытых» листьев
        self._finalize()

    def _build(self) -> None:
        """Итеративное построение дерева символ за символом."""
        for i in range(self._n):
            self._last_e = i
            self._internal_node = None
            self._extend(i)

    def _extend(self, i: int) -> None:
        """Итеративная обработка одного символа text[i].

        Вместо рекурсии используем явный цикл с суффиксными ссылками.
        """
        text = self._text
        char = text[i]

        # Инициализация active edge для первого символа
        if self._active_edge == -1:
            self._active_edge = i

        # Основной цикл: поднимаемся по суффиксным ссылкам
        while True:
            active_node = self._active_node

            # Проверяем, есть ли ребро из active_node с символом char
            if char not in active_node.children:
                # ПРАВИЛО 2: создаём новый лист
                leaf = SuffixNode(start=i, end=-1)
                active_node.children[char] = leaf

                # Устанавливаем суф. ссылку, если был предыдущий split
                if self._internal_node is not None:
                    self._internal_node.suffix_link = active_node
                    self._internal_node = None
            else:
                # Ребро есть — идём по нему
                next_node = active_node.children[char]
                edge_len = (
                    (self._last_e if next_node.end == -1 else next_node.end)
                    - next_node.start
                    + 1
                )

                if self._active_length >= edge_len:
                    # Активная точка за концом ребра — спускаемся дальше
                    self._active_node = next_node
                    self._active_length -= edge_len
                    self._active_edge = next_node.start + edge_len
                    continue  # повторяем с нового active_node

                # Активная точка внутри ребра
                edge_char_pos = next_node.start + self._active_length
                if text[edge_char_pos] == char:
                    # ПРАВИЛО 1: символ совпадает, суффикс уже есть
                    self._active_length += 1

                    if self._internal_node is not None:
                        self._internal_node.suffix_link = active_node
                        self._internal_node = None
                    break

                # ПРАВИЛО 3: символ не совпадает — раскалываем ребро
                split = SuffixNode(
                    start=next_node.start, end=next_node.start + self._active_length - 1
                )
                active_node.children[char] = split

                # Переподвешиваем старое ребро
                next_node.start += self._active_length
                split.children[text[next_node.start]] = next_node

                # Создаём новый лист
                leaf = SuffixNode(start=i, end=-1)
                split.children[char] = leaf

                # Суффиксная ссылка split → active_node
                split.suffix_link = active_node

                # Связываем с предыдущим split, если был
                if self._internal_node is not None:
                    self._internal_node.suffix_link = split
                self._internal_node = split

            # Поднимаемся по суффиксной ссылке
            if active_node is self.root:
                if self._active_length > 0:
                    self._active_length -= 1
                    self._active_edge = self._last_e - self._active_length + 1
                break
            else:
                self._active_node = active_node.suffix_link  # type: ignore[assignment]

    def _finalize(self) -> None:
        """Итеративная финализация: устанавливаем end для всех листьев.

        Используем явный стек вместо рекурсии.
        """
        stack: list[SuffixNode] = [self.root]
        while stack:
            node = stack.pop()
            if node.end == -1:
                # «Открытый» лист — устанавливаем end в конец текста
                node.end = self._n - 1
            else:
                # Внутренний узел — добавляем детей в стек
                stack.extend(node.children.values())

    def find(self, pattern: str) -> list[int]:
        """Итеративный поиск всех вхождений pattern."""
        node = self._find_node(pattern)
        if node is None:
            return []
        return sorted(self._collect_leaves(node))

    def contains(self, pattern: str) -> bool:
        """Итеративная проверка наличия подстроки."""
        return self._find_node(pattern) is not None

    def _find_node(self, pattern: str) -> SuffixNode | None:
        """Итеративный спуск по дереву."""
        node = self.root
        i = 0
        while i < len(pattern):
            char = pattern[i]
            if char not in node.children:
                return None
            child = node.children[char]
            edge_len = child.end - child.start + 1
            remaining = len(pattern) - i

            if remaining <= edge_len:
                # Паттерн заканчивается внутри ребра
                for k in range(remaining):
                    if self._text[child.start + k] != pattern[i + k]:
                        return None
                return child

            # Проверяем всё ребро и идём дальше
            for k in range(edge_len):
                if self._text[child.start + k] != pattern[i + k]:
                    return None
            i += edge_len
            node = child
        return node

    def _collect_leaves(self, node: SuffixNode) -> Iterator[int]:
        """Итеративный сбор позиций всех листьев в поддереве."""
        stack: list[SuffixNode] = [node]
        while stack:
            cur = stack.pop()
            if not cur.children:
                # Лист — его start = позиция суффикса
                yield cur.start
            else:
                stack.extend(cur.children.values())

    def pretty(self) -> str:
        """Итеративная визуализация дерева."""
        lines: list[str] = []
        stack: list[tuple[SuffixNode, str, str]] = [(self.root, "", "ROOT")]

        while stack:
            node, prefix, label = stack.pop()
            lines.append(f"{prefix}{label}")

            # Добавляем детей в обратном порядке (для правильного порядка)
            children_items = list(node.children.items())
            for char, child in reversed(children_items):
                edge_label = self._text[child.start : child.end + 1]
                sl_marker = " →" if child.suffix_link is not None else ""
                child_prefix = prefix + "  "
                child_label = f"└─[{edge_label}]({char}){sl_marker}"
                stack.append((child, child_prefix, child_label))

        return "\n".join(lines)


# ====================================================================== #
# Пример использования                                                    #
# ====================================================================== #

if __name__ == "__main__":
    text = "banana"
    tree = SuffixTree(text)

    print("Текст:", repr(text))
    print("Дерево:")
    print(tree.pretty())
    print()

    for pattern in ("an", "ana", "ban", "na", "xyz", "a"):
        positions = tree.find(pattern)
        print(f"find({pattern!r}) = {positions}")
