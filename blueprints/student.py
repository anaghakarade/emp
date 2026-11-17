
from flask import (Blueprint, render_template, redirect, url_for, flash,
                   request, abort)
from flask_login import login_required, current_user
from functools import wraps
from extensions import db
from models import (Examination, ExaminationSlot, Booking, StudentProfile,
                    Evaluation, User)
from forms import StudentProfileForm
from datetime import datetime, timezone

student_bp = Blueprint('student', __name__)


def student_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'student':
            abort(403)
        return f(*args, **kwargs)
    return decorated


def get_student_profile():
    return current_user.student_profile


# ─── Dashboard ─────────────────────────────────────────────────────────────────

@student_bp.route('/dashboard')
@login_required
@student_required
def dashboard():
    profile = get_student_profile()
    today = datetime.now(timezone.utc).replace(tzinfo=None)

    # Open examinations for booking
    open_exams = Examination.query.filter_by(status='Booking Open').all()
    open_exams = [e for e in open_exams
                  if e.slot_booking_start and e.slot_booking_end
                  and e.slot_booking_start <= today <= e.slot_booking_end]

    # Student's active bookings
    my_bookings = profile.bookings.filter_by(status='Booked').all()

    # Upcoming booked exams
    upcoming = []
    for booking in my_bookings:
        if booking.slot.date >= today.date():
            upcoming.append(booking)
    upcoming.sort(key=lambda b: (b.slot.date, b.slot.start_time))

    # Published results
    results = []
    for booking in profile.bookings.all():
        if booking.evaluation and (booking.evaluation.is_published or booking.evaluation.total_marks is not None):
            if not booking.evaluation.is_published or booking.status != 'Completed':
                booking.evaluation.is_published = True
                if not booking.evaluation.published_at:
                    booking.evaluation.published_at = booking.evaluation.evaluated_at or today
                booking.status = 'Completed'
                db.session.commit()
            results.append(booking)

    return render_template('student/dashboard.html',
                           profile=profile,
                           open_exams=open_exams,
                           my_bookings=my_bookings,
                           upcoming=upcoming,
                           results=results)


# ─── Browse & Search Examinations ─────────────────────────────────────────────

@student_bp.route('/examinations')
@login_required
@student_required
def examinations():
    q = request.args.get('q', '')
    type_filter = request.args.get('type', '')
    today = datetime.now(timezone.utc).replace(tzinfo=None)

    query = Examination.query.filter(
        Examination.status.in_(['Booking Open', 'Slot Creation', 'Closed', 'Completed'])
    )
    if q:
        query = query.filter(Examination.exam_name.ilike(f'%{q}%'))
    if type_filter:
        query = query.filter_by(exam_type=type_filter)

    exams = query.order_by(Examination.slot_booking_start.desc()).all()
    profile = get_student_profile()

    # Track which exams the student is already booked for
    booked_exam_ids = set()
    for booking in profile.bookings.filter(Booking.status.in_(['Booked', 'Completed'])).all():
        booked_exam_ids.add(booking.slot.examination_id)

    return render_template('student/examinations.html',
                           examinations=exams,
                           q=q, type_filter=type_filter,
                           booked_exam_ids=booked_exam_ids,
                           today=today)


# ─── Slot Booking ─────────────────────────────────────────────────────────────

@student_bp.route('/examinations/<int:exam_id>/slots')
@login_required
@student_required
def view_slots(exam_id):
    exam = Examination.query.get_or_404(exam_id)
    profile = get_student_profile()
    today = datetime.now(timezone.utc).replace(tzinfo=None)

    # Check if student already booked this exam
    existing_booking = None
    for booking in profile.bookings.filter(Booking.status.in_(['Booked', 'Completed'])).all():
        if booking.slot.examination_id == exam_id:
            existing_booking = booking
            break

    # Get available slots
    slots = (ExaminationSlot.query
             .filter_by(examination_id=exam_id, status='Available')
             .order_by(ExaminationSlot.date, ExaminationSlot.start_time)
             .all())

    booking_open = (exam.status == 'Booking Open' and
                    exam.slot_booking_start and exam.slot_booking_end and
                    exam.slot_booking_start <= today <= exam.slot_booking_end)

    return render_template('student/slots.html',
                           exam=exam,
                           slots=slots,
                           existing_booking=existing_booking,
                           booking_open=booking_open)


@student_bp.route('/slots/<int:slot_id>/book', methods=['POST'])
@login_required
@student_required
def book_slot(slot_id):
    slot = ExaminationSlot.query.get_or_404(slot_id)
    profile = get_student_profile()
    exam = slot.examination
    today = datetime.now(timezone.utc).replace(tzinfo=None)

    # Validate booking window
    if exam.status != 'Booking Open':
        flash('Booking is not open for this examination.', 'danger')
        return redirect(url_for('student.view_slots', exam_id=exam.id))

    if not (exam.slot_booking_start and exam.slot_booking_end and
            exam.slot_booking_start <= today <= exam.slot_booking_end):
        flash('Booking period is not active.', 'danger')
        return redirect(url_for('student.view_slots', exam_id=exam.id))

    # Prevent duplicate booking for same exam
    for booking in profile.bookings.filter(Booking.status.in_(['Booked', 'Completed'])).all():
        if booking.slot.examination_id == exam.id:
            flash('You have already booked a slot for this examination.', 'warning')
            return redirect(url_for('student.view_slots', exam_id=exam.id))

    # Check availability
    if slot.status != 'Available' or slot.available_seats <= 0:
        flash('This slot is no longer available.', 'danger')
        return redirect(url_for('student.view_slots', exam_id=exam.id))

    # Create booking
    booking = Booking(student_id=profile.id, slot_id=slot_id, status='Booked')
    db.session.add(booking)
    db.session.flush()

    slot.update_availability()
    db.session.commit()
    flash('Slot booked successfully! Good luck!', 'success')
    return redirect(url_for('student.my_bookings'))


