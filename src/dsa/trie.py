"""D3: Trie. insert/remove O(L*c+r); prefix O(P*c+V+k); space O(total characters+IDs). Child lists: c=max branching; r=terminal IDs."""
class Node:
    def __init__(self): self.children=[]; self.ids=[]
    def child(self,c: str):
        for char,node in self.children:
            if char==c: return node
        return None
class Trie:
    def __init__(self): self.root=Node()
    def insert(self,word: str,item_id: str) -> None:
        """Insert normalized name and ID; O(L*c+r)."""
        n=self.root
        for c in word.casefold():
            nxt=n.child(c)
            if nxt is None: nxt=Node(); n.children.append((c,nxt))
            n=nxt
        if item_id not in n.ids: n.ids.append(item_id)
    def search_prefix(self,prefix: str) -> list[str]:
        """Collect matching IDs; O(P*c+V+k)."""
        n=self.root
        for c in prefix.casefold():
            n=n.child(c)
            if n is None: return []
        out=[]; pending=[n]
        while pending:
            cur=pending.pop(); out.extend(cur.ids)
            for _,child in cur.children: pending.append(child)
        return out
    def remove(self,word: str,item_id: str) -> bool:
        """Remove one ID and prune empty nodes; O(L*c+r)."""
        n=self.root; path=[]
        for c in word.casefold():
            nxt=n.child(c)
            if nxt is None: return False
            path.append((n,c,nxt)); n=nxt
        if item_id not in n.ids: return False
        n.ids.remove(item_id)
        for parent,c,child in reversed(path):
            if child.ids or child.children: break
            parent.children.remove((c,child))
        return True
