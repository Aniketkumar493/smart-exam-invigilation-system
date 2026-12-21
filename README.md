# Smart Exam Invigilation System

A **Flask-based online examination and live proctoring platform** that combines automated exam delivery and grading with real-time webcam face detection and behavioral suspicion tracking.

---

## Key Features

### 1. Student Portal & Exam Delivery
- **Available Exams (`/student`)**: Displays exams loaded from `exams.json` (by default: *Computer Networks*, *Operating System*, *Java*, and *DSA*).
- **Randomized Question Order**: Fetches questions via `/api/exam/<exam_id>/questions`, shuffled server-side using a Fisher-Yates shuffle.
- **Instant Auto-Grading**: Submits answers to `/api/exam/<exam_id>/submit`, performs case-insensitive trimmed matching against the answer key, and displays the score immediately.

### 2. Live Webcam Face & Phone Proctoring
- Powered by **MediaPipe Face Detection** (`@mediapipe/face_detection` & `@mediapipe/camera_utils`) rendered on a `320x240` video feed with a `<canvas>` bounding-box overlay (`static/face_proctor_classic.js`).
- **No Face Detected**: Triggers a warning if no face is detected for more than **3 seconds**.
- **Multiple Faces Detected**: Triggers a warning if more than one face appears in the frame.
- **Mobile Phone Detected**: Uses **TensorFlow.js COCO-SSD** (`@tensorflow-models/coco-ssd`) to scan the webcam feed every 1.5 seconds and trigger a `"Mobile phone detected"` warning if a cell phone is visible.
- *(Alternative MediaPipe Tasks Vision implementations are also included in `static/face_proctor.js` and `static/face_proctor_module.js`.)*

### 3. Behavioral Suspicion Tracking & Auto-Suspension
Handled client-side in `static/script.js` with a **3-strike warning system**:
- **Mandatory Fullscreen Mode**: Students must click **Enter Fullscreen & Continue** to view questions; exiting fullscreen hides the exam and triggers a warning (`"Exited fullscreen mode"`).
- **Tab Switch / Window Unfocus**: Detected via `window.onblur`.
- **Inactivity**: Triggers a warning after **1 minute** (`60000` ms) without mouse movement, key presses, or clicks.
- **Blocked Actions**: Intercepts and warns on **right-click** (`contextmenu`), **copy**, and **paste**.
- **Auto-Suspension**: On reaching **3 warnings**, the exam is immediately suspended, the webcam is stopped, and all timestamped suspicion events are sent to `/api/log_suspicion`.

### 4. Admin Portal & Suspicion Logs
- **Manage Exams (`/admin`)**: Create new exams and add 3-option multiple-choice questions to any existing exam.
- **Review Suspicion Logs (`/admin/suspicion_logs`)**: View timestamped suspicion events recorded for each exam submission or suspension.

> **Note on Persistence:** `exams.json` is loaded into memory when `app.py` starts. New exams, added questions, and `suspicion_logs` are stored in memory for the lifetime of the running server process.

---

## Tech Stack

- **Backend**: Python, Flask
- **Frontend**: HTML5, CSS3 (`static/style.css`), Vanilla JavaScript (`static/script.js`)
- **Face Proctoring**: MediaPipe Face Detection (via jsDelivr CDN) & browser webcam API
- **Data Storage**: `exams.json` + in-memory Python lists

---

## Project Structure

```text
Smart/
├── app.py                        # Flask application & API routes
├── exams.json                    # Initial exam bank (4 subjects, 5 questions each)
├── requirements.txt              # Python dependencies (Flask)
├── static/
│   ├── style.css                 # Application styling
│   ├── script.js                 # Exam flow, warning queue, & suspicion tracking
│   ├── face_proctor_classic.js   # Active MediaPipe Face Detection proctoring
│   ├── face_proctor.js           # Alternative MediaPipe Tasks Vision script
│   └── face_proctor_module.js    # Alternative ES module Tasks Vision script
└── templates/
    ├── home.html                 # Landing page & navigation
    ├── student_portal.html       # Student exam selection page
    ├── student.html              # Alternate student exam list template
    ├── exam.html                 # Live proctored exam interface
    ├── admin.html                # Admin panel to create exams & add questions
    ├── admin_suspicion_logs.html # Admin view for suspicion event logs
    └── about.html                # Project & team overview
```

*(Note: `ApnaCollege.WebDev/`, `pythonFullstack/`, and `Photos/` in the workspace are separate practice/static files not used by the Flask app.)*

---

## Routes & API Endpoints

| Route | Method | Description |
| :--- | :--- | :--- |
| `/` | `GET` | Home dashboard |
| `/about` | `GET` | About page & team info |
| `/student` | `GET` | Student portal listing available exams |
| `/exam/<int:exam_id>` | `GET` | Proctored exam page for a specific exam |
| `/admin` | `GET`, `POST` | Admin panel; `POST` creates a new exam |
| `/admin/add_question` | `POST` | Adds a 3-option MCQ to an exam |
| `/admin/suspicion_logs` | `GET` | Displays all recorded suspicion logs |
| `/api/exam/<int:exam_id>/questions` | `GET` | Returns shuffled questions as JSON |
| `/api/exam/<int:exam_id>/submit` | `POST` | Grades answers, logs suspicion events, returns score |
| `/api/log_suspicion` | `POST` | Records suspicion events to `suspicion_logs` |

---

## Getting Started

### Prerequisites
- Python 3.x
- A modern browser with webcam access (for live face proctoring)
- Internet access (for loading MediaPipe scripts from jsDelivr CDN)

### Installation & Run

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Start the Flask server:**
   ```bash
   python app.py
   ```

3. **Open in your browser:**
   Visit `http://127.0.0.1:5000`

   - Go to **Student Portal** (`/student`) to start an exam and allow webcam access when prompted.
   - Go to **Admin Portal** (`/admin`) to add exams/questions or check **Suspicion Logs** (`/admin/suspicion_logs`).

---

## Team

- **Aniket Kumar** (`12310934`)
- **Melbin Roy** (`12307083`)
- **Lal Vamsi Venkat** (`12311060`) ('12310934')
