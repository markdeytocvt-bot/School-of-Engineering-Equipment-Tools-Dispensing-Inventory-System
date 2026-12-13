"""D2: AVL tree. insert/delete O(log n); rotations O(1); traversal O(n); range O(log n+k); space O(n)."""
from typing import Any
class Node:
    def __init__(self, key: tuple, value: Any):
        self.key,self.value=key,value; self.left=None; self.right=None; self.height=1
class AVLTree:
    def __init__(self): self.root=None
    def _h(self,n): return n.height if n else 0
    def _update(self,n): n.height=1+max(self._h(n.left),self._h(n.right)); return n
    def _right(self,y):
        x=y.left; y.left=x.right; x.right=y; self._update(y); return self._update(x)
    def _left(self,x):
        y=x.right; x.right=y.left; y.left=x; self._update(x); return self._update(y)
    def _balance(self,n):
        self._update(n); b=self._h(n.left)-self._h(n.right)
        if b>1:
            if self._h(n.left.left)<self._h(n.left.right): n.left=self._left(n.left)
            return self._right(n)
        if b< -1:
            if self._h(n.right.right)<self._h(n.right.left): n.right=self._right(n.right)
            return self._left(n)
        return n
    def insert(self,key: tuple,value: Any) -> None:
        """Insert or replace; O(log n)."""
        def rec(n):
            if not n: return Node(key,value)
            if key<n.key: n.left=rec(n.left)
            elif key>n.key: n.right=rec(n.right)
            else: n.value=value; return n
            return self._balance(n)
        self.root=rec(self.root)
    def delete(self,key: tuple) -> None:
        """Remove key if present; O(log n)."""
        def rec(n,k):
            if not n: return None
            if k<n.key: n.left=rec(n.left,k)
            elif k>n.key: n.right=rec(n.right,k)
            else:
                if not n.left: return n.right
                if not n.right: return n.left
                s=n.right
                while s.left: s=s.left
                n.key,n.value=s.key,s.value; n.right=rec(n.right,s.key)
            return self._balance(n)
        self.root=rec(self.root,key)
    def in_order_traversal(self) -> list:
        """Return sorted values; O(n)."""
        result=[]
        def walk(n):
            if n: walk(n.left); result.append(n.value); walk(n.right)
        walk(self.root); return result
    def range_query(self,low: tuple,high: tuple) -> list:
        """Return inclusive range; O(log n+k)."""
        out=[]
        def walk(n):
            if not n: return
            if low<n.key: walk(n.left)
            if low<=n.key<=high: out.append(n.value)
            if n.key<high: walk(n.right)
        walk(self.root); return out
