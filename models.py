from extensions import db
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timezone


def utcnow():
    """Return current naive UTC datetime (avoids deprecated datetime.utcnow)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class BaseModel(db.Model):
    """Abstract base model that supports keyword argument initialization."""
    __abstract__ = True

    def __init__(self, **kwargs):
        super().__init__(**kwargs)


class User(UserMixin, BaseModel):
    """Base user model for Admin, Examiner, Student."""
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False)  # 'admin', 'examiner', 'student'
    full_name = db.Column(db.String(150), nullable=False)
    phone = db.Column(db.String(20))
    created_at = db.Column(db.DateTime, default=utcnow)
    is_active = db.Column(db.Boolean, default=True)

    # Relationships
    examiner_profile = db.relationship(
        'ExaminerProfile',
        foreign_keys='ExaminerProfile.user_id',
        backref=db.backref('user', foreign_keys='ExaminerProfile.user_id', uselist=False),
        uselist=False,
        cascade='all, delete-orphan'
    )
    student_profile = db.relationship('StudentProfile', backref='user', uselist=False, cascade='all, delete-orphan')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f'<User {self.username} ({self.role})>'


class ExaminerProfile(BaseModel):
    """Extended profile for Examiner users."""
    __tablename__ = 'examiner_profiles'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    department = db.Column(db.String(100))
    designation = db.Column(db.String(100))
    qualification = db.Column(db.String(200))
    experience_years = db.Column(db.Integer, default=0)
    status = db.Column(db.String(20), default='pending')  # 'pending', 'approved', 'deactivated'
    approved_at = db.Column(db.DateTime)
    approved_by = db.Column(db.Integer, db.ForeignKey('users.id'))

    # Relationships
    slots = db.relationship('ExaminationSlot', backref='examiner_profile', lazy='dynamic')

    def __repr__(self):
        return f'<ExaminerProfile user_id={self.user_id} status={self.status}>'


class StudentProfile(BaseModel):
    """Extended profile for Student users."""
    __tablename__ = 'student_profiles'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    student_id = db.Column(db.String(50), unique=True)
    department = db.Column(db.String(100))
    semester = db.Column(db.Integer)
    program = db.Column(db.String(100))

    # Relationships
    bookings = db.relationship('Booking', backref='student_profile', lazy='dynamic')

    def __repr__(self):
        return f'<StudentProfile student_id={self.student_id}>'


class Course(BaseModel):
    """Course model."""
    __tablename__ = 'courses'

    id = db.Column(db.Integer, primary_key=True)
    course_code = db.Column(db.String(20), unique=True, nullable=False)
    course_name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    status = db.Column(db.String(20), default='active')  # 'active', 'inactive'
    created_at = db.Column(db.DateTime, default=utcnow)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'))

    # Relationships
    examinations = db.relationship('Examination', backref='course', lazy='dynamic', cascade='all, delete-orphan')

    def __repr__(self):
        return f'<Course {self.course_code} - {self.course_name}>'


class Examination(BaseModel):
    """Examination model."""
    __tablename__ = 'examinations'

    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id'), nullable=False)
    exam_name = db.Column(db.String(200), nullable=False)
    exam_type = db.Column(db.String(50), nullable=False)  # 'Viva', 'Practical', 'Project Demo', 'Assessment'
    description = db.Column(db.Text)
    duration_minutes = db.Column(db.Integer, nullable=False)
    max_marks = db.Column(db.Float, nullable=False)
    slot_creation_start = db.Column(db.DateTime)
    slot_creation_end = db.Column(db.DateTime)
    slot_booking_start = db.Column(db.DateTime)
    slot_booking_end = db.Column(db.DateTime)
    status = db.Column(db.String(30), default='Draft')
    # 'Draft', 'Slot Creation', 'Booking Open', 'Closed', 'Completed'
    created_at = db.Column(db.DateTime, default=utcnow)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'))

    # Relationships
    rubrics = db.relationship('ExaminationRubric', backref='examination', lazy='dynamic', cascade='all, delete-orphan')
    slots = db.relationship('ExaminationSlot', backref='examination', lazy='dynamic', cascade='all, delete-orphan')

    def __repr__(self):
        return f'<Examination {self.exam_name}>'

    @property
    def total_rubric_marks(self):
        return sum(r.max_marks for r in self.rubrics)

    @property
    def total_slots(self):
        return self.slots.count()

    @property
    def total_bookings(self):
        return sum(s.bookings.filter_by(status='Booked').count() +
                   s.bookings.filter_by(status='Completed').count() for s in self.slots)


class ExaminationRubric(BaseModel):
    """Rubric/criteria for evaluating students in an examination."""
    __tablename__ = 'examination_rubrics'

    id = db.Column(db.Integer, primary_key=True)
    examination_id = db.Column(db.Integer, db.ForeignKey('examinations.id'), nullable=False)
    criterion_name = db.Column(db.String(200), nullable=False)
    max_marks = db.Column(db.Float, nullable=False)
    weightage = db.Column(db.Float, default=1.0)
    description = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=utcnow)

    def __repr__(self):
        return f'<Rubric {self.criterion_name} ({self.max_marks} marks)>'


class ExaminationSlot(BaseModel):
    """Time slot created by an examiner for an examination."""
    __tablename__ = 'examination_slots'

    id = db.Column(db.Integer, primary_key=True)
    examination_id = db.Column(db.Integer, db.ForeignKey('examinations.id'), nullable=False)
    examiner_id = db.Column(db.Integer, db.ForeignKey('examiner_profiles.id'), nullable=False)
    date = db.Column(db.Date, nullable=False)
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    max_capacity = db.Column(db.Integer, nullable=False, default=1)
    available_seats = db.Column(db.Integer, nullable=False)
    status = db.Column(db.String(20), default='Available')
    # 'Available', 'Full', 'Cancelled', 'Completed'
    venue = db.Column(db.String(200))
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=utcnow)

    # Relationships
    bookings = db.relationship('Booking', backref='slot', lazy='dynamic', cascade='all, delete-orphan')

    def __repr__(self):
        return f'<Slot {self.id} exam={self.examination_id} date={self.date}>'

    def update_availability(self):
        """Recalculate available seats and update status."""
        active_bookings = (self.bookings.filter_by(status='Booked').count() +
                           self.bookings.filter_by(status='Completed').count())
        self.available_seats = self.max_capacity - active_bookings
        if self.status not in ('Cancelled', 'Completed'):
            self.status = 'Full' if self.available_seats <= 0 else 'Available'



class Booking(BaseModel):
    """Student's booking of an examination slot."""
    __tablename__ = 'bookings'

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('student_profiles.id'), nullable=False)
    slot_id = db.Column(db.Integer, db.ForeignKey('examination_slots.id'), nullable=False)
    booking_date = db.Column(db.DateTime, default=utcnow)
    status = db.Column(db.String(20), default='Booked')
    # 'Booked', 'Cancelled', 'Completed'
    cancellation_reason = db.Column(db.Text)
    cancelled_at = db.Column(db.DateTime)

    # Relationships
    evaluation = db.relationship('Evaluation', backref='booking', uselist=False, cascade='all, delete-orphan')

    def __repr__(self):
        return f'<Booking {self.id} student={self.student_id} slot={self.slot_id}>'