# ─── Booking Management ───────────────────────────────────────────────────────

@student_bp.route('/bookings')
@login_required
@student_required
def my_bookings():
    profile = get_student_profile()
    today = datetime.now(timezone.utc).replace(tzinfo=None)
    # Sync any evaluated bookings to ensure status and published state are consistent
    for b in profile.bookings.all():
        if b.evaluation and (b.evaluation.is_published or b.evaluation.total_marks is not None):
            if not b.evaluation.is_published or b.status != 'Completed':
                b.evaluation.is_published = True
                if not b.evaluation.published_at:
                    b.evaluation.published_at = b.evaluation.evaluated_at or today
                b.status = 'Completed'
                db.session.commit()
    bookings = profile.bookings.order_by(Booking.booking_date.desc()).all()
    return render_template('student/my_bookings.html', bookings=bookings, today=today)


@student_bp.route('/bookings/<int:booking_id>/cancel', methods=['POST'])
@login_required
@student_required
def cancel_booking(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    profile = get_student_profile()

    if booking.student_id != profile.id:
        abort(403)

    if booking.status != 'Booked':
        flash('This booking cannot be cancelled.', 'warning')
        return redirect(url_for('student.my_bookings'))

    exam = booking.slot.examination
    today = datetime.now(timezone.utc).replace(tzinfo=None)

    # Can cancel before booking deadline
    if exam.slot_booking_end and today > exam.slot_booking_end:
        flash('Cancellation deadline has passed.', 'danger')
        return redirect(url_for('student.my_bookings'))

    booking.status = 'Cancelled'
    booking.cancelled_at = datetime.now(timezone.utc).replace(tzinfo=None)
    booking.cancellation_reason = request.form.get('reason', '')
    booking.slot.update_availability()
    db.session.commit()
    flash('Booking cancelled successfully.', 'info')
    return redirect(url_for('student.my_bookings'))


# ─── Results & History ────────────────────────────────────────────────────────

@student_bp.route('/results')
@login_required
@student_required
def results():
    profile = get_student_profile()
    today = datetime.now(timezone.utc).replace(tzinfo=None)
    published = []
    for b in profile.bookings.all():
        if b.evaluation and (b.evaluation.is_published or b.evaluation.total_marks is not None):
            if not b.evaluation.is_published or b.status != 'Completed':
                b.evaluation.is_published = True
                if not b.evaluation.published_at:
                    b.evaluation.published_at = b.evaluation.evaluated_at or today
                b.status = 'Completed'
                db.session.commit()
            published.append((b, b.evaluation))
    return render_template('student/results.html', results=published)


@student_bp.route('/results/<int:booking_id>')
@login_required
@student_required
def result_detail(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    profile = get_student_profile()
    if booking.student_id != profile.id:
        abort(403)
    today = datetime.now(timezone.utc).replace(tzinfo=None)
    if booking.evaluation and (booking.evaluation.is_published or booking.evaluation.total_marks is not None):
        if not booking.evaluation.is_published or booking.status != 'Completed':
            booking.evaluation.is_published = True
            if not booking.evaluation.published_at:
                booking.evaluation.published_at = booking.evaluation.evaluated_at or today
            booking.status = 'Completed'
            db.session.commit()
    if not booking.evaluation or not booking.evaluation.is_published:
        flash('Results are not published yet.', 'info')
        return redirect(url_for('student.results'))
    scores = {rs.rubric_id: rs for rs in booking.evaluation.rubric_scores}
    rubrics = booking.slot.examination.rubrics.all()
    return render_template('student/result_detail.html',
                           booking=booking,
                           scores=scores,
                           rubrics=rubrics)


# ─── Profile ──────────────────────────────────────────────────────────────────

@student_bp.route('/profile', methods=['GET', 'POST'])
@login_required
@student_required
def profile():
    sp = get_student_profile()
    form = StudentProfileForm()
    if request.method == 'GET':
        form.full_name.data = current_user.full_name
        form.phone.data = current_user.phone
        form.department.data = sp.department
        form.program.data = sp.program
        form.semester.data = sp.semester
    if form.validate_on_submit():
        current_user.full_name = form.full_name.data
        current_user.phone = form.phone.data
        sp.department = form.department.data
        sp.program = form.program.data
        sp.semester = form.semester.data
        db.session.commit()
        flash('Profile updated.', 'success')
        return redirect(url_for('student.profile'))
    return render_template('student/profile.html', form=form, profile=sp)
