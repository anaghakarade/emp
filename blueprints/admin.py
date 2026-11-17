from flask import (Blueprint, render_template, redirect, url_for, flash,
                   request, abort)
from flask_login import login_required, current_user
from functools import wraps
from extensions import db
from models import (User, ExaminerProfile, StudentProfile, Course, Examination,
                    ExaminationRubric, ExaminationSlot, Booking, Evaluation)
from forms import (CourseForm, ExaminationForm, RubricForm, SearchForm,
                   RescheduleBookingForm, ChangeExaminerForm)
from datetime import datetime, timezone

admin_bp = Blueprint('admin', __name__)


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'admin':
            abort(403)
        return f(*args, **kwargs)
    return decorated


# ─── Dashboard ─────────────────────────────────────────────────────────────────

@admin_bp.route('/dashboard')
@login_required
@admin_required
def dashboard():
    stats = {
        'courses': Course.query.count(),
        'examinations': Examination.query.count(),
        'examiners': User.query.filter_by(role='examiner').count(),
        'students': User.query.filter_by(role='student').count(),
        'slots': ExaminationSlot.query.count(),
        'bookings': Booking.query.filter_by(status='Booked').count(),
        'pending_examiners': ExaminerProfile.query.filter_by(status='pending').count(),
        'active_exams': Examination.query.filter(
            Examination.status.in_(['Slot Creation', 'Booking Open'])).count(),
    }
    recent_bookings = (Booking.query.order_by(Booking.booking_date.desc()).limit(5).all())
    pending_examiners = (ExaminerProfile.query.filter_by(status='pending')
                         .join(User, ExaminerProfile.user_id == User.id).limit(5).all())
    return render_template('admin/dashboard.html', stats=stats,
                           recent_bookings=recent_bookings,
                           pending_examiners=pending_examiners)


# ─── Course Management ─────────────────────────────────────────────────────────

@admin_bp.route('/courses')
@login_required
@admin_required
def courses():
    q = request.args.get('q', '')
    query = Course.query
    if q:
        query = query.filter(
            Course.course_name.ilike(f'%{q}%') |
            Course.course_code.ilike(f'%{q}%')
        )
    courses_list = query.order_by(Course.created_at.desc()).all()
    return render_template('admin/courses.html', courses=courses_list, q=q)


@admin_bp.route('/courses/new', methods=['GET', 'POST'])
@login_required
@admin_required
def new_course():
    form = CourseForm()
    if form.validate_on_submit():
        # Check unique course code
        existing = Course.query.filter_by(course_code=form.course_code.data).first()
        if existing:
            flash('Course code already exists.', 'danger')
            return render_template('admin/course_form.html', form=form, title='New Course')
        course = Course(
            course_code=form.course_code.data,
            course_name=form.course_name.data,
            description=form.description.data,
            status=form.status.data,
            created_by=current_user.id
        )
        db.session.add(course)
        db.session.commit()
        flash('Course created successfully.', 'success')
        return redirect(url_for('admin.courses'))
    return render_template('admin/course_form.html', form=form, title='New Course')


