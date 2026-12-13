"""Verify SQLite rollback/commit after abrupt process termination, not Windows GUI proof."""
import sys,tempfile,subprocess,sqlite3
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from services.inventory import Inventory
with tempfile.TemporaryDirectory() as tmp:
    s=Inventory(Path(tmp)); p=s.root/'inventory.db'; s.close()
    script='import sqlite3,os,sys; c=sqlite3.connect(sys.argv[1]); c.execute("UPDATE items SET available=0"); %s; os._exit(17)'
    subprocess.run([sys.executable,'-c',script%'pass',str(p)],check=False)
    with sqlite3.connect(p) as c:
        assert c.execute('PRAGMA integrity_check').fetchone()[0]=='ok'; assert c.execute('SELECT SUM(available) FROM items').fetchone()[0]==8
    subprocess.run([sys.executable,'-c',script%'c.commit()',str(p)],check=False)
    with sqlite3.connect(p) as c:
        assert c.execute('PRAGMA integrity_check').fetchone()[0]=='ok'; assert c.execute('SELECT SUM(available) FROM items').fetchone()[0]==0
print('Abrupt process exit: uncommitted changes rolled back; committed changes persisted; integrity_check ok (Linux SQLite).')
