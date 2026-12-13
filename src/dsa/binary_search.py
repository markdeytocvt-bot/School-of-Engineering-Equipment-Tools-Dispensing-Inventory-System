"""D9: Binary search. O(log n) time, O(1) auxiliary space; sorted input required."""
from typing import Callable,Any

def binary_search(values: list,target: Any,key: Callable=lambda x:x) -> int:
    """Find matching index or -1; O(log n)."""
    lo=0; hi=len(values)-1
    while lo<=hi:
        mid=(lo+hi)//2; k=key(values[mid])
        if k==target: return mid
        if k<target: lo=mid+1
        else: hi=mid-1
    return -1
