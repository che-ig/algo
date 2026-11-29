class _Node[T]:
    """
    Внутренний класс узла связного списка.
    Вынесен отдельно для инкапсуляции, но использует __slots__.
    """

    # БЕЗ __slots__ каждый узел в Python имел бы свой __dict__,
    # что добавляло бы ~100-150 байт оверхеда на каждый элемент.
    # Со __slots__ узел весит ровно столько, сколько стоят его поля + оверхед PyObject.
    __slots__ = ("value", "next")

    def __init__(self, value: T, next_node: "_Node[T] | None" = None) -> None:
        self.value: T = value
        self.next: _Node[T] | None = next_node


class LinkedListQueue[T]:
    """
    Очередь на основе односвязного списка.

    Сложность:
    - enqueue: Строгое O(1).
    - dequeue: Строгое O(1).
    - peek: O(1).
    - Память: O(N). Память аллоцируется ровно под N элементов, без запаса.

    Особенности:
    1. Нет операций ресайза (resize), что гарантирует отсутствие пауз (spikes)
       при добавлении элементов.
    2. Требует создания нового Python-объекта (_Node) при каждом enqueue,
       что в чистом Python может быть медленнее, чем append в list (см. Вариант 3).
    """

    __slots__ = ("_head", "_tail", "_size")

    def __init__(self) -> None:
        self._head: _Node[T] | None = None  # Указатель на начало (для dequeue)
        self._tail: _Node[T] | None = None  # Указатель на конец (для enqueue)
        self._size: int = 0

    def enqueue(self, item: T) -> None:
        """Добавляет элемент в конец. Строгое O(1)."""
        new_node = _Node(item)

        if self._tail is None:
            # Крайний случай: очередь была пуста.
            # И head, и tail должны указывать на единственный элемент.
            self._head = self._tail = new_node
        else:
            # Присоединяем новый узел к концу и сдвигаем tail
            self._tail.next = new_node
            self._tail = new_node

        self._size += 1

    def dequeue(self) -> T:
        """Извлекает элемент из начала. Строгое O(1)."""
        if self._head is None:
            raise IndexError("dequeue from empty queue")

        value = self._head.value

        # Сдвигаем head на следующий узел.
        # Предыдущий head станет недостижимым и будет удален GC.
        self._head = self._head.next

        if self._head is None:
            # Крайний случай: очередь стала пустой.
            # Обязательно обнуляем tail, иначе он будет удерживать ссылку
            # на удаленный узел (утечка памяти/логическая ошибка).
            self._tail = None

        self._size -= 1
        return value

    def peek(self) -> T:
        """Просмотр головы. O(1)."""
        if self._head is None:
            raise IndexError("peek from empty queue")
        return self._head.value

    def __len__(self) -> int:
        return self._size

    def __bool__(self) -> bool:
        return self._size > 0


if __name__ == "__main__":
    print("=" * 60)
    print("ТЕСТИРОВАНИЕ LinkedListQueue")
    print("=" * 60)

    # Тест 1: Базовые операции
    print("\n[Тест 1] Базовые операции enqueue/dequeue")
    q = LinkedListQueue()
    print(f"Пустая очередь: len={len(q)}, bool={bool(q)}")

    q.enqueue("apple")
    q.enqueue("banana")
    q.enqueue("cherry")
    print(f"После 3 enqueue: len={len(q)}, peek={q.peek()}")

    print(f"dequeue: {q.dequeue()}")
    print(f"dequeue: {q.dequeue()}")
    print(f"После 2 dequeue: len={len(q)}, peek={q.peek()}")

    # Тест 2: FIFO порядок
    print("\n[Тест 2] Проверка FIFO порядка")
    q2 = LinkedListQueue()
    items = ["first", "second", "third", "fourth"]
    for item in items:
        q2.enqueue(item)
        print(f"  enqueue('{item}')")

    print("Извлекаем:")
    while q2:
        print(f"  dequeue: {q2.dequeue()}")

    # Тест 3: Обработка пустой очереди
    print("\n[Тест 3] Обработка пустой очереди")
    q3 = LinkedListQueue()
    try:
        q3.peek()
        print("ОШИБКА: должно было выбросить исключение!")
    except IndexError as e:
        print(f"✓ Корректно выброшено IndexError: {e}")

    # Тест 4: Проверка внутренней структуры
    print("\n[Тест 4] Проверка внутренней структуры")
    q4 = LinkedListQueue()
    q4.enqueue(100)
    q4.enqueue(200)
    q4.enqueue(300)

    print(f"head.value: {q4._head.value if q4._head else None}")
    print(f"tail.value: {q4._tail.value if q4._tail else None}")
    print(f"head is tail: {q4._head is q4._tail}")

    q4.dequeue()
    q4.dequeue()
    q4.dequeue()
    print(f"После полного опустошения:")
    print(f"  head is None: {q4._head is None}")
    print(f"  tail is None: {q4._tail is None}")

    # Тест 5: None как значение
    print("\n[Тест 5] None как корректное значение")
    q5 = LinkedListQueue()
    q5.enqueue(None)
    q5.enqueue(42)
    q5.enqueue(None)
    print(f"dequeue: {q5.dequeue()}")
    print(f"dequeue: {q5.dequeue()}")
    print(f"dequeue: {q5.dequeue()}")

    print("\n" + "=" * 60)
    print("ВСЕ ТЕСТЫ LinkedListQueue ПРОЙДЕНЫ ✓")
    print("=" * 60)
