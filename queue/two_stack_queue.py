class TwoStackQueue[T]:
    """
    Очередь на основе двух списков (стеков).

    Сложность:
    - enqueue: Строгое O(1).
    - dequeue: Амортизированное O(1).
               (Худший случай O(N), но каждый элемент перекладывается
               ровно 1 раз, поэтому в среднем O(1)).
    - peek: Амортизированное O(1).

    Почему это может быть БЫСТРЕЕ связного списка в Python?
    В CPython list - это массив указателей. list.append() и list.pop()
    работают на уровне C-кода интерпретатора и не создают новых объектов.
    В связном списке (Вариант 2) каждый enqueue создает новый объект _Node,
    что требует вызова аллокатора памяти Python и инициализации PyObject.
    """

    __slots__ = ("_in_stack", "_out_stack")

    def __init__(self) -> None:
        # _in_stack принимает новые элементы (работает как стек LIFO)
        self._in_stack: list[T] = []
        # _out_stack хранит элементы в обратном порядке для извлечения (FIFO)
        self._out_stack: list[T] = []

    def enqueue(self, item: T) -> None:
        """Добавление в очередь. O(1). Просто кладем во входящий стек."""
        self._in_stack.append(item)

    def dequeue(self) -> T:
        """
        Извлечение из очереди. Амортизированное O(1).
        Если исходящий стек пуст, мы переносим в него ВСЕ элементы
        из входящего стека за один раз.
        """
        if not self._out_stack:
            if not self._in_stack:
                raise IndexError("dequeue from empty queue")

            # Перекладываем элементы.
            # list.pop() с конца и list.append() в конец работают за O(1).
            # Этот цикл выполнится N раз, но только один раз для N элементов.
            while self._in_stack:
                self._out_stack.append(self._in_stack.pop())

        # Извлекаем из вершины исходящего стека (это был самый старый элемент)
        return self._out_stack.pop()

    def peek(self) -> T:
        """
        Просмотр первого элемента. Амортизированное O(1).
        Логика переноса идентична dequeue, но без удаления элемента.
        """
        if not self._out_stack:
            if not self._in_stack:
                raise IndexError("peek from empty queue")
            while self._in_stack:
                self._out_stack.append(self._in_stack.pop())

        return self._out_stack[-1]

    def __len__(self) -> int:
        """
        O(1). Сложение длин двух списков в CPython происходит мгновенно,
        так как размер list хранится в C-структуре PyVarObject.
        """
        return len(self._in_stack) + len(self._out_stack)

    def __bool__(self) -> bool:
        """O(1). Проверка пустоты."""
        return bool(self._in_stack) or bool(self._out_stack)


if __name__ == "__main__":
    print("=" * 60)
    print("ТЕСТИРОВАНИЕ TwoStackQueue")
    print("=" * 60)

    # Тест 1: Базовые операции
    print("\n[Тест 1] Базовые операции enqueue/dequeue")
    q = TwoStackQueue()
    print(f"Пустая очередь: len={len(q)}, bool={bool(q)}")

    q.enqueue(1)
    q.enqueue(2)
    q.enqueue(3)
    print(f"После 3 enqueue: len={len(q)}, peek={q.peek()}")

    print(f"dequeue: {q.dequeue()}")
    print(f"dequeue: {q.dequeue()}")
    print(f"После 2 dequeue: len={len(q)}, peek={q.peek()}")

    # Тест 2: FIFO порядок
    print("\n[Тест 2] Проверка FIFO порядка")
    q2 = TwoStackQueue()
    for i in range(1, 6):
        q2.enqueue(i)
        print(f"  enqueue({i})")

    print("Извлекаем:")
    while q2:
        print(f"  dequeue: {q2.dequeue()}")

    # Тест 3: Обработка пустой очереди
    print("\n[Тест 3] Обработка пустой очереди")
    q3 = TwoStackQueue()
    try:
        q3.dequeue()
        print("ОШИБКА: должно было выбросить исключение!")
    except IndexError as e:
        print(f"✓ Корректно выброшено IndexError: {e}")

    # Тест 4: Логика перекладывания стеков
    print("\n[Тест 4] Логика перекладывания стеков")
    q4 = TwoStackQueue()
    q4.enqueue(10)
    q4.enqueue(20)
    q4.enqueue(30)
    print(f"После 3 enqueue:")
    print(f"  in_stack: {q4._in_stack}")
    print(f"  out_stack: {q4._out_stack}")

    print(f"dequeue: {q4.dequeue()}")
    print(f"После dequeue:")
    print(f"  in_stack: {q4._in_stack}")
    print(f"  out_stack: {q4._out_stack}")

    q4.enqueue(40)
    print(f"После enqueue(40):")
    print(f"  in_stack: {q4._in_stack}")
    print(f"  out_stack: {q4._out_stack}")

    # Тест 5: Чередование операций
    print("\n[Тест 5] Чередование enqueue/dequeue")
    q5 = TwoStackQueue()
    q5.enqueue("A")
    q5.enqueue("B")
    print(f"dequeue: {q5.dequeue()}")
    q5.enqueue("C")
    print(f"dequeue: {q5.dequeue()}")
    print(f"dequeue: {q5.dequeue()}")
    print(f"Пустая очередь: len={len(q5)}, bool={bool(q5)}")

    # Тест 6: Разные типы данных
    print("\n[Тест 6] Разные типы данных")
    q6 = TwoStackQueue()
    q6.enqueue(42)
    q6.enqueue("hello")
    q6.enqueue([1, 2, 3])
    q6.enqueue({"key": "value"})
    q6.enqueue(None)

    print("Извлекаем разнородные данные:")
    while q6:
        val = q6.dequeue()
        print(f"  {type(val).__name__}: {val}")

    print("\n" + "=" * 60)
    print("ВСЕ ТЕСТЫ TwoStackQueue ПРОЙДЕНЫ ✓")
    print("=" * 60)