class Evaluation(BaseModel):
    """Evaluation record for a student's booking."""
    __tablename__ = 'evaluations'

    id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey('bookings.id'), nullable=False)
    examiner_id = db.Column(db.Integer, db.ForeignKey('examiner_profiles.id'), nullable=False)
    total_marks = db.Column(db.Float)
    remarks = db.Column(db.Text)
    is_published = db.Column(db.Boolean, default=False)
    evaluated_at = db.Column(db.DateTime, default=utcnow)
    published_at = db.Column(db.DateTime)

    # Relationships
    rubric_scores = db.relationship('RubricScore', backref='evaluation', lazy='dynamic', cascade='all, delete-orphan')

    def __repr__(self):
        return f'<Evaluation booking={self.booking_id} marks={self.total_marks}>'


class RubricScore(BaseModel):
    """Score for a specific rubric criterion."""
    __tablename__ = 'rubric_scores'

    id = db.Column(db.Integer, primary_key=True)
    evaluation_id = db.Column(db.Integer, db.ForeignKey('evaluations.id'), nullable=False)
    rubric_id = db.Column(db.Integer, db.ForeignKey('examination_rubrics.id'), nullable=False)
    marks_obtained = db.Column(db.Float, nullable=False, default=0.0)

    # Relationships
    rubric = db.relationship('ExaminationRubric', backref='scores')

    def __repr__(self):
        return f'<RubricScore rubric={self.rubric_id} marks={self.marks_obtained}>'
