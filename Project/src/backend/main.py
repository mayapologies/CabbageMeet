from __future__ import annotations

import os

from flask import Flask, jsonify, request
from flask_cors import CORS

from schedule_parser import parse_quest_schedule, parse_icalendar, ScheduleParseError
from database import init_db, save_schedule_to_db


def create_app() -> Flask:
    """Create and configure the Flask application.

    This simplified version intentionally avoids loading `.env` files because
    you indicated you don't use env files. Environment variables are read
    directly from the OS environment.
    """
    app = Flask(__name__)
    CORS(app)

    app.config.from_mapping(
        ENV=os.getenv("FLASK_ENV", "production"),
        DEBUG=os.getenv("FLASK_DEBUG", "0").lower() in ("1", "true", "yes"),
    )
    
    # Initialize database on app creation
    init_db()

    @app.route("/")
    def index():
        return jsonify({"message": "Hello from backend", "env": app.config.get("ENV")})

    def _handle_import_error(e, error_type="schedule"):
        """Helper to handle import errors consistently."""
        if app.config.get("DEBUG"):
            import traceback
            traceback.print_exc()
        return jsonify({
            "success": False,
            "error": f"An error occurred while processing the {error_type}.",
            "details": str(e) if app.config.get("DEBUG") else "Please try again."
        }), 500

    def _process_schedule_import(schedule, user_id):
        """Common logic for processing and saving schedules."""
        if not schedule.courses:
            return jsonify({
                "success": False,
                "error": "Invalid format. Please retry.",
                "details": "No courses found."
            }), 400
        
        schedule_dict = schedule.to_dict()
        db_schedule_id = save_schedule_to_db(schedule, user_id)
        
        return jsonify({
            "success": True,
            "message": "Schedule imported successfully",
            "schedule": schedule_dict,
            "coursesCount": len(schedule.courses),
            "scheduleId": db_schedule_id
        }), 200

    @app.route("/api/schedules", methods=["POST"])
    def import_schedule():
        """Import a schedule from Quest pasted text."""
        try:
            data = request.get_json()
            if not data:
                return jsonify({"success": False, "error": "Invalid request. Expected JSON body."}), 400
            
            schedule_text = data.get("scheduleText", "").strip()
            if not schedule_text:
                return jsonify({
                    "success": False,
                    "error": "Invalid format. Please retry.",
                    "details": "Schedule text is empty."
                }), 400
            
            schedule = parse_quest_schedule(schedule_text)
            return _process_schedule_import(schedule, data.get("userId"))
            
        except ScheduleParseError as e:
            return jsonify({"success": False, "error": "Invalid format. Please retry.", "details": str(e)}), 400
        except Exception as e:
            return _handle_import_error(e, "schedule")

    @app.route("/api/schedules/icalendar", methods=["POST"])
    def import_icalendar():
        """Import a schedule from iCalendar (.ics) file."""
        try:
            data = request.get_json()
            if not data:
                return jsonify({"success": False, "error": "Invalid request. Expected JSON body."}), 400
            
            ical_content = data.get("icalContent", "").strip()
            if not ical_content:
                return jsonify({
                    "success": False,
                    "error": "Invalid format. Please retry.",
                    "details": "iCalendar content is empty."
                }), 400
            
            schedule = parse_icalendar(ical_content)
            return _process_schedule_import(schedule, data.get("userId"))
            
        except ScheduleParseError as e:
            return jsonify({"success": False, "error": "Invalid format. Please retry.", "details": str(e)}), 400
        except Exception as e:
            return _handle_import_error(e, "iCalendar file")

    return app


def _main() -> None:
    host = os.getenv("HOST", "0.0.0.0")
    try:
        port = int(os.getenv("PORT", "5000"))
    except (TypeError, ValueError):
        port = 5000
    debug = os.getenv("FLASK_DEBUG", "0").lower() in ("1", "true", "yes")

    app = create_app()
    print(f"Starting Flask app on {host}:{port} (debug={debug})")
    app.run(host=host, port=port, debug=debug)


if __name__ == "__main__":
    _main()
