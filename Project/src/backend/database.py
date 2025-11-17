"""
Database models and connection setup for CabbageMeet.

This module provides database models and helper functions for storing schedules.
Uses SQLite for database storage.
"""

from __future__ import annotations

import sqlite3
import os
import re
from datetime import datetime, time, date
from typing import Optional, List, Dict, Any
from pathlib import Path

# Helper functions
def serialize_time(time_obj):
    """Convert time object to string for JSON serialization."""
    if time_obj is None:
        return None
    if isinstance(time_obj, str):
        return time_obj
    return time_obj.strftime("%H:%M:%S") if hasattr(time_obj, 'strftime') else str(time_obj)

def serialize_date(date_obj):
    """Convert date object to string for JSON serialization."""
    if date_obj is None:
        return None
    if isinstance(date_obj, str):
        return date_obj
    return date_obj.strftime("%Y-%m-%d") if hasattr(date_obj, 'strftime') else str(date_obj)

# Database file path (in the backend directory)
DB_PATH = Path(__file__).parent / 'cabbagemeet.db'

# Register adapters for Python datetime objects
# This allows SQLite to work directly with Python datetime/date/time objects
sqlite3.register_adapter(datetime, lambda dt: dt.isoformat())
sqlite3.register_adapter(date, lambda d: d.isoformat())
sqlite3.register_adapter(time, lambda t: t.isoformat())

# Register converters to get Python objects back
def convert_timestamp(s):
    if not s:
        return None
    s = s.decode() if isinstance(s, bytes) else s
    return datetime.fromisoformat(s) if s else None

def convert_date(s):
    if not s:
        return None
    s = s.decode() if isinstance(s, bytes) else s
    return datetime.strptime(s, "%Y-%m-%d").date() if s else None

def convert_time(s):
    if not s:
        return None
    s = s.decode() if isinstance(s, bytes) else s
    return datetime.strptime(s, "%H:%M:%S").time() if s else None

sqlite3.register_converter("TIMESTAMP", convert_timestamp)
sqlite3.register_converter("DATE", convert_date)
sqlite3.register_converter("TIME", convert_time)


def parse_date(date_str: str) -> Optional[date]:
    """Convert date from MM/DD/YYYY format to Python date object.
    
    Args:
        date_str: Date string in MM/DD/YYYY format
        
    Returns:
        Python date object or None if invalid
    """
    if not date_str or date_str.strip() == "":
        return None
    
    try:
        # Parse MM/DD/YYYY format
        date_obj = datetime.strptime(date_str.strip(), "%m/%d/%Y")
        return date_obj.date()
    except (ValueError, AttributeError):
        return None


def parse_time(time_str: str) -> Optional[time]:
    """Convert time from 12-hour format (HH:MMAM/PM) to Python time object.
    
    Args:
        time_str: Time string in format like "10:30AM" or "2:30PM"
        
    Returns:
        Python time object or None if invalid
    """
    if not time_str or time_str.strip() == "":
        return None
    
    time_str = time_str.strip().upper()
    
    # Handle TBA or empty
    if time_str == "TBA" or time_str == "":
        return None
    
    try:
        # Match patterns like "10:30AM", "2:30PM", "12:00PM"
        match = re.match(r'(\d{1,2}):(\d{2})(AM|PM)', time_str)
        if not match:
            return None
        
        hour = int(match.group(1))
        minute = int(match.group(2))
        am_pm = match.group(3)
        
        # Convert to 24-hour format
        if am_pm == "PM" and hour != 12:
            hour += 12
        elif am_pm == "AM" and hour == 12:
            hour = 0
        
        # Create and return time object
        return time(hour, minute)
    except (ValueError, AttributeError):
        return None


def get_db_connection():
    """Get database connection.
    
    Returns:
        Database connection object with row factory set to Row
    """
    # Use detect_types to enable automatic conversion
    conn = sqlite3.connect(str(DB_PATH), detect_types=sqlite3.PARSE_DECLTYPES | sqlite3.PARSE_COLNAMES)
    conn.row_factory = sqlite3.Row  # Return rows as dictionaries
    return conn


