import sys
import sqlite3
from pathlib import Path
import pytest

# ensure src is on sys.path so we can import app.py
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
import app as app_module

def _create_tasks_table(db_path):
	# create tasks table matching app usage
	conn = sqlite3.connect(str(db_path))
	conn.execute('''
	CREATE TABLE tasks (
		id INTEGER PRIMARY KEY AUTOINCREMENT,
		item TEXT UNIQUE,
		type TEXT,
		started TIMESTAMP,
		due TIMESTAMP,
		done TIMESTAMP
	)
	''')
	conn.commit()
	conn.close()

def test_add_new_task(tmp_path, monkeypatch):
	# create a temporary SQLite database
	db_path = tmp_path / "todo_test.db"
	_create_tasks_table(db_path)

	def get_db_connection():
		conn = sqlite3.connect(str(db_path), detect_types=sqlite3.PARSE_DECLTYPES)
		conn.row_factory = sqlite3.Row
		return conn

	monkeypatch.setattr(app_module, 'get_db_connection', get_db_connection)

	client = app_module.app.test_client()
	# add a new task
	resp = client.post('/add', data={
		'task': 'Test Task',
		'type': 'general',
		'due_date': '2025-01-01'
	}, follow_redirects=True)

	assert resp.status_code == 200

	# verify the task was inserted
	conn = sqlite3.connect(str(db_path))
	conn.row_factory = sqlite3.Row
	row = conn.execute("SELECT item, type FROM tasks WHERE item = ?", ('Test Task',)).fetchone()
	conn.close()

	assert row is not None
	assert row['item'] == 'Test Task'
	assert row['type'] == 'general'

def test_add_duplicate_task_shows_error(tmp_path, monkeypatch):
	# create a temporary SQLite database
	db_path = tmp_path / "todo_test.db"
	_create_tasks_table(db_path)

	def get_db_connection():
		conn = sqlite3.connect(str(db_path), detect_types=sqlite3.PARSE_DECLTYPES)
		conn.row_factory = sqlite3.Row
		return conn

	monkeypatch.setattr(app_module, 'get_db_connection', get_db_connection)

	client = app_module.app.test_client()

	# insert first time
	resp1 = client.post('/add', data={
		'task': 'Dup Task',
		'type': 'general',
		'due_date': '2025-01-01'
	}, follow_redirects=True)
	assert resp1.status_code == 200

	# attempt to insert duplicate
	resp2 = client.post('/add', data={
		'task': 'Dup Task',
		'type': 'general',
		'due_date': '2025-01-01'
	}, follow_redirects=True)

	# the app flashes an error message when duplicate is detected
	assert resp2.status_code == 200
	assert b"That task already exists" in resp2.data

def test_delete_existing_task(tmp_path, monkeypatch):
    db_path = tmp_path / "todo_test.db"
    _create_tasks_table(db_path)

    def get_db_connection():
        conn = sqlite3.connect(str(db_path), detect_types=sqlite3.PARSE_DECLTYPES)
        conn.row_factory = sqlite3.Row
        return conn

    monkeypatch.setattr(app_module, 'get_db_connection', get_db_connection)
    client = app_module.app.test_client()

    # Insert a task to delete
    conn = sqlite3.connect(str(db_path))
    # Use full datetime strings for started and due
    conn.execute(
        "INSERT INTO tasks (item, type, started, due, done) VALUES (?, ?, ?, ?, ?)",
        ('DeleteMe', 'test', '2024-01-01 00:00:00', '2025-01-01 00:00:00', None)
    )
    conn.commit()
    conn.close()

    # Call delete
    resp = client.post('/delete/', data={'item': 'DeleteMe'}, follow_redirects=True)
    assert resp.status_code == 200
    assert b"Task deleted successfully!" in resp.data

    # Verify it's gone
    conn = sqlite3.connect(str(db_path))
    row = conn.execute("SELECT * FROM tasks WHERE item = ?", ('DeleteMe',)).fetchone()
    conn.close()
    assert row is None

def test_delete_nonexistent_task(tmp_path, monkeypatch):
    db_path = tmp_path / "todo_test.db"
    _create_tasks_table(db_path)

    def get_db_connection():
        conn = sqlite3.connect(str(db_path), detect_types=sqlite3.PARSE_DECLTYPES)
        conn.row_factory = sqlite3.Row
        return conn

    monkeypatch.setattr(app_module, 'get_db_connection', get_db_connection)
    client = app_module.app.test_client()

    # Try to delete a task that doesn't exist
    resp = client.post('/delete/', data={'item': 'NotThere'}, follow_redirects=True)
    assert resp.status_code == 200
    assert b"Task not found." in resp.data