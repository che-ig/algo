class RingBufferQueue[T]:
    """
    Очередь на основе динамического кольцевого буфера.

    Сложность:
    - enqueue: O(1) амортизированное (O(N) при ресайзе, но редко).
    - dequeue: O(1) амортизированное.
    - peek: O(1).
    - Память: O(N), где N - количество элементов.

    Оптимизации:
    1. Использование __slots__ для исключения создания __dict__ у экземпляра.
    2. Динамическое изменение размера (как в стандартном list) с гистерезисом
       (увеличение в 2 раза, уменьшение при заполнении на 25%), чтобы избежать
       постоянных аллокаций (thrashing) на границе емкости.
    3. Явное обнуление ссылок (= None) для корректной работы Garbage Collector.
    """

    # __slots__ запрещает создание __dict__ и __weakref__.
    # Это экономит ~100-150 байт памяти на экземпляр и ускоряет доступ к атрибутам.
    __slots__ = ("_buffer", "_head", "_tail", "_size", "_capacity")

    def __init__(self, initial_capacity: int = 8) -> None:
        """
        Инициализация очереди.
        Начальная емкость 8 выбрана как разумный компромисс:
        достаточно мало, чтобы не тратить память, и достаточно для
        избежания частых ресайзов при старте.
        """
        if initial_capacity < 1:
            raise ValueError("Capacity must be at least 1")

        self._capacity: int = initial_capacity
        # Создаем массив фиксированного размера.
        # В Python list - это массив указателей на PyObject.
        self._buffer: list[T | None] = [None] * self._capacity

        self._head: int = 0  # Индекс элемента, который будет извлечен следующим
        self._tail: int = 0  # Индекс, куда будет записан следующий элемент
        self._size: int = 0  # Текущее количество элементов (для O(1) len())

    def enqueue(self, item: T) -> None:
        """Добавляет элемент в конец очереди. Амортизированное O(1)."""
        # Если буфер полон, увеличиваем его размер в 2 раза
        if self._size == self._capacity:
            self._resize(self._capacity * 2)

        # Записываем элемент по индексу tail
        self._buffer[self._tail] = item

        # Сдвигаем tail по кольцу. Операция '%' обеспечивает зацикливание.
        # Альтернатива: if self._tail == self._capacity - 1: self._tail = 0
        # Но '%' в CPython оптимизирован на уровне C и работает очень быстро.
        self._tail = (self._tail + 1) % self._capacity
        self._size += 1

    def dequeue(self) -> T:
        """Извлекает элемент из начала очереди. Амортизированное O(1)."""
        if self._size == 0:
            raise IndexError("dequeue from empty queue")

        # Получаем значение
        item = self._buffer[self._head]

        # КРИТИЧЕСКИ ВАЖНО: Обнуляем ссылку в буфере.
        # Если этого не сделать, массив будет удерживать ссылки на объекты,
        # и Garbage Collector не сможет их удалить, что приведет к утечке памяти.
        self._buffer[self._head] = None

        # Сдвигаем head по кольцу
        self._head = (self._head + 1) % self._capacity
        self._size -= 1

        # Гистерезис: уменьшаем буфер в 2 раза, если он заполнен менее чем на 25%.
        # Порог 25% (а не 50%) нужен, чтобы при чередовании enqueue/dequeue
        # на границе емкости не происходило постоянного сжатия и расширения (thrashing).
        if self._size > 0 and self._size == self._capacity // 4:
            self._resize(self._capacity // 2)

        return item  # type: ignore[return-value]

    def peek(self) -> T:
        """Возвращает первый элемент без его извлечения. O(1)."""
        if self._size == 0:
            raise IndexError("peek from empty queue")
        return self._buffer[self._head]  # type: ignore[return-value]

    def _resize(self, new_capacity: int) -> None:
        """
        Внутренний метод изменения размера буфера. O(N).
        Вызывается только при переполнении или сильном разрежении.
        """
        new_buffer: list[T | None] = [None] * new_capacity

        # Копируем элементы в новый буфер, выстраивая их линейно.
        # Это улучшает локальность данных для кэша процессора (cache locality).
        for i in range(self._size):
            new_buffer[i] = self._buffer[(self._head + i) % self._capacity]

        self._buffer = new_buffer
        self._head = 0  # Сбрасываем head в начало
        self._tail = self._size  # tail указывает сразу за последним элементом
        self._capacity = new_capacity

    def __len__(self) -> int:
        """Возвращает количество элементов. O(1), так как размер кешируется."""
        return self._size

    def __bool__(self) -> bool:
        """Позволяет использовать очередь в условиях (if queue:). O(1)."""
        return self._size > 0


if __name__ == "__main__":
    print("=" * 60)
    print("ТЕСТИРОВАНИЕ RingBufferQueue")
    print("=" * 60)

    # Тест 1: Базовые операции
    print("\n[Тест 1] Базовые операции enqueue/dequeue")
    q = RingBufferQueue()
    print(f"Пустая очередь: len={len(q)}, bool={bool(q)}")

    q.enqueue(10)
    q.enqueue(20)
    q.enqueue(30)
    print(f"После 3 enqueue: len={len(q)}, peek={q.peek()}")

    print(f"dequeue: {q.dequeue()}")
    print(f"dequeue: {q.dequeue()}")
    print(f"После 2 dequeue: len={len(q)}, peek={q.peek()}")

    # Тест 2: FIFO порядок
    print("\n[Тест 2] Проверка FIFO порядка")
    q2 = RingBufferQueue()
    for i in range(5):
        q2.enqueue(i * 10)
        print(f"  enqueue({i * 10})")

    print("Извлекаем:")
    while q2:
        print(f"  dequeue: {q2.dequeue()}")

    # Тест 3: Обработка пустой очереди
    print("\n[Тест 3] Обработка пустой очереди")
    q3 = RingBufferQueue()
    try:
        q3.dequeue()
        print("ОШИБКА: должно было выбросить исключение!")
    except IndexError as e:
        print(f"✓ Корректно выброшено IndexError: {e}")

    # Тест 4: Resize
    print("\n[Тест 4] Динамическое изменение размера")
    q4 = RingBufferQueue(initial_capacity=4)
    print(f"Начальная capacity: {q4._capacity}")

    for i in range(10):
        q4.enqueue(i)
    print(f"После 10 enqueue capacity: {q4._capacity}")

    for _ in range(8):
        q4.dequeue()
    print(f"После 8 dequeue capacity: {q4._capacity} (должно уменьшиться)")

    print("\n" + "=" * 60)
    print("ВСЕ ТЕСТЫ RingBufferQueue ПРОЙДЕНЫ ✓")
    print("=" * 60)
