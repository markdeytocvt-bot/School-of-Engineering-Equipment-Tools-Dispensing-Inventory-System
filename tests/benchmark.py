"""Generate 5,000 synthetic items in temporary storage and measure real timings."""
import sys,tempfile,time,statistics,json
from pathlib import Path
from datetime import date
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from services.inventory import Inventory
from dsa.binary_search import binary_search

def run() -> dict:
    """Compare exact searches over identical synthetic rows; O(n log n) preparation."""
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp); s=Inventory(root,seed=False)
        with s.db:
            s.db.executemany('INSERT INTO items VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',[(f'EQ-{i:06d}',f'Tool {i:06d}',f'Category {i%10}','Synthetic','Test',f'SN-{i:06d}',1,1,'Good','Lab',date.today().isoformat(),'') for i in range(5000)])
        s.close(); t=time.perf_counter(); s=Inventory(root,seed=False); startup=(time.perf_counter()-t)*1000; rows=s.tree.in_order_traversal(); targets=[f'EQ-{(i*7919)%5000:06d}' for i in range(150)]
        def measure(fn,keys):
            samples=[]
            for key in keys:
                t=time.perf_counter_ns(); fn(key); samples.append((time.perf_counter_ns()-t)/1e6)
            return {'median_ms':round(statistics.median(samples),6),'max_ms':round(max(samples),6)}
        for k in targets: assert s.ids.get(k)==rows[binary_search(rows,k,lambda r:r['id'])]
        result={'records':5000,'service_startup_ms':round(startup,3),'linear_exact':measure(lambda k:next((r for r in rows if r['id']==k),None),targets),'binary_exact':measure(lambda k:binary_search(rows,k,lambda r:r['id']),targets),'hash_exact':measure(s.ids.get,targets),'service_exact':measure(s.search,targets),'service_prefix':measure(s.search,['Tool 000','Tool 0049','Tool 00200','Tool','nonexistent']*10),'service_category':measure(lambda k:s.search(category=k),[f'Category {i}' for i in range(10)]*5)}
        s.close(); return result
if __name__=='__main__': print(json.dumps(run(),indent=2))
