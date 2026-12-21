from flask import Flask, render_template, request, jsonify, redirect, url_for, session
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
import json
import random
import os
from datetime import datetime

app = Flask(__name__)
app.secret_key = os.environ.get('FLASK_SECRET_KEY', 'smart-exam-secret-key')

DB_PATH = os.path.join(os.path.dirname(__file__), 'exam_system.db')
EXAMS_JSON_PATH = os.path.join(os.path.dirname(__file__), 'exams.json')


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    cur = conn.cursor()

    cur.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL
        )
    ''')

    cur.execute('''
        CREATE TABLE IF NOT EXISTS exams (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL
        )
    ''')

    cur.execute('''
        CREATE TABLE IF NOT EXISTS questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            exam_id INTEGER NOT NULL,
            q TEXT NOT NULL,
            options TEXT NOT NULL,
            answer TEXT NOT NULL,
            FOREIGN KEY (exam_id) REFERENCES exams(id)
        )
    ''')

    cur.execute('''
        CREATE TABLE IF NOT EXISTS submissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            exam_id INTEGER NOT NULL,
            user_id INTEGER,
            score INTEGER NOT NULL,
            total INTEGER NOT NULL,
            timestamp TEXT NOT NULL
        )
    ''')

    cur.execute('''
        CREATE TABLE IF NOT EXISTS suspicion_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            exam_id INTEGER NOT NULL,
            user_id INTEGER,
            timestamp TEXT NOT NULL,
            events TEXT NOT NULL
        )
    ''')

    # Seed default admin and demo student if no users exist
    user_count = cur.execute('SELECT COUNT(*) FROM users').fetchone()[0]
    if user_count == 0:
        cur.execute(
            'INSERT OR IGNORE INTO users (name, username, password_hash, role) VALUES (?, ?, ?, ?)',
            ('Administrator', 'admin', generate_password_hash('admin123'), 'admin')
        )
        cur.execute(
            'INSERT OR IGNORE INTO users (name, username, password_hash, role) VALUES (?, ?, ?, ?)',
            ('Aniket Kumar (12310934)', 'student', generate_password_hash('student123'), 'student')
        )

    # Seed exams from exams.json if exams table is empty
    exam_count = cur.execute('SELECT COUNT(*) FROM exams').fetchone()[0]
    if exam_count == 0 and os.path.exists(EXAMS_JSON_PATH):
        with open(EXAMS_JSON_PATH, 'r') as f:
            data = json.load(f)
        for exam in data.get('exams', []):
            cur.execute('INSERT INTO exams (id, title) VALUES (?, ?)', (exam['id'], exam['title']))
            for q in exam.get('questions', []):
                cur.execute(
                    'INSERT INTO questions (exam_id, q, options, answer) VALUES (?, ?, ?, ?)',
                    (exam['id'], q['q'], json.dumps(q['options']), q['answer'])
                )

    conn.commit()
    conn.close()


init_db()


def is_logged_in():
    return 'user_id' in session


def is_admin():
    return session.get('role') == 'admin'


@app.route('/')
def home():
    return render_template('home.html')


@app.route('/about')
def about():
    return render_template('about.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        conn = get_db()
        user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
        conn.close()

        if user and check_password_hash(user['password_hash'], password):
            session['user_id'] = user['id']
            session['name'] = user['name']
            session['username'] = user['username']
            session['role'] = user['role']
            if user['role'] == 'admin':
                return redirect(url_for('admin'))
            return redirect(url_for('student_portal'))
        error = 'Invalid username or password.'

    return render_template('login.html', error=error)


@app.route('/register', methods=['GET', 'POST'])
def register():
    error = None
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        if not name or not username or not password:
            error = 'All fields are required.'
        else:
            conn = get_db()
            existing = conn.execute('SELECT id FROM users WHERE username = ?', (username,)).fetchone()
            if existing:
                error = 'Username already exists. Please choose another.'
            else:
                cur = conn.cursor()
                cur.execute(
                    'INSERT INTO users (name, username, password_hash, role) VALUES (?, ?, ?, ?)',
                    (name, username, generate_password_hash(password), 'student')
                )
                conn.commit()
                session['user_id'] = cur.lastrowid
                session['name'] = name
                session['username'] = username
                session['role'] = 'student'
                conn.close()
                return redirect(url_for('student_portal'))
            conn.close()

    return render_template('register.html', error=error)


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('home'))


@app.route('/admin', methods=['GET', 'POST'])
def admin():
    conn = get_db()
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        if title:
            conn.execute('INSERT INTO exams (title) VALUES (?)', (title,))
            conn.commit()

    exam_rows = conn.execute('SELECT * FROM exams ORDER BY id').fetchall()
    exams_list = []
    for exam_row in exam_rows:
        q_rows = conn.execute('SELECT * FROM questions WHERE exam_id = ? ORDER BY id', (exam_row['id'],)).fetchall()
        questions = [
            {
                'id': q['id'],
                'q': q['q'],
                'options': json.loads(q['options']),
                'answer': q['answer']
            }
            for q in q_rows
        ]
        exams_list.append({'id': exam_row['id'], 'title': exam_row['title'], 'questions': questions})
    conn.close()

    return render_template('admin.html', exams=exams_list)


@app.route('/admin/add_question', methods=['POST'])
def add_question():
    exam_id = int(request.form.get('exam_id'))
    q = request.form.get('q', '').strip()
    options = [
        request.form.get('opt1', '').strip(),
        request.form.get('opt2', '').strip(),
        request.form.get('opt3', '').strip()
    ]
    answer = request.form.get('answer', '').strip()

    conn = get_db()
    conn.execute(
        'INSERT INTO questions (exam_id, q, options, answer) VALUES (?, ?, ?, ?)',
        (exam_id, q, json.dumps(options), answer)
    )
    conn.commit()
    conn.close()
    return redirect(url_for('admin'))


@app.route('/admin/suspicion_logs')
def admin_suspicion_logs():
    conn = get_db()
    rows = conn.execute('''
        SELECT s.id, s.exam_id, s.timestamp, s.events,
               e.title AS exam_title,
               u.name AS student_name,
               u.username AS student_username
        FROM suspicion_logs s
        LEFT JOIN exams e ON s.exam_id = e.id
        LEFT JOIN users u ON s.user_id = u.id
        ORDER BY s.id DESC
    ''').fetchall()
    conn.close()

    logs = [
        {
            'exam_id': row['exam_id'],
            'exam_title': row['exam_title'] or f"Exam {row['exam_id']}",
            'student_name': row['student_name'] or 'Unknown Student',
            'student_username': row['student_username'] or '-',
            'timestamp': row['timestamp'],
            'events': json.loads(row['events'])
        }
        for row in rows
    ]
    return render_template('admin_suspicion_logs.html', logs=logs)


@app.route('/student')
def student_portal():
    conn = get_db()
    exams_list = conn.execute('SELECT * FROM exams ORDER BY id').fetchall()
    conn.close()
    return render_template('student_portal.html', exams=exams_list)


@app.route('/exam/<int:exam_id>')
def exam(exam_id):
    conn = get_db()
    exam_row = conn.execute('SELECT * FROM exams WHERE id = ?', (exam_id,)).fetchone()
    conn.close()
    if not exam_row:
        return "Exam not found", 404
    return render_template('exam.html', exam=exam_row)


@app.route('/api/exam/<int:exam_id>/questions')
def get_shuffled_questions(exam_id):
    conn = get_db()
    exam_row = conn.execute('SELECT id FROM exams WHERE id = ?', (exam_id,)).fetchone()
    if not exam_row:
        conn.close()
        return jsonify({'error': 'Exam not found'}), 404

    q_rows = conn.execute('SELECT id, q, options FROM questions WHERE exam_id = ?', (exam_id,)).fetchall()
    conn.close()

    # Never send 'answer' to the client
    questions = [
        {'id': row['id'], 'q': row['q'], 'options': json.loads(row['options'])}
        for row in q_rows
    ]
    for i in range(len(questions) - 1, 0, -1):
        j = random.randint(0, i)
        questions[i], questions[j] = questions[j], questions[i]
    return jsonify({'questions': questions})


@app.route('/api/exam/<int:exam_id>/submit', methods=['POST'])
def submit_exam(exam_id):
    data = request.json or {}
    answers = data.get('answers', [])
    suspicion_events = data.get('suspicion_events', [])
    now_str = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    user_id = session.get('user_id')

    conn = get_db()
    exam_row = conn.execute('SELECT id FROM exams WHERE id = ?', (exam_id,)).fetchone()
    if not exam_row:
        conn.close()
        return jsonify({'error': 'Exam not found'}), 404

    q_rows = conn.execute('SELECT q, answer FROM questions WHERE exam_id = ?', (exam_id,)).fetchall()
    correct = 0
    for q in q_rows:
        submitted = next((a['answer'] for a in answers if a['q'] == q['q']), None)
        if submitted is not None and str(submitted).strip().lower() == str(q['answer']).strip().lower():
            correct += 1

    total = len(q_rows)
    conn.execute(
        'INSERT INTO submissions (exam_id, user_id, score, total, timestamp) VALUES (?, ?, ?, ?, ?)',
        (exam_id, user_id, correct, total, now_str)
    )
    if suspicion_events:
        conn.execute(
            'INSERT INTO suspicion_logs (exam_id, user_id, timestamp, events) VALUES (?, ?, ?, ?)',
            (exam_id, user_id, now_str, json.dumps(suspicion_events))
        )
    conn.commit()
    conn.close()

    return jsonify({'score': correct, 'total': total})


@app.route('/api/log_suspicion', methods=['POST'])
def log_suspicion():
    data = request.json or {}
    exam_id = data.get('exam_id')
    events = data.get('events', [])
    now_str = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    conn = get_db()
    conn.execute(
        'INSERT INTO suspicion_logs (exam_id, user_id, timestamp, events) VALUES (?, ?, ?, ?)',
        (exam_id, session.get('user_id'), now_str, json.dumps(events))
    )
    conn.commit()
    conn.close()
    return jsonify({'status': 'ok'})


if __name__ == '__main__':
    app.run(debug=True)
