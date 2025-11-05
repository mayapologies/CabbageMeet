from flask import Flask, request, redirect, render_template, flash
from datetime import datetime
import sqlite3

app = Flask(__name__)
app.secret_key = "supersecretkey"  # ✅ Must be right after app = Flask(...)

def get_db_connection():
    conn = sqlite3.connect('todo.db')
    conn.row_factory = sqlite3.Row
    return conn  # <-- fix: was 'conns'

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

@app.route('/delete/', methods=['POST']) 
def delete():
    """Delete a task by item name"""
    item = request.form['item']
    conn = get_db_connection()

    # Check if task exists
    existing = conn.execute("SELECT * FROM tasks WHERE item = ?", (item,)).fetchone()
    if not existing:
        flash("Task not found.", "error")
        conn.close()
        return redirect('/')

    # Delete the task
    conn.execute("DELETE FROM tasks WHERE item = ?", (item,))
    conn.commit()
    conn.close()

    flash("Task deleted successfully!", "success")
    return redirect('/')

