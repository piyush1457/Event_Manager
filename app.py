from flask import Flask, request, jsonify, render_template
import sqlite3

app = Flask(__name__)

def get_db_connection():
    conn = sqlite3.connect("events.db")
    conn.row_factory = sqlite3.Row
    return conn

# ---- Admin APIs ----
@app.route('/events', methods=['POST'])
def create_event():
    data = request.json
    conn = get_db_connection()
    conn.execute("INSERT INTO Events (name, event_type, date, college_id) VALUES (?, ?, ?, ?)",
                 (data['name'], data['event_type'], data['date'], data['college_id']))
    conn.commit()
    conn.close()
    return jsonify({"status": "Event created"}), 201

# ---- Student APIs ----
@app.route('/register', methods=['POST'])
def register_student():
    data = request.json
    conn = get_db_connection()
    try:
        conn.execute("INSERT INTO Registrations (student_id, event_id) VALUES (?, ?)",
                     (data['student_id'], data['event_id']))
        conn.commit()
    except sqlite3.IntegrityError:
        return jsonify({"error": "Already registered"}), 400
    finally:
        conn.close()
    return jsonify({"status": "Student registered"}), 201

@app.route('/attendance', methods=['POST'])
def mark_attendance():
    data = request.json
    conn = get_db_connection()
    conn.execute("UPDATE Registrations SET attended=1 WHERE student_id=? AND event_id=?",
                 (data['student_id'], data['event_id']))
    conn.commit()
    conn.close()
    return jsonify({"status": "Attendance marked"})

@app.route('/feedback', methods=['POST'])
def give_feedback():
    data = request.get_json() or {}
    for k in ("rating", "student_id", "event_id"):
        if k not in data:
            return jsonify({"error": f"{k} is required"}), 400

    try:
        rating = int(data["rating"])
    except ValueError:
        return jsonify({"error": "rating must be an integer 1-5"}), 400

    if not (1 <= rating <= 5):
        return jsonify({"error": "rating must be between 1 and 5"}), 400

    conn = get_db_connection()
    cur = conn.cursor()

    reg = cur.execute(
        "SELECT id FROM Registrations WHERE student_id=? AND event_id=?",
        (data['student_id'], data['event_id'])
    ).fetchone()
    if not reg:
        conn.close()
        return jsonify({"error": "Registration not found"}), 404

    cur.execute(
        "UPDATE Registrations SET feedback=? WHERE student_id=? AND event_id=?",
        (rating, data['student_id'], data['event_id'])
    )
    conn.commit()
    conn.close()
    return jsonify({"status": "Feedback recorded"})


# ---- Convenience: create + list students/events ----
@app.route('/students', methods=['POST'])
def create_student():
    data = request.get_json()
    if not data or 'name' not in data or 'college_id' not in data:
        return jsonify({"error": "name and college_id are required"}), 400
    conn = get_db_connection()
    conn.execute("INSERT INTO Students (name, college_id) VALUES (?, ?)",
                 (data['name'], data['college_id']))
    conn.commit()
    new_id = conn.execute("SELECT last_insert_rowid() AS id").fetchone()['id']
    conn.close()
    return jsonify({"id": new_id, "status": "Student created"}), 201

@app.route('/students', methods=['GET'])
def list_students():
    conn = get_db_connection()
    rows = conn.execute("SELECT id, name, college_id FROM Students ORDER BY id").fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

@app.route('/events', methods=['GET'])
def list_events():
    event_type = request.args.get('event_type')
    conn = get_db_connection()
    sql = "SELECT id, name, event_type, date, college_id FROM Events"
    params = []
    if event_type:
        sql += " WHERE event_type=?"
        params.append(event_type)
    sql += " ORDER BY date"
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

