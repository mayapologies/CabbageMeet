from flask import Flask, request, redirect, render_template, flash
from datetime import datetime
import sqlite3
import todo_core

app = Flask(__name__)
app.secret_key = "supersecretkey"  # ✅ Must be right after app = Flask(...)

def get_db_connection():
    conn = sqlite3.connect('todo.db')
    conn.row_factory = sqlite3.Row
    return conn

@app.route('/')
def index():
    conn = get_db_connection()
    tasks = conn.execute("SELECT * FROM tasks").fetchall()
    conn.close()
    return render_template('index.html', tasks=tasks)

@app.route('/add', methods=['GET', 'POST'])
def add():
    if request.method == 'POST':
        item = request.form['task']
        type = request.form['type']
        due_date = datetime.strptime(request.form['due_date'], '%Y-%m-%d')

        conn = get_db_connection()

        # 🔍 Check if this item already exists
        existing = conn.execute("SELECT * FROM tasks WHERE item = ?", (item,)).fetchone()
        if existing:
            flash("That task already exists. Please use a different name.", "error")
            conn.close()
            return redirect('/add')

        # ✅ Insert the new task
        conn.execute(
            "INSERT INTO tasks (item, type, started, due, done) VALUES (?, ?, ?, ?, ?)",
            (item, type, datetime.now(), due_date, None)
        )
        conn.commit()
        conn.close()

        flash("Task added successfully!", "success")
        return redirect('/')
    else:
        return render_template('add.html')

@app.route('/update/<item>', methods=['GET', 'POST'])
def update(item):
    """Update an existing task's type and due date"""
    conn = get_db_connection()

    if request.method == 'POST':
        new_type = request.form['type']
        new_due_date = datetime.strptime(request.form['due_date'], '%Y-%m-%d')

        # Check if task exists
        existing = conn.execute("SELECT * FROM tasks WHERE item = ?", (item,)).fetchone()
        if not existing:
            flash("Task not found.", "error")
            conn.close()
            return redirect('/')

        # Update the task
        conn.execute(
            "UPDATE tasks SET type = ?, due = ? WHERE item = ?",
            (new_type, new_due_date, item)
        )
        conn.commit()
        conn.close()

        flash("Task updated successfully!", "success")
        return redirect('/')
    else:
        # GET request - show the update form
        task = conn.execute("SELECT * FROM tasks WHERE item = ?", (item,)).fetchone()
        conn.close()

        if not task:
            flash("Task not found.", "error")
            return redirect('/')

        return render_template('update.html', task=task)
    