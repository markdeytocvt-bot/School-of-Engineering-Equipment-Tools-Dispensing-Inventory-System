import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from dsa.hash_table import HashTable
from dsa.avl_tree import AVLTree
from dsa.trie import Trie
from dsa.queue import Queue
from dsa.stack import Stack
from dsa.min_heap import MinHeap
from dsa.linked_list import LinkedList
from dsa.merge_sort import merge_sort
from dsa.binary_search import binary_search
class DSATests(unittest.TestCase):
    def test_hash(self):
        h=HashTable(2); self.assertIsNone(h.get('absent')); h.insert('a',1); h.insert('c',2); self.assertEqual(h.get('a'),1); self.assertEqual(h.get('c'),2); h.insert('a',None); self.assertTrue(h.contains('a')); self.assertTrue(h.delete('c')); self.assertFalse(h.delete('c')); self.assertEqual(h.size,1)
        for i in range(100): h.insert(str(i),i)
        self.assertEqual(h.get('99'),99)
    def test_avl(self):
        t=AVLTree(); self.assertEqual(t.in_order_traversal(),[])
        for i in (30,10,20,40,50,5,15): t.insert((i,),i)
        self.assertEqual(t.in_order_traversal(),[5,10,15,20,30,40,50]); self.assertEqual(t.range_query((10,),(30,)),[10,15,20,30]); self.assertLessEqual(t.root.height,4); t.delete((20,)); self.assertNotIn(20,t.in_order_traversal()); t.delete((999,)); self.assertEqual(len(t.in_order_traversal()),6)
        def verify(n):
            if not n: return 0
            a,b=verify(n.left),verify(n.right); self.assertLessEqual(abs(a-b),1); self.assertEqual(n.height,1+max(a,b)); return n.height
        verify(t.root)
    def test_trie(self):
        t=Trie(); self.assertEqual(t.search_prefix('a'),[]); t.insert('Allen','1'); t.insert('allen','2'); t.insert('Alloy','3'); self.assertEqual(set(t.search_prefix('ALL')),{'1','2','3'}); self.assertTrue(t.remove('allen','1')); self.assertEqual(t.search_prefix('allen'),['2']); self.assertFalse(t.remove('x','1')); self.assertTrue(t.remove('allen','2')); self.assertEqual(t.search_prefix('allen'),[]); self.assertEqual(t.search_prefix(''),['3'])
    def test_queue(self):
        q=Queue(); self.assertTrue(q.is_empty()); self.assertRaises(IndexError,q.front); q.enqueue(1); q.enqueue(2); self.assertEqual(q.front(),1); self.assertEqual(q.dequeue(),1); self.assertEqual(q.dequeue(),2); self.assertTrue(q.is_empty()); self.assertRaises(IndexError,q.dequeue); q.enqueue(3); self.assertEqual(q.front(),3)
    def test_stack(self):
        s=Stack(); self.assertRaises(IndexError,s.pop); s.push(1); s.push(2); self.assertEqual(s.peek(),2); self.assertEqual(s.pop(),2); self.assertEqual(s.peek(),1); self.assertEqual(s.pop(),1); self.assertRaises(IndexError,s.peek)
    def test_heap(self):
        h=MinHeap(); self.assertRaises(IndexError,h.extract_min); h.heapify([(4,),(1,),(3,)]); self.assertEqual(h.peek(),(1,)); h.insert((0,)); self.assertEqual(h.extract_min(),(0,)); self.assertEqual(h.extract_min(),(1,)); self.assertEqual(h.extract_min(),(3,)); self.assertEqual(h.extract_min(),(4,)); self.assertRaises(IndexError,h.peek)
    def test_linked(self):
        l=LinkedList(); self.assertEqual(l.traverse(),[]); self.assertFalse(l.remove(1)); l.insert(1,'a'); l.insert(2,'b'); l.insert(3,'c'); self.assertEqual(l.traverse(),['c','b','a']); self.assertTrue(l.remove(2)); self.assertEqual(l.traverse(),['c','a']); self.assertTrue(l.remove(3)); self.assertTrue(l.remove(1)); self.assertEqual(l.traverse(),[])
    def test_merge(self):
        self.assertEqual(merge_sort([]),[]); self.assertEqual(merge_sort([1]),[1]); self.assertEqual(merge_sort([4,2,2,0]),[0,2,2,4]); rows=[(2,'a'),(1,'b'),(2,'c')]; self.assertEqual(merge_sort(rows,lambda r:r[0]),[(1,'b'),(2,'a'),(2,'c')]); self.assertEqual(rows,[(2,'a'),(1,'b'),(2,'c')]); self.assertEqual(merge_sort([-1,-3]),[-3,-1])
    def test_binary(self):
        self.assertEqual(binary_search([],1),-1); self.assertEqual(binary_search([1],1),0); self.assertEqual(binary_search([1,3,5],5),2); self.assertEqual(binary_search([1,3,5],1),0); self.assertEqual(binary_search([1,3,5],2),-1); self.assertEqual(binary_search([(1,'a'),(2,'b')],2,lambda x:x[0]),1)
