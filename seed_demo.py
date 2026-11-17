"""Demo Data Seeder for EMP (Examination Management Portal).

Populates sample courses, examinations, rubrics, approved examiners,
students, slots, and evaluations for end-to-end testing.
Usage:
    python seed_demo.py
"""

from datetime import datetime, date, time, timedelta, timezone
from app import create_app
from extensions import db
from models import (
    User, ExaminerProfile, StudentProfile, Course, Examination,
    ExaminationRubric, ExaminationSlot, Booking, Evaluation, RubricScore
)


def seed():
    app = create_app()
    with app.app_context():
        print("🌱 Seeding demo data...")

        # ─── 1. Admin User ─────────────────────────────────────────────────────
        admin = User.query.filter_by(username='admin').first()
        if not admin:
            admin = User(
                username='admin',
                email='admin@emp.edu',
                full_name='System Administrator',
                role='admin',
                phone='9876543210',
                is_active=True
            )
            admin.set_password('Admin@123')
            db.session.add(admin)
            db.session.flush()

        # ─── 2. Examiners ──────────────────────────────────────────────────────
        # Approved examiners used for slot creation & evaluation
        examiners_data = [
            {
                'username': 'dr.sharma',
                'email': 'sharma@emp.edu',
                'full_name': 'Dr. Rajesh Sharma',
                'password': 'Examiner@123',
                'phone': '9876500001',
                'dept': 'Computer Science',
                'desig': 'Associate Professor',
                'qual': 'Ph.D. in Computer Science',
                'exp': 12
            },
            {
                'username': 'prof.mehta',
                'email': 'mehta@emp.edu',
                'full_name': 'Prof. Ananya Mehta',
                'password': 'Examiner@123',
                'phone': '9876500002',
                'dept': 'Information Technology',
                'desig': 'Assistant Professor',
                'qual': 'M.Tech, Ph.D. (Pursuing)',
                'exp': 6
            }
        ]

        examiner_users = []
        for ed in examiners_data:
            user = User.query.filter_by(username=ed['username']).first()
            if not user:
                user = User(
                    username=ed['username'],
                    email=ed['email'],
                    full_name=ed['full_name'],
                    role='examiner',
                    phone=ed['phone'],
                    is_active=True
                )
                user.set_password(ed['password'])
                db.session.add(user)
                db.session.flush()

                profile = ExaminerProfile(
                    user_id=user.id,
                    department=ed['dept'],
                    designation=ed['desig'],
                    qualification=ed['qual'],
                    experience_years=ed['exp'],
                    status='approved',
                    approved_at=datetime.now(timezone.utc).replace(tzinfo=None),
                    approved_by=admin.id
                )
                db.session.add(profile)
            examiner_users.append(user)

        # ─── Dr. Sunita Rao — pending demo account (approval workflow) ──────────
        sunita = User.query.filter_by(username='dr.sunita').first()
        if not sunita:
            sunita = User(
                username='dr.sunita',
                email='sunita.rao@emp.edu',
                full_name='Dr. Sunita Rao',
                role='examiner',
                phone='9876500003',
                is_active=True
            )
            sunita.set_password('Examiner@123')
            db.session.add(sunita)
            db.session.flush()

            sunita_profile = ExaminerProfile(
                user_id=sunita.id,
                department='Computer Science & Engineering',
                designation='Associate Professor',
                qualification='Ph.D. in Software Engineering',
                experience_years=9,
                status='pending',   # intentionally pending — shown in approval demo
            )
            db.session.add(sunita_profile)
            print("  👤 Added Dr. Sunita Rao (pending) for approval workflow demo")

        # ─── 3. Students ───────────────────────────────────────────────────────
        students_data = [
            {
                'username': 'rahul_kumar',
                'email': 'rahul@student.emp.edu',
                'full_name': 'Rahul Kumar',
                'password': 'Student@123',
                'phone': '9876511111',
                'student_id': 'EMP-2024-001',
                'dept': 'Computer Science',
                'sem': 6,
                'prog': 'B.Tech CSE'
            },
            {
                'username': 'priya_patel',
                'email': 'priya@student.emp.edu',
                'full_name': 'Priya Patel',
                'password': 'Student@123',
                'phone': '9876511112',
                'student_id': 'EMP-2024-002',
                'dept': 'Information Technology',
                'sem': 6,
                'prog': 'B.Tech IT'
            },
            {
                'username': 'amit_verma',
                'email': 'amit@student.emp.edu',
                'full_name': 'Amit Verma',
                'password': 'Student@123',
                'phone': '9876511113',
                'student_id': 'EMP-2024-003',
                'dept': 'Computer Science',
                'sem': 6,
                'prog': 'B.Tech CSE'
            }
        ]

        student_users = []
        for sd in students_data:
            user = User.query.filter_by(username=sd['username']).first()
            if not user:
                user = User(
                    username=sd['username'],
                    email=sd['email'],
                    full_name=sd['full_name'],
                    role='student',
                    phone=sd['phone'],
                    is_active=True
                )
                user.set_password(sd['password'])
                db.session.add(user)
                db.session.flush()

                profile = StudentProfile(
                    user_id=user.id,
                    student_id=sd['student_id'],
                    department=sd['dept'],
                    semester=sd['sem'],
                    program=sd['prog']
                )
                db.session.add(profile)
            student_users.append(user)

        # ─── 4. Courses ────────────────────────────────────────────────────────
        courses_data = [
            {
                'code': 'CS301',
                'name': 'Database Management Systems',
                'desc': 'Relational databases, SQL, ACID properties, transaction processing and indexing.'
            },
            {
                'code': 'CS302',
                'name': 'Web Technologies & Frameworks',
                'desc': 'Client-server architecture, RESTful APIs, Flask, full-stack application development.'
            }
        ]

        courses = []
        for cd in courses_data:
            course = Course.query.filter_by(course_code=cd['code']).first()
            if not course:
                course = Course(
                    course_code=cd['code'],
                    course_name=cd['name'],
                    description=cd['desc'],
                    status='active',
                    created_by=admin.id
                )
                db.session.add(course)
                db.session.flush()
            courses.append(course)

        # ─── 5. Examinations ───────────────────────────────────────────────────
        today = date.today()

        # exam0 → purely for TESTING examiner slot creation (no pre-made slots)
        exam0 = Examination.query.filter_by(exam_name='Software Engineering Practical').first()
        if not exam0:
            exam0 = Examination(
                course_id=courses[0].id,
                exam_name='Software Engineering Practical',
                exam_type='Practical',
                description='Hands-on practical assessment — slot creation is open, no slots created yet. Use this exam to test slot creation as examiner.',
                duration_minutes=45,
                max_marks=60.0,
                slot_creation_start=datetime.combine(today - timedelta(days=1), time(0, 0)),
                slot_creation_end=datetime.combine(today + timedelta(days=14), time(23, 59)),
                slot_booking_start=datetime.combine(today + timedelta(days=3), time(9, 0)),
                slot_booking_end=datetime.combine(today + timedelta(days=12), time(23, 59)),
                status='Slot Creation',
                created_by=admin.id
            )
            db.session.add(exam0)
            db.session.flush()

            # Rubrics for exam0
            for rd in [
                {'name': 'Code Correctness & Logic', 'marks': 25.0, 'desc': 'Working implementation meeting requirements'},
                {'name': 'Algorithm Efficiency', 'marks': 20.0, 'desc': 'Time/space complexity considerations'},
                {'name': 'Code Quality & Documentation', 'marks': 15.0, 'desc': 'Readability, comments, naming conventions'},
            ]:
                db.session.add(ExaminationRubric(
                    examination_id=exam0.id,
                    criterion_name=rd['name'],
                    max_marks=rd['marks'],
                    weightage=1.0,
                    description=rd['desc']
                ))
            db.session.commit()
            print("  📋 Added fresh exam 'Software Engineering Practical' for slot creation testing")

        exam1 = Examination.query.filter_by(exam_name='DBMS Final Viva Voce').first()
        if not exam1:
            exam1 = Examination(
                course_id=courses[0].id,
                exam_name='DBMS Final Viva Voce',
                exam_type='Viva',
                description='Comprehensive viva exam covering normalization, ER-modeling, and SQL query optimization.',
                duration_minutes=20,
                max_marks=50.0,
                slot_creation_start=datetime.combine(today - timedelta(days=2), time(9, 0)),
                slot_creation_end=datetime.combine(today + timedelta(days=10), time(18, 0)),
                slot_booking_start=datetime.combine(today - timedelta(days=1), time(9, 0)),
                slot_booking_end=datetime.combine(today + timedelta(days=7), time(23, 59)),
                status='Booking Open',
                created_by=admin.id
            )
            db.session.add(exam1)
            db.session.flush()

            # Rubrics for Exam 1
            rubrics_data = [
                {'name': 'Conceptual Understanding & Normalization', 'marks': 15.0, 'desc': '1NF to BCNF, Functional Dependencies'},
                {'name': 'SQL Queries & Schema Design', 'marks': 20.0, 'desc': 'Complex joins, subqueries, and table constraints'},
                {'name': 'Transactions & Concurrency Control', 'marks': 15.0, 'desc': 'ACID, 2PL, Locking, and Deadlock resolution'}
            ]
            for rd in rubrics_data:
                rubric = ExaminationRubric(
                    examination_id=exam1.id,
                    criterion_name=rd['name'],
                    max_marks=rd['marks'],
                    weightage=1.0,
                    description=rd['desc']
                )
                db.session.add(rubric)

        exam2 = Examination.query.filter_by(exam_name='Web Tech Project Demonstration').first()
        if not exam2:
            exam2 = Examination(
                course_id=courses[1].id,
                exam_name='Web Tech Project Demonstration',
                exam_type='Project Demo',
                description='Live presentation and code walkthrough of student web application project.',
                duration_minutes=30,
                max_marks=100.0,
                slot_creation_start=datetime.combine(today - timedelta(days=2), time(9, 0)),
                slot_creation_end=datetime.combine(today + timedelta(days=15), time(18, 0)),
                slot_booking_start=datetime.combine(today - timedelta(days=1), time(9, 0)),
                slot_booking_end=datetime.combine(today + timedelta(days=10), time(23, 59)),
                status='Booking Open',
                created_by=admin.id
            )
            db.session.add(exam2)
            db.session.flush()

            rubrics_data2 = [
                {'name': 'UI/UX Design & Responsiveness', 'marks': 25.0, 'desc': 'Visual hierarchy, accessibility, and layouts'},
                {'name': 'Backend Architecture & API Design', 'marks': 35.0, 'desc': 'Flask blueprints, ORM models, authentication'},
                {'name': 'Code Quality & Error Handling', 'marks': 20.0, 'desc': 'Clean structure, modularity, edge case handling'},
                {'name': 'Live Q&A and Viva', 'marks': 20.0, 'desc': 'Understanding of frameworks and technologies used'}
            ]
            for rd in rubrics_data2:
                rubric = ExaminationRubric(
                    examination_id=exam2.id,
                    criterion_name=rd['name'],
                    max_marks=rd['marks'],
                    weightage=1.0,
                    description=rd['desc']
                )
                db.session.add(rubric)

        db.session.commit()

        # ─── 6. Examination Slots ──────────────────────────────────────────────
        examiner1_prof = examiner_users[0].examiner_profile
        examiner2_prof = examiner_users[1].examiner_profile

        slot1 = ExaminationSlot.query.filter_by(venue='Lab 3 - Terminal A').first()
        if not slot1:
            slot1 = ExaminationSlot(
                examination_id=exam1.id,
                examiner_id=examiner1_prof.id,
                date=today + timedelta(days=1),
                start_time=time(10, 0),
                end_time=time(10, 20),
                max_capacity=1,
                available_seats=0,  # Will be booked by student 1
                status='Full',
                venue='Lab 3 - Terminal A',
                notes='Bring your university ID card and lab manual.'
            )
            db.session.add(slot1)

        slot2 = ExaminationSlot.query.filter_by(venue='Lab 3 - Terminal B').first()
        if not slot2:
            slot2 = ExaminationSlot(
                examination_id=exam1.id,
                examiner_id=examiner1_prof.id,
                date=today + timedelta(days=1),
                start_time=time(10, 30),
                end_time=time(10, 50),
                max_capacity=1,
                available_seats=1,
                status='Available',
                venue='Lab 3 - Terminal B',
                notes='Candidate should be seated 5 minutes prior.'
            )
            db.session.add(slot2)

        slot3 = ExaminationSlot.query.filter_by(venue='Seminar Hall 1').first()
        if not slot3:
            slot3 = ExaminationSlot(
                examination_id=exam2.id,
                examiner_id=examiner2_prof.id,
                date=today + timedelta(days=2),
                start_time=time(14, 0),
                end_time=time(14, 30),
                max_capacity=1,
                available_seats=0,  # Will be booked by student 2
                status='Full',
                venue='Seminar Hall 1',
                notes='Keep your project demo repository and slides ready.'
            )
            db.session.add(slot3)

        slot4 = ExaminationSlot.query.filter_by(venue='Seminar Hall 2').first()
        if not slot4:
            slot4 = ExaminationSlot(
                examination_id=exam2.id,
                examiner_id=examiner2_prof.id,
                date=today + timedelta(days=2),
                start_time=time(14, 45),
                end_time=time(15, 15),
                max_capacity=1,
                available_seats=1,
                status='Available',
                venue='Seminar Hall 2',
                notes='Project demo slot.'
            )
            db.session.add(slot4)

        db.session.commit()

        # ─── 7. Bookings & Evaluations ─────────────────────────────────────────
        student1_prof = student_users[0].student_profile
        student2_prof = student_users[1].student_profile

        # Booking 1: Rahul booked Slot 1 (and is already evaluated)
        b1 = Booking.query.filter_by(student_id=student1_prof.id, slot_id=slot1.id).first()
        if not b1:
            b1 = Booking(
                student_id=student1_prof.id,
                slot_id=slot1.id,
                booking_date=datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(hours=5),
                status='Completed'
            )
            db.session.add(b1)
            db.session.flush()

            # Evaluation for Rahul
            eval1 = Evaluation(
                booking_id=b1.id,
                examiner_id=examiner1_prof.id,
                total_marks=44.0,
                remarks='Excellent grasp of normalization and SQL join optimization. Answers were confident and precise.',
                is_published=True,
                evaluated_at=datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(hours=1),
                published_at=datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(minutes=30)
            )
            db.session.add(eval1)
            db.session.flush()

            # Rubric scores for Rahul
            exam1_rubrics = ExaminationRubric.query.filter_by(examination_id=exam1.id).all()
            scores = [14.0, 18.0, 12.0]
            for r, score in zip(exam1_rubrics, scores):
                rs = RubricScore(
                    evaluation_id=eval1.id,
                    rubric_id=r.id,
                    marks_obtained=score
                )
                db.session.add(rs)

        # Booking 2: Priya booked Slot 3 (Upcoming, ready for examiner evaluation)
        b2 = Booking.query.filter_by(student_id=student2_prof.id, slot_id=slot3.id).first()
        if not b2:
            b2 = Booking(
                student_id=student2_prof.id,
                slot_id=slot3.id,
                booking_date=datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(hours=2),
                status='Booked'
            )
            db.session.add(b2)

        db.session.commit()
        print("✅ Demo data successfully seeded!")
        print("\nDemo Accounts Created:")
        print("  👑 Admin:     username=admin        password=Admin@123")
        print("  👨‍🏫 Examiner:  username=dr.sharma    password=Examiner@123 (Approved)")
        print("  👩‍🏫 Examiner:  username=prof.mehta   password=Examiner@123 (Approved)")
        print("  🎓 Student:   username=rahul_kumar  password=Student@123 (Evaluated)")
        print("  🎓 Student:   username=priya_patel  password=Student@123 (Booked slot)")
        print("  🎓 Student:   username=amit_verma   password=Student@123 (Ready to book)")


if __name__ == '__main__':
    seed()
