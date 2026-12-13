"""D1: Separate chaining. get/contains/delete/insert expected O(1), worst O(n); resize amortized O(1); space O(n)."""
from typing import Any

class HashTable:
    def __init__(self, capacity: int = 16):
        self.buckets = [[] for _ in range(max(2, capacity))]
        self.size = 0

    def _bucket(self, key: str) -> list:
        # Polynomial hash; no built-in dictionary or hash function.
        h = 0
        for c in key:
            h = (h * 31 + ord(c)) % len(self.buckets)
        return self.buckets[h]

    def insert(self, key: str, value: Any) -> None:
        """Insert/update; expected amortized O(1) for bounded-length keys."""
        bucket = self._bucket(key)
        for i, (k, _) in enumerate(bucket):
            if k == key:
                bucket[i] = (key, value)
                return
        bucket.append((key, value)); self.size += 1
        if self.size > len(self.buckets) * .75:
            old = self.buckets
            self.buckets = [[] for _ in range(len(old)*2)]; self.size = 0
            for b in old:
                for k,v in b: self.insert(k,v)

    def get(self, key: str, default: Any = None) -> Any:
        """Find value; expected O(1), worst O(n)."""
        for k,v in self._bucket(key):
            if k == key: return v
        return default

    def contains(self, key: str) -> bool:
        """Check key presence; expected O(1)."""
        return any(k == key for k,_ in self._bucket(key))

    def delete(self, key: str) -> bool:
        """Remove key; expected O(1), worst O(n)."""
        bucket = self._bucket(key)
        for i,(k,_) in enumerate(bucket):
            if k == key:
                del bucket[i]; self.size -= 1; return True
        return False
