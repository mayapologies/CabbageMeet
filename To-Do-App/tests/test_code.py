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

def test_update_existing_task(tmp_path, monkeypatch):
	# create a temporary SQLite database
	db_path = tmp_path / "todo_test.db"
	_create_tasks_table(db_path)

	def get_db_connection():
		conn = sqlite3.connect(str(db_path), detect_types=sqlite3.PARSE_DECLTYPES)
		conn.row_factory = sqlite3.Row
		return conn

	monkeypatch.setattr(app_module, 'get_db_connection', get_db_connection)

	client = app_module.app.test_client()
	
	# first add a task
	client.post('/add', data={
		'task': 'Original Task',
		'type': 'general',
		'due_date': '2025-01-01'
	})

	# now update it
	resp = client.post('/update/Original Task', data={
		'type': 'urgent',
		'due_date': '2025-02-01'
	})

	assert resp.status_code == 302  # Redirect status code

	# verify the task was updated
	conn = sqlite3.connect(str(db_path))
	conn.row_factory = sqlite3.Row
	row = conn.execute("SELECT item, type, due FROM tasks WHERE item = ?", ('Original Task',)).fetchone()
	conn.close()

	assert row is not None
	assert row['item'] == 'Original Task'  # item name should stay the same
	assert row['type'] == 'urgent'  # type should be updated
	assert '2025-02-01' in row['due']  # due date should be updated

def test_update_nonexistent_task_shows_error(tmp_path, monkeypatch):
	# create a temporary SQLite database
	db_path = tmp_path / "todo_test.db"
	_create_tasks_table(db_path)

	def get_db_connection():
		conn = sqlite3.connect(str(db_path), detect_types=sqlite3.PARSE_DECLTYPES)
		conn.row_factory = sqlite3.Row
		return conn

	monkeypatch.setattr(app_module, 'get_db_connection', get_db_connection)

	client = app_module.app.test_client()

	# attempt to update a task that doesn't exist
	resp = client.post('/update/Nonexistent Task', data={
		'type': 'general',
		'due_date': '2025-01-01'
	})

	# Should redirect back to / with error message
	assert resp.status_code == 302

def test_update_preserves_started_date(tmp_path, monkeypatch):
	# create a temporary SQLite database
	db_path = tmp_path / "todo_test.db"
	_create_tasks_table(db_path)

	def get_db_connection():
		conn = sqlite3.connect(str(db_path), detect_types=sqlite3.PARSE_DECLTYPES)
		conn.row_factory = sqlite3.Row
		return conn

	monkeypatch.setattr(app_module, 'get_db_connection', get_db_connection)

	client = app_module.app.test_client()
	
	# add a task
	client.post('/add', data={
		'task': 'Task With Date',
		'type': 'general',
		'due_date': '2025-01-01'
	})

	# get the original started date
	conn = sqlite3.connect(str(db_path))
	conn.row_factory = sqlite3.Row
	original_row = conn.execute("SELECT started FROM tasks WHERE item = ?", ('Task With Date',)).fetchone()
	original_started = original_row['started']
	conn.close()

	# update the task
	client.post('/update/Task With Date', data={
		'type': 'updated',
		'due_date': '2025-03-01'
	})

	# verify the started date hasn't changed
	conn = sqlite3.connect(str(db_path))
	conn.row_factory = sqlite3.Row
	updated_row = conn.execute("SELECT started FROM tasks WHERE item = ?", ('Task With Date',)).fetchone()
	conn.close()

	assert updated_row['started'] == original_started