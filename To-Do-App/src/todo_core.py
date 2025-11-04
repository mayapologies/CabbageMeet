# todo_core.py
from datetime import datetime, timedelta

def add(task_list, item, type, due):
    # Check uniqueness
    for t in task_list:
        if t[0] == item:
            raise ValueError("Item already exists")
    started = datetime.now()
    done = None
    task_list.append((item, type, started, due, done))
    return task_list
