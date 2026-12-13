PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS users(id TEXT PRIMARY KEY, name TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('Admin','Student','Faculty')), salt TEXT NOT NULL, password_hash TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS items(id TEXT PRIMARY KEY, name TEXT NOT NULL, category TEXT NOT NULL, manufacturer TEXT NOT NULL, model TEXT NOT NULL, serial TEXT NOT NULL COLLATE NOCASE UNIQUE, quantity INTEGER NOT NULL CHECK(quantity>=0), available INTEGER NOT NULL CHECK(available>=0 AND available<=quantity), condition TEXT NOT NULL, location TEXT NOT NULL, acquired TEXT NOT NULL, image TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS loans(id INTEGER PRIMARY KEY AUTOINCREMENT,item_id TEXT NOT NULL, item_name TEXT NOT NULL, user_id TEXT NOT NULL REFERENCES users(id), borrower TEXT NOT NULL, role TEXT NOT NULL, purpose TEXT NOT NULL, due TEXT NOT NULL, borrowed TEXT NOT NULL, returned TEXT, return_condition TEXT);
CREATE INDEX IF NOT EXISTS loans_active ON loans(returned,item_id);
CREATE TABLE IF NOT EXISTS waitlist(id INTEGER PRIMARY KEY AUTOINCREMENT,item_id TEXT NOT NULL REFERENCES items(id),user_id TEXT NOT NULL REFERENCES users(id), purpose TEXT NOT NULL, due TEXT NOT NULL, status TEXT NOT NULL CHECK(status IN ('Queued','Ready','Claimed')), created TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS wait_item ON waitlist(item_id,status,id);
CREATE TABLE IF NOT EXISTS undo(id INTEGER PRIMARY KEY CHECK(id=1),loan_id INTEGER NOT NULL,item_id TEXT NOT NULL,old_available INTEGER NOT NULL,old_quantity INTEGER NOT NULL,old_condition TEXT NOT NULL,promoted INTEGER);
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT NOT NULL);
