# Smart Exam Invigilation System — Complete Interview Study Guide

This guide explains **everything about your project from scratch to end** in simple, clear language so you can confidently explain it in a campus placement interview.

---

## 1. 30-Second Elevator Pitch ("Tell me about your project")

> *"I built a **Smart Exam Invigilation System** using **Python (Flask)**, **SQLite**, and **JavaScript**. It lets admins create exams and questions, and lets students take exams with **live AI proctoring directly in the browser**. During an exam, the system enforces **mandatory fullscreen**, tracks **tab switching, copy/paste, right-click, and inactivity**, and uses **MediaPipe** and **TensorFlow.js** on the webcam feed to detect **missing faces, multiple faces, and mobile phones**. On 3 warnings, the exam is automatically suspended and all timestamped suspicion events are saved to SQLite for the admin to review."*

---

## 2. Problem Statement & Goal

- **Problem:** Normal online quiz apps cannot stop students from switching tabs, copying questions, using a phone, or getting help from someone sitting next to them.
- **Solution:** A lightweight, browser-based proctoring system that monitors both **behavior** (tabs, fullscreen, copy/paste, idle time) and **video** (face & mobile phone detection) without needing expensive server GPUs.

---

## 3. Tech Stack (What & Why)

| Layer | Technology | Why we used it (Interview Answer) |
| :--- | :--- | :--- |
| **Backend** | Python + **Flask** | Lightweight, fast to build REST APIs and render HTML templates with Jinja2. |
| **Database** | **SQLite** (`sqlite3`) | Built into Python, zero setup, persists exams, questions, scores, and suspicion logs across server restarts. |
| **Frontend** | HTML, CSS, **Vanilla JS** | Keeps webcam `<video>` and `<canvas>` proctoring loops fast and simple without framework overhead. |
| **Face Detection** | **MediaPipe Face Detection** | Runs in real time in the browser to detect if 0 faces or >1 faces are in front of the camera. |
| **Phone Detection** | **TensorFlow.js + COCO-SSD** | Pre-trained object detection model running in the browser to detect a `cell phone` in the camera frame. |

---

## 4. How Everything Works (From Scratch to End)

### Step 1: Server Startup & Database Seeding (`app.py`)
1. When you run `python3 app.py`, `init_db()` runs automatically.
2. It creates `exam_system.db` with 5 tables:
   - `users` — stores user accounts (`id`, `name`, `username`, `password_hash`, `role`)
   - `exams` — stores exam titles (`id`, `title`)
   - `questions` — stores MCQs linked to an exam (`id`, `exam_id`, `q`, `options`, `answer`)
   - `submissions` — stores student scores (`id`, `exam_id`, `user_id`, `score`, `total`, `timestamp`)
   - `suspicion_logs` — stores cheating events (`id`, `exam_id`, `user_id`, `timestamp`, `events`)
3. If `exams` is empty, it reads `exams.json` and inserts the 4 default subjects (*Computer Networks*, *Operating System*, *Java*, *DSA*).

### Step 2: Admin Creates Exams & Views Logs
- **Admin Portal (`/admin`)**:
  - `POST /admin` inserts a new exam into the `exams` table.
  - `POST /admin/add_question` inserts a 3-option MCQ into the `questions` table.
- **Suspicion Logs (`/admin/suspicion_logs`)**:
  - Queries `suspicion_logs` joined with `exams` and `users` so the admin sees which exam had what warnings and when.

### Step 3: Student Starts an Exam
1. Student opens `/student` and clicks **Start Exam** → opens `/exam/<exam_id>`.
2. **Mandatory Fullscreen Gate (`templates/exam.html` + `static/script.js`)**:
   - Browsers block automatic fullscreen on page load for security, so the student must click **Enter Fullscreen & Continue**.
   - Once clicked, `document.documentElement.requestFullscreen()` runs and the questions appear.
3. **Fetching Questions Safely (`/api/exam/<exam_id>/questions`)**:
   - The backend fetches questions from SQLite, **shuffles them using Fisher-Yates shuffle**, and **removes the `"answer"` field** before sending JSON to the browser.
   - *Why?* So a student cannot open DevTools → Network tab and see the correct answers.

### Step 4: Live Proctoring During the Exam
Two things run in parallel while the student answers questions:

1. **Behavioral Monitoring (`static/script.js`)**:
   - **Exit Fullscreen** (`fullscreenchange`): Triggers `"Exited fullscreen mode"` and hides questions until they re-enter fullscreen.
   - **Tab Switch / Window Unfocus** (`window.onblur`): Triggers `"Tab switch or window unfocus/minimize detected"`.
   - **Inactivity** (60-second timer reset on mouse/keyboard/click): Triggers `"Idle for too long (1 minute of inactivity)"`.
   - **Right-Click, Copy, Paste** (`contextmenu`, `copy`, `paste`): Blocked with `e.preventDefault()` and triggers a warning.