@admin_bp.route('/courses/<int:course_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_course(course_id):
    course = Course.query.get_or_404(course_id)
    form = CourseForm(obj=course)
    if form.validate_on_submit():
        existing = Course.query.filter(
            Course.course_code == form.course_code.data,
            Course.id != course_id
        ).first()
        if existing:
            flash('Course code already in use.', 'danger')
            return render_template('admin/course_form.html', form=form, title='Edit Course', course=course)
        course.course_code = form.course_code.data
        course.course_name = form.course_name.data
        course.description = form.description.data
        course.status = form.status.data
        db.session.commit()
        flash('Course updated.', 'success')
        return redirect(url_for('admin.courses'))
    return render_template('admin/course_form.html', form=form, title='Edit Course', course=course)


@admin_bp.route('/courses/<int:course_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_course(course_id):
    course = Course.query.get_or_404(course_id)
    db.session.delete(course)
    db.session.commit()
    flash('Course deleted.', 'success')
    return redirect(url_for('admin.courses'))


# ─── Examination Management ────────────────────────────────────────────────────

@admin_bp.route('/examinations')
@login_required
@admin_required
def examinations():
    q = request.args.get('q', '')
    status_filter = request.args.get('status', '')
    query = Examination.query
    if q:
        query = query.filter(Examination.exam_name.ilike(f'%{q}%'))
    if status_filter:
        query = query.filter_by(status=status_filter)
    exams = query.order_by(Examination.created_at.desc()).all()
    return render_template('admin/examinations.html', examinations=exams, q=q,
                           status_filter=status_filter)


@admin_bp.route('/examinations/new', methods=['GET', 'POST'])
@login_required
@admin_required
def new_examination():
    form = ExaminationForm()
    form.course_id.choices = [(c.id, f'{c.course_code} - {c.course_name}')
                               for c in Course.query.filter_by(status='active').all()]
    if form.validate_on_submit():
        exam = Examination(
            course_id=form.course_id.data,
            exam_name=form.exam_name.data,
            exam_type=form.exam_type.data,
            description=form.description.data,
            duration_minutes=form.duration_minutes.data,
            max_marks=form.max_marks.data,
            slot_creation_start=datetime.combine(form.slot_creation_start.data, datetime.min.time()) if form.slot_creation_start.data else None,
            slot_creation_end=datetime.combine(form.slot_creation_end.data, datetime.min.time()) if form.slot_creation_end.data else None,
            slot_booking_start=datetime.combine(form.slot_booking_start.data, datetime.min.time()) if form.slot_booking_start.data else None,
            slot_booking_end=datetime.combine(form.slot_booking_end.data, datetime.min.time()) if form.slot_booking_end.data else None,
            status=form.status.data,
            created_by=current_user.id
        )
        db.session.add(exam)
        db.session.commit()
        flash('Examination created.', 'success')
        return redirect(url_for('admin.examinations'))
    return render_template('admin/exam_form.html', form=form, title='New Examination')


@admin_bp.route('/examinations/<int:exam_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_examination(exam_id):
    exam = Examination.query.get_or_404(exam_id)
    form = ExaminationForm(obj=exam)
    form.course_id.choices = [(c.id, f'{c.course_code} - {c.course_name}')
                               for c in Course.query.filter_by(status='active').all()]
    if request.method == 'GET':
        form.slot_creation_start.data = exam.slot_creation_start.date() if exam.slot_creation_start else None
        form.slot_creation_end.data = exam.slot_creation_end.date() if exam.slot_creation_end else None
        form.slot_booking_start.data = exam.slot_booking_start.date() if exam.slot_booking_start else None
        form.slot_booking_end.data = exam.slot_booking_end.date() if exam.slot_booking_end else None
    if form.validate_on_submit():
        exam.course_id = form.course_id.data
        exam.exam_name = form.exam_name.data
        exam.exam_type = form.exam_type.data
        exam.description = form.description.data
        exam.duration_minutes = form.duration_minutes.data
        exam.max_marks = form.max_marks.data
        exam.slot_creation_start = datetime.combine(form.slot_creation_start.data, datetime.min.time()) if form.slot_creation_start.data else None
        exam.slot_creation_end = datetime.combine(form.slot_creation_end.data, datetime.min.time()) if form.slot_creation_end.data else None
        exam.slot_booking_start = datetime.combine(form.slot_booking_start.data, datetime.min.time()) if form.slot_booking_start.data else None
        exam.slot_booking_end = datetime.combine(form.slot_booking_end.data, datetime.min.time()) if form.slot_booking_end.data else None
        exam.status = form.status.data
        db.session.commit()
        flash('Examination updated.', 'success')
        return redirect(url_for('admin.examinations'))
    return render_template('admin/exam_form.html', form=form, title='Edit Examination', exam=exam)


@admin_bp.route('/examinations/<int:exam_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_examination(exam_id):
    exam = Examination.query.get_or_404(exam_id)
    db.session.delete(exam)
    db.session.commit()
    flash('Examination deleted.', 'success')
    return redirect(url_for('admin.examinations'))


# ─── Rubric Management ─────────────────────────────────────────────────────────

@admin_bp.route('/examinations/<int:exam_id>/rubrics')
@login_required
@admin_required
def rubrics(exam_id):
    exam = Examination.query.get_or_404(exam_id)
    return render_template('admin/rubrics.html', exam=exam, rubrics=exam.rubrics.all())


@admin_bp.route('/examinations/<int:exam_id>/rubrics/new', methods=['GET', 'POST'])
@login_required
@admin_required
def new_rubric(exam_id):
    exam = Examination.query.get_or_404(exam_id)
    form = RubricForm()
    if form.validate_on_submit():
        rubric = ExaminationRubric(
            examination_id=exam_id,
            criterion_name=form.criterion_name.data,
            max_marks=form.max_marks.data,
            weightage=form.weightage.data or 1.0,
            description=form.description.data
        )
        db.session.add(rubric)
        db.session.commit()
        flash('Rubric criterion added.', 'success')
        return redirect(url_for('admin.rubrics', exam_id=exam_id))
    return render_template('admin/rubric_form.html', form=form, exam=exam, title='Add Criterion')


@admin_bp.route('/rubrics/<int:rubric_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_rubric(rubric_id):
    rubric = ExaminationRubric.query.get_or_404(rubric_id)
    form = RubricForm(obj=rubric)
    if form.validate_on_submit():
        rubric.criterion_name = form.criterion_name.data
        rubric.max_marks = form.max_marks.data
        rubric.weightage = form.weightage.data or 1.0
        rubric.description = form.description.data
        db.session.commit()
        flash('Rubric updated.', 'success')
        return redirect(url_for('admin.rubrics', exam_id=rubric.examination_id))
    return render_template('admin/rubric_form.html', form=form,
                           exam=rubric.examination, title='Edit Criterion')


@admin_bp.route('/rubrics/<int:rubric_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_rubric(rubric_id):
    rubric = ExaminationRubric.query.get_or_404(rubric_id)
    exam_id = rubric.examination_id
    db.session.delete(rubric)
    db.session.commit()
    flash('Rubric criterion deleted.', 'success')
    return redirect(url_for('admin.rubrics', exam_id=exam_id))


# ─── Examiner Management ──────────────────────────────────────────────────────

@admin_bp.route('/examiners')
@login_required
@admin_required
def examiners():
    q = request.args.get('q', '')
    status_filter = request.args.get('status', '')
    query = ExaminerProfile.query.join(User, ExaminerProfile.user_id == User.id)
    if q:
        query = query.filter(
            User.full_name.ilike(f'%{q}%') |
            User.username.ilike(f'%{q}%') |
            User.email.ilike(f'%{q}%')
        )
    if status_filter:
        query = query.filter(ExaminerProfile.status == status_filter)
    examiners_list = query.all()
    return render_template('admin/examiners.html', examiners=examiners_list,
                           q=q, status_filter=status_filter)


@admin_bp.route('/examiners/<int:profile_id>/approve', methods=['POST'])
@login_required
@admin_required
def approve_examiner(profile_id):
    profile = ExaminerProfile.query.get_or_404(profile_id)
    profile.status = 'approved'
    profile.approved_at = datetime.now(timezone.utc).replace(tzinfo=None)
    profile.approved_by = current_user.id
    db.session.commit()
    flash(f'Examiner {profile.user.full_name} approved.', 'success')
    return redirect(url_for('admin.examiners'))


@admin_bp.route('/examiners/<int:profile_id>/reject', methods=['POST'])
@login_required
@admin_required
def reject_examiner(profile_id):
    profile = ExaminerProfile.query.get_or_404(profile_id)
    user = profile.user
    db.session.delete(profile)
    db.session.delete(user)
    db.session.commit()
    flash(f'Examiner registration for {user.full_name} has been rejected and removed.', 'danger')
    return redirect(url_for('admin.examiners'))


@admin_bp.route('/examiners/<int:profile_id>/deactivate', methods=['POST'])
@login_required
@admin_required
def deactivate_examiner(profile_id):
    profile = ExaminerProfile.query.get_or_404(profile_id)
    profile.status = 'deactivated'
    db.session.commit()
    flash(f'Examiner {profile.user.full_name} deactivated.', 'warning')
    return redirect(url_for('admin.examiners'))


@admin_bp.route('/examiners/<int:profile_id>/reactivate', methods=['POST'])
@login_required
@admin_required
def reactivate_examiner(profile_id):
    profile = ExaminerProfile.query.get_or_404(profile_id)
    profile.status = 'approved'
    db.session.commit()
    flash(f'Examiner {profile.user.full_name} reactivated.', 'success')
    return redirect(url_for('admin.examiners'))


# ─── Student Management ────────────────────────────────────────────────────────

@admin_bp.route('/students')
@login_required
@admin_required
def students():
    q = request.args.get('q', '')
    query = StudentProfile.query.join(User)
    if q:
        query = query.filter(
            User.full_name.ilike(f'%{q}%') |
            User.username.ilike(f'%{q}%') |
            StudentProfile.student_id.ilike(f'%{q}%')
        )
    students_list = query.all()
    return render_template('admin/students.html', students=students_list, q=q)


# ─── Slot Management ──────────────────────────────────────────────────────────

@admin_bp.route('/slots')
@login_required
@admin_required
def slots():
    exam_id = request.args.get('exam_id', type=int)
    q = request.args.get('q', '')
    query = ExaminationSlot.query
    if exam_id:
        query = query.filter_by(examination_id=exam_id)
    slots_list = query.order_by(ExaminationSlot.date, ExaminationSlot.start_time).all()
    examinations = Examination.query.all()
    return render_template('admin/slots.html', slots=slots_list,
                           examinations=examinations, exam_id=exam_id)


@admin_bp.route('/slots/<int:slot_id>/change-examiner', methods=['GET', 'POST'])
@login_required
@admin_required
def change_examiner(slot_id):
    slot = ExaminationSlot.query.get_or_404(slot_id)
    form = ChangeExaminerForm()
    approved_examiners = ExaminerProfile.query.filter_by(status='approved').join(User, ExaminerProfile.user_id == User.id).all()
    form.new_examiner_id.choices = [(e.id, e.user.full_name) for e in approved_examiners]
    if form.validate_on_submit():
        slot.examiner_id = form.new_examiner_id.data
        db.session.commit()
        flash('Examiner changed successfully.', 'success')
        return redirect(url_for('admin.slots'))
    form.new_examiner_id.data = slot.examiner_id
    return render_template('admin/change_examiner.html', form=form, slot=slot)


# ─── Booking Management ───────────────────────────────────────────────────────

@admin_bp.route('/bookings')
@login_required
@admin_required
def bookings():
    q = request.args.get('q', '')
    status_filter = request.args.get('status', '')
    query = Booking.query.join(ExaminationSlot)
    if status_filter:
        query = query.filter(Booking.status == status_filter)
    bookings_list = query.order_by(Booking.booking_date.desc()).all()
    if q:
        bookings_list = [
            b for b in bookings_list
            if q.lower() in b.student_profile.user.full_name.lower()
            or q.lower() in (b.student_profile.student_id or '').lower()
        ]
    return render_template('admin/bookings.html', bookings=bookings_list,
                           q=q, status_filter=status_filter)


@admin_bp.route('/bookings/<int:booking_id>/reschedule', methods=['GET', 'POST'])
@login_required
@admin_required
def reschedule_booking(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    exam = booking.slot.examination
    form = RescheduleBookingForm()
    available_slots = (ExaminationSlot.query
                       .filter_by(examination_id=exam.id, status='Available')
                       .filter(ExaminationSlot.id != booking.slot_id)
                       .all())
    form.new_slot_id.choices = [
        (s.id, f'{s.date} {s.start_time.strftime("%H:%M")} - {s.examiner_profile.user.full_name} ({s.available_seats} seats)')
        for s in available_slots
    ]
    if form.validate_on_submit():
        old_slot = booking.slot
        booking.slot_id = form.new_slot_id.data
        db.session.flush()
        old_slot.update_availability()
        booking.slot.update_availability()
        db.session.commit()
        flash('Booking rescheduled successfully.', 'success')
        return redirect(url_for('admin.bookings'))
    return render_template('admin/reschedule.html', form=form, booking=booking)


@admin_bp.route('/bookings/<int:booking_id>/cancel', methods=['POST'])
@login_required
@admin_required
def cancel_booking(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    if booking.status == 'Booked':
        booking.status = 'Cancelled'
        booking.cancelled_at = datetime.now(timezone.utc).replace(tzinfo=None)
        booking.slot.update_availability()
        db.session.commit()
        flash('Booking cancelled.', 'success')
    return redirect(url_for('admin.bookings'))


# ─── Publish Results ──────────────────────────────────────────────────────────

@admin_bp.route('/evaluations/<int:eval_id>/publish', methods=['POST'])
@login_required
@admin_required
def publish_evaluation(eval_id):
    evaluation = Evaluation.query.get_or_404(eval_id)
    evaluation.is_published = True
    evaluation.published_at = datetime.now(timezone.utc).replace(tzinfo=None)
    # Mark booking as completed
    evaluation.booking.status = 'Completed'
    db.session.commit()
    flash('Results published to student.', 'success')
    return redirect(url_for('admin.bookings'))