# ---- Report: Attendance percentage per event ----
@app.route('/reports/attendance', methods=['GET'])
def report_attendance():
    event_type = request.args.get('event_type')
    params = []
    where = ""
    if event_type:
        where = "WHERE e.event_type = ?"
        params.append(event_type)

    sql = f"""
        SELECT
            e.id,
            e.name,
            e.event_type,
            COUNT(r.id) AS total_registrations,
            SUM(CASE WHEN r.attended = 1 THEN 1 ELSE 0 END) AS total_attended,
            CASE
                WHEN COUNT(r.id) = 0 THEN 0.0
                ELSE ROUND(SUM(CASE WHEN r.attended = 1 THEN 1 ELSE 0 END) * 100.0 / COUNT(r.id), 2)
            END AS attendance_percentage
        FROM Events e
        LEFT JOIN Registrations r ON e.id = r.event_id
        {where}
        GROUP BY e.id
        ORDER BY attendance_percentage DESC, total_registrations DESC;
    """
    conn = get_db_connection()
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

# ---- Report: Average feedback (rating) per event ----
@app.route('/reports/feedback', methods=['GET'])
def report_feedback():
    event_type = request.args.get('event_type')
    params = []
    where = ""
    if event_type:
        where = "WHERE e.event_type = ?"
        params.append(event_type)

    sql = f"""
        SELECT
            e.id,
            e.name,
            e.event_type,
            ROUND(AVG(r.feedback), 2) AS avg_feedback,
            COUNT(r.feedback) AS num_feedbacks
        FROM Events e
        LEFT JOIN Registrations r
            ON e.id = r.event_id AND r.feedback IS NOT NULL
        {where}
        GROUP BY e.id
        ORDER BY avg_feedback DESC NULLS LAST, num_feedbacks DESC;
    """
    sql = sql.replace(" NULLS LAST", "")  

    conn = get_db_connection()
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

# ---- Report: Student participation (attended count per student) ----
@app.route('/reports/student-participation', methods=['GET'])
def report_student_participation():
    college_id = request.args.get('college_id')
    params = []
    where = ""
    if college_id:
        where = "WHERE s.college_id = ?"
        params.append(college_id)

    sql = f"""
        SELECT
            s.id AS student_id,
            s.name AS student_name,
            s.college_id,
            COUNT(r.id) AS total_registered,
            SUM(CASE WHEN r.attended = 1 THEN 1 ELSE 0 END) AS total_attended
        FROM Students s
        LEFT JOIN Registrations r ON s.id = r.student_id
        {where}
        GROUP BY s.id
        ORDER BY total_attended DESC, total_registered DESC, s.name ASC;
    """
    conn = get_db_connection()
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

# ---- Bonus: Top N most active students ----
@app.route('/reports/top-students', methods=['GET'])
def report_top_students():
    # default 3
    try:
        limit = int(request.args.get('limit', 3))
    except ValueError:
        limit = 3

    college_id = request.args.get('college_id')
    params = []
    where = ""
    if college_id:
        where = "WHERE s.college_id = ?"
        params.append(college_id)

    sql = f"""
        SELECT
            s.id AS student_id,
            s.name AS student_name,
            s.college_id,
            COUNT(r.id) AS total_registered,
            SUM(CASE WHEN r.attended = 1 THEN 1 ELSE 0 END) AS total_attended
        FROM Students s
        LEFT JOIN Registrations r ON s.id = r.student_id
        {where}
        GROUP BY s.id
        ORDER BY total_attended DESC, total_registered DESC, s.name ASC
        LIMIT ?;
    """
    params.append(limit)

    conn = get_db_connection()
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

# ---- Reports ----
@app.route('/reports/event-popularity', methods=['GET'])
def event_popularity():
    event_type = request.args.get('event_type')
    conn = get_db_connection()
    query = """
        SELECT e.name, e.event_type, COUNT(r.id) as registrations
        FROM Events e
        LEFT JOIN Registrations r ON e.id = r.event_id
    """
    params = []
    if event_type:
        query += " WHERE e.event_type=?"
        params.append(event_type)
    query += " GROUP BY e.id ORDER BY registrations DESC"
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return jsonify([dict(row) for row in rows])

# ---- API Home ----
@app.route('/')
def home_page():
    return render_template("index.html")

if __name__ == "__main__":
    app.run(debug=True)
