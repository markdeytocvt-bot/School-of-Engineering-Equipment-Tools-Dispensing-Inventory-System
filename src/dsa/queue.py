"""D4: Linked FIFO queue. enqueue/dequeue/front/is_empty O(1); space O(n)."""
from typing import Any
class Node:
    def __init__(self,value: Any): self.value=value; self.next=None
class Queue:
    def __init__(self): self.head=None; self.tail=None
    def enqueue(self,value: Any) -> None:
        """Append at tail; O(1)."""
        n=Node(value)
        if self.tail: self.tail.next=n
        else: self.head=n
        self.tail=n
    def dequeue(self) -> Any:
        """Remove head; O(1); raises IndexError if empty."""
        value=self.front(); self.head=self.head.next
        if self.head is None: self.tail=None
        return value
    def front(self) -> Any:
        """Peek head; O(1)."""
        if self.head is None: raise IndexError('Empty queue')
        return self.head.value
    def is_empty(self) -> bool:
        """Check emptiness; O(1)."""
        return self.head is None
