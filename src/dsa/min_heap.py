"""D6: Binary min-heap. insert/extract_min O(log n); heapify O(n); peek O(1); space O(n)."""
class MinHeap:
    def __init__(self): self.data=[]
    def _down(self,i):
        a=self.data
        while 2*i+1<len(a):
            j=2*i+1
            if j+1<len(a) and a[j+1]<a[j]: j+=1
            if a[i]<=a[j]: break
            a[i],a[j]=a[j],a[i]; i=j
    def insert(self,value: tuple) -> None:
        """Insert priority tuple; O(log n)."""
        a=self.data; a.append(value); i=len(a)-1
        while i:
            p=(i-1)//2
            if a[p]<=a[i]: break
            a[p],a[i]=a[i],a[p]; i=p
    def extract_min(self) -> tuple:
        """Remove earliest value; O(log n)."""
        a=self.data
        if not a: raise IndexError('Empty heap')
        v=a[0]; last=a.pop()
        if a: a[0]=last; self._down(0)
        return v
    def heapify(self,values: list) -> None:
        """Build from values; O(n)."""
        self.data=list(values)
        for i in range(len(self.data)//2-1,-1,-1): self._down(i)
    def peek(self) -> tuple:
        """Read minimum; O(1)."""
        return self.data[0]
