from flask import Flask, request, jsonify, render_template, redirect, url_for, session
import mysql.connector
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
import time

app = Flask(__name__)
app.secret_key = 'rfid_super_secret_key_change_this'

# MySQL Database Connection (XAMPP default settings)
def get_db_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="",
        database="rfid_attendance"
    )

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('auth_page'))
        return f(*args, **kwargs)
    return decorated_function

# ================= AUTH ROUTES =================

@app.route('/auth')
def auth_page():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return render_template('auth.html')

@app.route('/api/register', methods=['POST'])
def register():
    data = request.get_json()
    full_name = data.get('full_name', '').strip()
    email = data.get('email', '').strip().lower()
    password = data.get('password', '')

    if not full_name or not email or not password:
        return jsonify({"status": "error", "message": "All fields are required!"}), 400

    hashed_pw = generate_password_hash(password)
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO users (full_name, email, password_hash) VALUES (%s, %s, %s)",
            (full_name, email, hashed_pw)
        )
        conn.commit()
        return jsonify({"status": "success", "message": "Account created! Please sign in."})
    except mysql.connector.IntegrityError:
        return jsonify({"status": "warning", "message": "This email is already registered!"}), 400
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500
    finally:
        cursor.close()
        conn.close()

@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json()
    email = data.get('email', '').strip().lower()
    password = data.get('password', '')

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
    user = cursor.fetchone()
    cursor.close()
    conn.close()

    if user and check_password_hash(user['password_hash'], password):
        session['user_id'] = user['id']
        session['user_name'] = user['full_name']
        session['user_email'] = user['email']
        session['login_timestamp'] = int(time.time())
        return jsonify({"status": "success"})
    else:
        return jsonify({"status": "error", "message": "Invalid email or password!"}), 401

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('auth_page'))

# ================= DASHBOARD ROUTE =================

@app.route('/')
@login_required
def dashboard():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM users WHERE id = %s", (session['user_id'],))
    current_user = cursor.fetchone()
    cursor.close()
    conn.close()

    if current_user:
        current_user.pop('password_hash', None)
        current_user['created_at'] = str(current_user.get('created_at', 'N/A'))
        current_user['role'] = current_user.get('role', 'Admin')

    return render_template(
        'dashboard.html',
        user=current_user,
        login_timestamp=session.get('login_timestamp', int(time.time()))
    )

# ================= LIVE DATA API =================

@app.route('/api/dashboard_data', methods=['GET'])
@login_required
def get_dashboard_data():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM attendance_logs ORDER BY scan_time DESC LIMIT 200")
    logs = cursor.fetchall()
    for log in logs:
        if log.get('scan_time'):
            log['scan_time'] = str(log['scan_time'])

    cursor.execute("SELECT * FROM students ORDER BY id DESC")
    students = cursor.fetchall()

    cursor.execute("SELECT * FROM users ORDER BY id ASC")
    users = cursor.fetchall()
    for u in users:
        u.pop('password_hash', None)
        u['created_at'] = str(u.get('created_at', 'N/A'))
        u['role'] = u.get('role', 'Admin')

    cursor.close()
    conn.close()

    return jsonify({
        "logs": logs,
        "students": students,
        "users": users,
        "current_user_id": session['user_id']
    })

# ================= STUDENT APIs =================

@app.route('/api/student/add', methods=['POST'])
@login_required
def add_student():
    data = request.get_json()
    card_uid = data.get('card_uid', '').strip().upper()
    student_name = data.get('student_name', '').strip()
    roll_no = data.get('roll_no', '').strip()

    if not card_uid or not student_name or not roll_no:
        return jsonify({"status": "error", "message": "All fields are required!"}), 400

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO students (card_uid, student_name, roll_no) VALUES (%s, %s, %s)",
            (card_uid, student_name, roll_no)
        )
        conn.commit()
        return jsonify({"status": "success", "message": "Student & RFID Card registered successfully!"})
    except mysql.connector.IntegrityError:
        return jsonify({"status": "error", "message": "Card UID or Roll No already exists!"}), 400
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500
    finally:
        cursor.close()
        conn.close()

@app.route('/api/student/edit', methods=['POST'])
@login_required
def edit_student():
    data = request.get_json()
    student_id = data.get('id')
    card_uid = data.get('card_uid', '').strip().upper()
    student_name = data.get('student_name', '').strip()
    roll_no = data.get('roll_no', '').strip()

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "UPDATE students SET card_uid=%s, student_name=%s, roll_no=%s WHERE id=%s",
            (card_uid, student_name, roll_no, student_id)
        )
        conn.commit()
        return jsonify({"status": "success", "message": "Student record updated!"})
    except mysql.connector.IntegrityError:
        return jsonify({"status": "error", "message": "Duplicate Card UID or Roll No!"}), 400
    finally:
        cursor.close()
        conn.close()

@app.route('/api/student/delete/<int:student_id>', methods=['DELETE'])
@login_required
def delete_student(student_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM students WHERE id=%s", (student_id,))
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({"status": "success", "message": "Student removed from database!"})

# ================= USER & PASSWORD APIs =================

@app.route('/api/user/edit', methods=['POST'])
@login_required
def edit_user():
    data = request.get_json()
    target_id = int(data.get('id'))
    full_name = data.get('full_name', '').strip()
    email = data.get('email', '').strip().lower()

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "UPDATE users SET full_name=%s, email=%s WHERE id=%s",
            (full_name, email, target_id)
        )
        conn.commit()
        if target_id == session['user_id']:
            session['user_name'] = full_name
            session['user_email'] = email
        return jsonify({"status": "success", "message": "User details updated successfully!"})
    except mysql.connector.IntegrityError:
        return jsonify({"status": "error", "message": "Email already in use by another account!"}), 400
    finally:
        cursor.close()
        conn.close()

@app.route('/api/user/change_password', methods=['POST'])
@login_required
def change_password():
    data = request.get_json()
    old_password = data.get('old_password', '')
    new_password = data.get('new_password', '')

    if len(new_password) < 4:
        return jsonify({"status": "error", "message": "New password must be at least 4 characters!"}), 400

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT password_hash FROM users WHERE id = %s", (session['user_id'],))
    user = cursor.fetchone()

    if not user or not check_password_hash(user['password_hash'], old_password):
        cursor.close()
        conn.close()
        return jsonify({"status": "error", "message": "Current password is incorrect!"}), 400

    new_hash = generate_password_hash(new_password)
    cursor.execute("UPDATE users SET password_hash = %s WHERE id = %s", (new_hash, session['user_id']))
    conn.commit()
    cursor.close()
    conn.close()

    return jsonify({"status": "success", "message": "Password changed successfully!"})

# ================= ESP32-S3 SCAN ENDPOINT =================

@app.route('/scan', methods=['POST'])
def scan_card():
    data = request.get_json()
    card_uid = data.get('uid', '').strip().upper()

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM students WHERE card_uid = %s", (card_uid,))
    student = cursor.fetchone()

    if student:
        cursor.execute(
            "INSERT INTO attendance_logs (card_uid, student_name, roll_no) VALUES (%s, %s, %s)",
            (student['card_uid'], student['student_name'], student['roll_no'])
        )
        conn.commit()
        cursor.close()
        conn.close()
        return jsonify({
            "status": "VALID",
            "name": student['student_name'],
            "roll": student['roll_no']
        }), 200
    else:
        cursor.close()
        conn.close()
        return jsonify({"status": "INVALID"}), 200

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)

