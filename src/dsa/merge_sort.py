"""D8: Stable merge sort. O(n log n) time, O(n) auxiliary space."""
from typing import Callable

def merge_sort(values: list,key: Callable = lambda x:x) -> list:
    """Return stable sorted copy; O(n log n)."""
    if len(values)<2: return list(values)
    mid=len(values)//2; a=merge_sort(values[:mid],key); b=merge_sort(values[mid:],key)
    out=[]; i=j=0
    while i<len(a) and j<len(b):
        if key(a[i])<=key(b[j]): out.append(a[i]); i+=1
        else: out.append(b[j]); j+=1
    out.extend(a[i:]); out.extend(b[j:]); return out