def init_db():
    """Initialize the database with required tables.
    Creates tables if they don't exist.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Create users table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            email TEXT UNIQUE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Create schedules table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS schedules (
            schedule_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT REFERENCES users(user_id),
            term TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Create courses table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS courses (
            course_id INTEGER PRIMARY KEY AUTOINCREMENT,
            schedule_id INTEGER REFERENCES schedules(schedule_id) ON DELETE CASCADE,
            course_code TEXT NOT NULL,
            course_name TEXT,
            class_number INTEGER,
            section TEXT,
            component TEXT,
            units REAL,
            status TEXT,
            grading_basis TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Create meetings table
    # SQLite doesn't have separate DATE/TIME types, but we use TEXT with ISO format
    # which SQLite can recognize and use for date/time operations
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS meetings (
            meeting_id INTEGER PRIMARY KEY AUTOINCREMENT,
            course_id INTEGER REFERENCES courses(course_id) ON DELETE CASCADE,
            day_of_week TEXT NOT NULL,
            start_time TIME,
            end_time TIME,
            location TEXT,
            instructor TEXT,
            start_date DATE,
            end_date DATE,
            component TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Create indexes
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_schedules_user_id ON schedules(user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_courses_schedule_id ON courses(schedule_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_meetings_course_id ON meetings(course_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_meetings_day_time ON meetings(day_of_week, start_time)')
    
    conn.commit()
    conn.close()


def save_schedule_to_db(schedule, user_id: Optional[str] = None) -> int:
    """Save a parsed schedule to the database.
    
    Args:
        schedule: Schedule object from quest_parser
        user_id: Optional user ID (for future authentication)
        
    Returns:
        schedule_id: The ID of the saved schedule
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        # Create or get user if user_id is provided
        if user_id:
            cursor.execute(
                "SELECT user_id FROM users WHERE user_id = ?",
                (user_id,)
            )
            user = cursor.fetchone()
            if not user:
                cursor.execute(
                    "INSERT INTO users (user_id, name) VALUES (?, ?)",
                    (user_id, f"User {user_id}")
                )
        
        # Create schedule record
        cursor.execute(
            "INSERT INTO schedules (user_id, term) VALUES (?, ?)",
            (user_id, schedule.term)
        )
        schedule_id = cursor.lastrowid
        
        # Insert courses and meetings
        for course in schedule.courses:
            cursor.execute(
                """INSERT INTO courses 
                   (schedule_id, course_code, course_name, class_number, section, 
                    component, units, status, grading_basis)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (schedule_id, course.course_code, course.course_name,
                 course.class_number, course.section, course.component,
                 course.units, course.status, course.grading_basis)
            )
            course_id = cursor.lastrowid
            
            # Insert meetings (one record per day)
            for meeting in course.meetings:
                # Convert to Python date/time objects (SQLite adapters will handle conversion)
                start_date_obj = parse_date(meeting.start_date)
                end_date_obj = parse_date(meeting.end_date)
                start_time_obj = parse_time(meeting.start_time)
                end_time_obj = parse_time(meeting.end_time)
                
                for day in meeting.days:
                    cursor.execute(
                        """INSERT INTO meetings 
                           (course_id, day_of_week, start_time, end_time,
                            location, instructor, start_date, end_date, component)
                           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                        (course_id, day, start_time_obj, end_time_obj,
                         meeting.location, meeting.instructor,
                         start_date_obj, end_date_obj, meeting.component)
                    )
        
        conn.commit()
        return schedule_id
        
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()


def get_schedule_from_db(schedule_id: int) -> Optional[Dict[str, Any]]:
    """Retrieve a schedule from the database.
    
    Args:
        schedule_id: The ID of the schedule to retrieve
        
    Returns:
        Dictionary representation of the schedule, or None if not found
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        # Get schedule
        cursor.execute(
            "SELECT * FROM schedules WHERE schedule_id = ?",
            (schedule_id,)
        )
        schedule_row = cursor.fetchone()
        
        if not schedule_row:
            return None
        
        schedule_dict = {
            'schedule_id': schedule_row['schedule_id'],
            'user_id': schedule_row['user_id'],
            'term': schedule_row['term'],
            'created_at': schedule_row['created_at'],
            'updated_at': schedule_row['updated_at'],
            'courses': []
        }
        
        # Get courses
        cursor.execute(
            "SELECT * FROM courses WHERE schedule_id = ?",
            (schedule_id,)
        )
        courses = cursor.fetchall()
        
        for course_row in courses:
            course_dict = {
                'course_id': course_row['course_id'],
                'course_code': course_row['course_code'],
                'course_name': course_row['course_name'],
                'class_number': course_row['class_number'],
                'section': course_row['section'],
                'component': course_row['component'],
                'units': course_row['units'],
                'status': course_row['status'],
                'grading_basis': course_row['grading_basis'],
                'meetings': []
            }
            
            # Get meetings for this course
            cursor.execute(
                "SELECT * FROM meetings WHERE course_id = ?",
                (course_row['course_id'],)
            )
            meetings = cursor.fetchall()
            
            # Group meetings by time/location/instructor/date (since we store one row per day)
            # Use a tuple of (start_time, end_time, location, instructor, start_date, end_date) as key
            meetings_grouped = {}
            for meeting_row in meetings:
                key = (
                    meeting_row['start_time'],
                    meeting_row['end_time'],
                    meeting_row['location'],
                    meeting_row['instructor'],
                    meeting_row['start_date'],
                    meeting_row['end_date']
                    
                )
                
                if key not in meetings_grouped:
                    meetings_grouped[key] = {
                        'days': [],
                        'start_time': serialize_time(meeting_row['start_time']),
                        'end_time': serialize_time(meeting_row['end_time']),
                        'location': meeting_row['location'],
                        'instructor': meeting_row['instructor'],
                        'start_date': serialize_date(meeting_row['start_date']),
                        'end_date': serialize_date(meeting_row['end_date']),
                        'component': meeting_row['component'] or ''
                    }
                
                # Add the day to the days list
                day = meeting_row['day_of_week']
                if day not in meetings_grouped[key]['days']:
                    meetings_grouped[key]['days'].append(day)
            
            # Convert grouped meetings to list
            for meeting_data in meetings_grouped.values():
                course_dict['meetings'].append(meeting_data)
            
            schedule_dict['courses'].append(course_dict)
        
        return schedule_dict
        
    finally:
        conn.close()


def get_user_schedules(user_id: str) -> List[Dict[str, Any]]:
    """Get all schedules for a user.
    
    Args:
        user_id: The user ID
        
    Returns:
        List of schedule dictionaries
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute(
            "SELECT schedule_id FROM schedules WHERE user_id = ? ORDER BY created_at DESC",
            (user_id,)
        )
        schedule_ids = cursor.fetchall()
        
        schedules = []
        for row in schedule_ids:
            schedule = get_schedule_from_db(row['schedule_id'])
            if schedule:
                schedules.append(schedule)
        
        return schedules
        
    finally:
        conn.close()

def add_component_to_meetings():
    """Add component column to meetings table if it doesn't exist."""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("ALTER TABLE meetings ADD COLUMN component TEXT")
        conn.commit()
        print("Added component column to meetings table")
    except Exception as e:
        if "duplicate column name" in str(e).lower():
            print("Component column already exists")
        else:
            print(f"Error adding component column: {e}")
    finally:
        conn.close()