2. **Webcam AI Monitoring (`static/face_proctor_classic.js`)**:
   - **MediaPipe Face Detection** draws a blue bounding box around the student's face on `<canvas>`:
     - No face for **> 3 seconds** → `"Face not detected"`
     - **More than 1 face** → `"Multiple faces detected"`
   - **TensorFlow.js COCO-SSD** scans the webcam frame every **1.5 seconds**:
     - Detects `cell phone` with confidence `>= 0.45` → `"Mobile phone detected"`

### Step 5: 3-Strike Auto-Suspension or Submission
- Every warning is added to `warnings[]` and `suspicionEvents[]` with a timestamp, and displayed in `#warning-box` as `Warning X/3`.
- **On 3rd warning (`suspendExam()`):**
  - Stops the webcam (`stopWebcam()`), exits fullscreen, hides questions, shows `"Exam Suspended"`, and sends `suspicionEvents` to `POST /api/log_suspicion`.
- **On normal submit (`submitExam()`):**
  - Sends `answers` + `suspicionEvents` to `POST /api/exam/<exam_id>/submit`.
  - Backend compares submitted answers against the `questions` table in SQLite, saves the score in `submissions`, saves `suspicion_events` in `suspicion_logs`, and returns `{score, total}` to display immediately.

---

## 5. File-by-File Map (Quick Revision)

- `app.py` — Flask server, SQLite setup (`init_db`), page routes, and JSON APIs.
- `exams.json` — Initial seed data (4 subjects, 5 questions each).
- `exam_system.db` — Auto-created SQLite database file.
- `static/script.js` — Fullscreen gate, tab/idle/copy/paste listeners, 3-warning queue, question rendering, and exam submission.
- `static/face_proctor_classic.js` — Webcam stream + MediaPipe Face Detection + COCO-SSD mobile phone detection.
- `static/style.css` — Layout and styling for navbar, cards, forms, and exam view.
- `templates/` — Jinja2 HTML templates (`home.html`, `student_portal.html`, `exam.html`, `admin.html`, `admin_suspicion_logs.html`, `about.html`, `login.html`, `register.html`).

---

## 6. DSA & Computer Science Concepts to Highlight

1. **Fisher-Yates Shuffle (`O(n)` time, `O(1)` extra space):**
   - Used in `get_shuffled_questions` in `app.py` to randomize question order fairly for every student.
2. **Queue / FIFO Event Tracking:**
   - Warnings and suspicion events are pushed in chronological order (`warnings.push(...)`) and checked against a threshold (`warnings.length >= 3`).
3. **Client-Side ML Inference:**
   - Running MediaPipe and TensorFlow.js in the browser avoids sending heavy video streams to the server, keeping server CPU/bandwidth low.
4. **Server-Side Grading & API Sanitization:**
   - Correct answers never leave the backend (`app.py`), preventing client-side tampering.

---

## 7. Common Interview Questions & Best Answers

**Q1: Does the webcam video get sent to your Python server?**
> *"No. Both MediaPipe Face Detection and TensorFlow.js COCO-SSD run directly in the student's browser using WebGL/WASM. Only lightweight JSON suspicion events (event type + timestamp) are sent to Flask. This saves server bandwidth and protects privacy."*

**Q2: How do you stop a student from cheating using Chrome DevTools?**
> *"First, `/api/exam/<id>/questions` strips the `'answer'` field before sending questions to the browser, and grading happens strictly on the server. Second, right-click, copy, paste, tab switching, and exiting fullscreen are all tracked and trigger warnings."*

**Q3: Why did you choose SQLite instead of keeping data in JSON or Python lists?**
> *"Python lists and in-memory JSON lose all new exams and suspicion logs whenever the server restarts. SQLite gives persistent relational storage with foreign keys (`questions.exam_id` → `exams.id`) and requires zero external database setup."*

**Q4: Why didn't you auto-enter fullscreen on page load without a button?**
> *"Modern browsers block `requestFullscreen()` unless it is triggered by a direct user gesture like a button click. So I added a fullscreen gate that hides the exam questions until the student clicks 'Enter Fullscreen & Continue', and listens to `fullscreenchange` to catch if they press Esc."*

**Q5: What improvements would you add next in a production version?**
> *"1) Enforce login/JWT authentication on all student and admin portals, 2) Add a countdown exam timer with auto-submit, 3) Add microphone/audio level monitoring, and 4) Move from SQLite to PostgreSQL for high-concurrency deployments."*
