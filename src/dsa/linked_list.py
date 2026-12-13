"""D7: Singly linked active loan list. insert O(1); remove/traverse O(n); space O(n)."""
from typing import Any
class Node:
    def __init__(self,key: int,value: Any): self.key=key; self.value=value; self.next=None
class LinkedList:
    def __init__(self): self.head=None
    def insert(self,key: int,value: Any) -> None:
        """Prepend record; O(1). Caller supplies unique ID."""
        n=Node(key,value); n.next=self.head; self.head=n
    def remove(self,key: int) -> bool:
        """Remove first matching record; O(n)."""
        prev=None; n=self.head
        while n:
            if n.key==key:
                if prev: prev.next=n.next
                else: self.head=n.next
                return True
            prev,n=n,n.next
        return False
    def traverse(self) -> list:
        """Collect records; O(n)."""
        out=[]; n=self.head
        while n: out.append(n.value); n=n.next
        return out
