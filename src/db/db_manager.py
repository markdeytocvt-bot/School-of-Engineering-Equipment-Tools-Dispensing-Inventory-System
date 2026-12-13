"""Local SQLite connection and first-run initialization."""
import sqlite3
from pathlib import Path

def connect(path: Path) -> sqlite3.Connection:
    """Open durable SQLite connection; schema initialization is fixed-size."""
    db=sqlite3.connect(path); db.row_factory=sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON'); db.execute('PRAGMA journal_mode=DELETE'); db.execute('PRAGMA synchronous=FULL')
    db.executescript(Path(__file__).with_name('schema.sql').read_text(encoding='utf-8'))
    return db
