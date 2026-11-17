# Examination Management Portal (EMP) 🎓

An enterprise-grade, full-stack academic web application designed to streamline and automate the complete examination lifecycle — coordinating course offerings, examiner slot scheduling, real-time student slot booking, and standardized rubric-based evaluations.

Built with **Flask**, **SQLAlchemy**, **Jinja2**, and **Bootstrap 5**.

---

## 📌 Table of Contents

- [Overview](#-overview)
- [Key Features by Role](#-key-features-by-role)
  - [Administrator](#-administrator)
  - [Examiner (Faculty)](#-examiner-faculty)
  - [Student](#-student)
  - [RESTful JSON API](#-restful-json-api)
- [Technology Stack](#-technology-stack)
- [System Architecture & Lifecycle](#-system-architecture--lifecycle)
- [Database Schema & Models](#-database-schema--models)
- [Getting Started / Local Setup](#-getting-started--local-setup)
- [Pre-Seeded Demo Accounts](#-pre-seeded-demo-accounts)
- [API Reference](#-api-reference)
- [Project Directory Structure](#-project-directory-structure)
- [Security & Business Rules](#-security--business-rules)

---

## 🌟 Overview

Educational institutions often conduct viva voce, practicals, project demonstrations, and oral assessments using disjointed spreadsheets and email chains. This leads to double-booking, schedule clashes, lack of standard rubric evaluations, and delayed feedback.

**EMP** solves this with a role-based, conflict-free system:
1. **Admins** configure courses, set up exams with distinct time windows, and define granular evaluation rubrics.
2. **Faculty Examiners** publish available time slots within the designated window.
3. **Students** view real-time slot capacities, reserve slots with zero scheduling conflicts, and view detailed scorecards after evaluation.

---

## 🚀 Key Features by Role

### 🛡️ Administrator
- **Analytics Dashboard**: Live overview of total courses, active exams, faculty examiners, registered students, available slots, and active bookings.
- **Course Management**: Create, edit, search, and toggle status (Active/Inactive) for academic courses.
- **Examination Lifecycle**: Manage exam transitions across 5 stages:
  `Draft` $\rightarrow$ `Slot Creation` $\rightarrow$ `Booking Open` $\rightarrow$ `Closed` $\rightarrow$ `Completed`.
- **Rubric Configuration Engine**: Define multi-criteria evaluation rubrics with individual maximum marks and weightages per examination.
- **Faculty Vetting Pipeline**: Review incoming faculty registrations with one-click **Approve** or **Reject** actions, plus ability to deactivate/reactivate accounts.
- **Slot & Booking Oversight**: Inspect all slots institution-wide, reschedule student bookings, and reassign examiners during emergencies without data loss.

### 👨‍🏫 Examiner (Faculty)
- **Controlled Access**: Self-registration with required administrative vetting before accessing the dashboard.
- **Windowed Slot Scheduling**: Create examination slots (date, start/end time, venue, capacity) strictly during the admin-configured `Slot Creation` window.
- **Slot Management**: Edit or remove slots prior to student reservations.
- **Live Candidate Roster**: View verified attendees booked for each slot.
- **Rubric-Driven Evaluation**: Score candidates against predefined criteria with dynamic mark summation and qualitative feedback remarks.
- **Result Publication**: Instant publishing of scores and feedback directly to student profiles.

### 🎓 Student
- **Self-Service Registration**: Immediate registration and login access.
- **Interactive Dashboard**: Track available exams, upcoming bookings, and published results at a glance.
- **Live Slot Booking Engine**: Real-time seat availability (`Available` vs. `Full`) with strict prevention of duplicate bookings or overlapping reservations.
- **Self-Service Cancellations**: Cancel bookings before the exam booking deadline.
- **Comprehensive Scorecards**: Transparent feedback showing per-rubric score breakdown, total marks obtained, percentage, and qualitative examiner remarks.
- **Profile Management**: Update personal, program, and semester details.

### ⚡ RESTful JSON API
- 13 clean, read-only endpoints returning standardized JSON for courses, examinations, examiners, students, bookings, and platform statistics.

---

## 🛠️ Technology Stack

| Layer | Technology | Details |
| :--- | :--- | :--- |
| **Backend Framework** | **Python 3 / Flask 3.0.3** | Modular Blueprint architecture (`auth`, `admin`, `examiner`, `student`, `api`) |
| **ORM & Database** | **SQLAlchemy 2.0 / Flask-SQLAlchemy 3.1** | SQLite database (`emp.db`), programmatically created |
| **Authentication** | **Flask-Login 0.6.3** | Session management, RBAC route decorators |
| **Form Handling & Validation** | **Flask-WTF 1.2 / WTForms 3.1** | CSRF protection and server-side validation |
| **Security** | **Werkzeug 3.0.3** | Salted password hashing (`generate_password_hash`, `check_password_hash`) |
| **Frontend Framework** | **Bootstrap 5.3.3 & Bootstrap Icons** | Modern, responsive UI with custom CSS design tokens |
| **Template Engine** | **Jinja2** | Component inheritance with role-aware navigation |

---

## 🔄 System Architecture & Lifecycle

The examination process follows a strict 5-stage state machine:

```text
  [ Draft ]
      │  (Admin sets up Exam & Rubrics)
      ▼
[ Slot Creation ]  ──► Examiners define dates, times, venues & capacity
      │  (Window closes / Booking opens)
      ▼
[ Booking Open ]   ──► Students reserve available slots in real time
      │  (Booking deadline passes)
      ▼
   [ Closed ]      ──► Examiners conduct exams & grade via Rubric sheets
      │  (Evaluations published)
      ▼
 [ Completed ]     ──► Students inspect published scorecards & feedback
```

---

## 🗄️ Database Schema & Models

The relational database consists of 10 interconnected SQLAlchemy models:

- **`User`**: Base identity for all users (`id`, `username`, `email`, `password_hash`, `role`, `full_name`, `phone`, `is_active`).
- **`ExaminerProfile`**: 1-to-1 extension with `User` (`department`, `designation`, `qualification`, `experience_years`, `status`).
- **`StudentProfile`**: 1-to-1 extension with `User` (`student_id`, `department`, `semester`, `program`).
- **`Course`**: Academic subjects (`course_code`, `course_name`, `description`, `status`).
- **`Examination`**: Linked to `Course` (`exam_name`, `exam_type`, `duration_minutes`, `max_marks`, time windows, `status`).
- **`ExaminationRubric`**: 1-to-Many with `Examination` (`criterion_name`, `max_marks`, `weightage`, `description`).
- **`ExaminationSlot`**: Created by `ExaminerProfile` for an `Examination` (`date`, `start_time`, `end_time`, `venue`, `max_capacity`, `available_seats`, `status`).
- **`Booking`**: Reservation linking `StudentProfile` to `ExaminationSlot` (`booking_date`, `status`, cancellation metadata).
- **`Evaluation`**: 1-to-1 with `Booking` (`total_marks`, `remarks`, `is_published`, `evaluated_at`, `published_at`).
- **`RubricScore`**: Individual marks per criterion under an `Evaluation` linked to `ExaminationRubric`.

---

## 💻 Getting Started / Local Setup

### Prerequisites
- Python 3.10, 3.11, or 3.12 installed
- Git installed

### 1. Clone the Repository
```bash
git clone https://github.com/<YOUR-USERNAME>/<YOUR-REPO-NAME>.git
cd emp
```

### 2. Create and Activate a Virtual Environment
```bash
# Windows (PowerShell)
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# macOS / Linux
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Seed Demo Data
Pre-populates sample courses, active viva/practical exams, rubrics, approved examiners, students, and evaluation records:
```bash
python seed_demo.py
```

### 5. Run the Application
```bash
python run.py
```
Open your browser and navigate to: **`http://127.0.0.1:5000`**

---

## 👥 Pre-Seeded Demo Accounts

The login page includes **1-Click Quick Demo Fill** buttons for immediate testing:

| Role | Username | Password | Purpose / Notes |
| :--- | :--- | :--- | :--- |
| **Admin** | `admin` | `Admin@123` | Full superuser access, course/exam creation, approvals |
| **Examiner** | `dr.sunita` | `Examiner@123` | Quick demo examiner account |
| **Examiner** | `dr.sharma` | `Examiner@123` | Active approved examiner with existing slots |
| **Student** | `rahul_kumar` | `Student@123` | Student with completed exam & published scorecard |
| **Student** | `amit_verma` | `Student@123` | Student available for live slot booking demo |

---

## 📡 API Reference

All API routes return JSON data and are accessible under the `/api` prefix:

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/stats` | Platform-wide summary statistics |
| `GET` | `/api/courses` | List all academic courses |
| `GET` | `/api/courses/<id>` | Fetch specific course details |
| `GET` | `/api/examinations` | List examinations (filterable by `?status=`) |
| `GET` | `/api/examinations/<id>` | Fetch specific examination details |
| `GET` | `/api/examinations/<id>/slots` | List all slots for a given examination |
| `GET` | `/api/examiners` | List all approved faculty examiners |
| `GET` | `/api/examiners/<id>` | Fetch specific examiner profile |
| `GET` | `/api/students` | List all registered students |
| `GET` | `/api/students/<id>` | Fetch specific student profile |
| `GET` | `/api/students/<id>/bookings`| List all bookings for a student |
| `GET` | `/api/bookings` | List all bookings (filterable by `?status=`) |
| `GET` | `/api/bookings/<id>` | Fetch single booking with slot & exam info |

---

## 📂 Project Directory Structure

```text
emp/
├── app.py                  # Application factory, blueprint registration & DB setup
├── config.py               # Application configuration (Secret key, SQLite URI)
├── extensions.py           # Initialized SQLAlchemy & LoginManager instances
├── forms.py                # WTForms validation classes for all user actions
├── models.py               # 10 SQLAlchemy ORM models and relationships
├── run.py                  # Server entry point (runs on port 5000)
├── seed_demo.py            # End-to-end demo data population script
├── requirements.txt        # Production Python dependencies
├── .gitignore              # Git ignore file for venv, database, and cache
├── blueprints/
│   ├── admin.py            # Admin dashboard, course, exam, rubric & slot control
│   ├── api.py              # RESTful API endpoints
│   ├── auth.py             # Authentication, session, and role registrations
│   ├── examiner.py         # Slot creation, attendance rosters, rubric evaluations
│   └── student.py          # Exam browsing, live booking, result scorecards
├── static/
│   ├── css/main.css        # Clean, responsive stylesheet with design variables
│   └── js/main.js          # Navigation helpers & 1-click demo credential fillers
└── templates/
    ├── base.html           # Master layout with dynamic role-based navigation bar
    ├── admin/              # Admin templates (courses, exams, rubrics, examiners, etc.)
    ├── auth/               # Landing page, login, examiner & student registration
    ├── examiner/           # Examiner dashboard, slot forms, evaluation grading sheet
    └── student/            # Student dashboard, slot booking picker, scorecards
```

---

## 🔒 Security & Business Rules

1. **Role-Based Access Control (RBAC)**: All routes are secured with custom decorators (`@admin_required`, `@examiner_required`, `@student_required`) preventing privilege escalation.
2. **Double-Booking Prevention**: The booking engine enforces uniqueness per student per examination. A student cannot book multiple slots for the same exam.
3. **Atomic Capacity Management**: Each booking atomically decrements `available_seats`. When capacity reaches `0`, the slot status switches to `Full`.
4. **Window Boundary Checks**: Slot creation and student reservations are strictly restricted by server-side timestamp validations against `slot_creation_start/end` and `slot_booking_start/end`.
5. **Evaluation Isolation**: An examiner can only view and evaluate students who have booked a slot that belongs to their own profile (`403 Forbidden` enforced otherwise).
6. **Rubric Integrity**: Rubric criteria marks are bounded server-side, preventing examiners from inputting scores exceeding the configured criterion ceiling.

---

## 📄 Academic Declaration / License

This project was developed as part of the **IIT Madras BS Degree in Data Science and Applications** (Application Development Project). All core logic is implemented in native Python/Flask without relying on client-side JavaScript execution for business constraints.
# emp
# emp
