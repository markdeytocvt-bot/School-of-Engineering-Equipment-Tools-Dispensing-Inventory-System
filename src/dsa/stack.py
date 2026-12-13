"""D5: Array stack. push amortized O(1); pop/peek O(1); space O(n)."""
from typing import Any
class Stack:
    def __init__(self): self.data=[]
    def push(self,value: Any) -> None:
        """Push top; amortized O(1)."""
        self.data.append(value)
    def pop(self) -> Any:
        """Remove top; O(1)."""
        return self.data.pop()
    def peek(self) -> Any:
        """Read top; O(1)."""
        return self.data[-1]
