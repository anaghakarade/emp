from flask import (Blueprint, render_template, redirect, url_for, flash,
                   request, abort)
from flask_login import login_required, current_user
from functools import wraps
from extensions import db
from models import (Examination, ExaminationSlot, Booking, Evaluation,
                    ExaminationRubric, RubricScore)
from forms import SlotForm, RemarksForm
from datetime import datetime, date, timezone

examiner_bp = Blueprint('examiner', __name__)


def examiner_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'examiner':
            abort(403)
        if current_user.examiner_profile.status != 'approved':
            flash('Your account is not yet approved.', 'warning')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated


def get_examiner_profile():
    return current_user.examiner_profile


# ─── Dashboard ─────────────────────────────────────────────────────────────────

@examiner_bp.route('/dashboard')
@login_required
@examiner_required
def dashboard():
    profile = get_examiner_profile()
    my_slots = profile.slots.filter(
        ExaminationSlot.status.in_(['Available', 'Full'])
    ).order_by(ExaminationSlot.date).all()

    # Examinations this examiner has slots for
    exam_ids = {s.examination_id for s in my_slots}
    assigned_exams = Examination.query.filter(Examination.id.in_(exam_ids)).all() if exam_ids else []

    # Count total booked students
    total_booked = sum(
        s.bookings.filter(Booking.status.in_(['Booked', 'Completed'])).count() for s in my_slots
    )

    # Pending evaluations
    pending_evals = 0
    for slot in profile.slots.filter_by(status='Completed').all():
        for booking in slot.bookings.filter_by(status='Completed').all():
            if not booking.evaluation or not booking.evaluation.is_published:
                pending_evals += 1

    # Check students who need evaluation
    pending_eval_bookings = []
    for slot in profile.slots.all():
        for booking in slot.bookings.filter(Booking.status.in_(['Booked', 'Completed'])).all():
            if not booking.evaluation or booking.evaluation.total_marks is None:
                pending_eval_bookings.append(booking)

    return render_template('examiner/dashboard.html',
                           profile=profile,
                           my_slots=my_slots,
                           assigned_exams=assigned_exams,
                           total_booked=total_booked,
                           pending_evals=len(pending_eval_bookings))


# ─── Slot Management ──────────────────────────────────────────────────────────

@examiner_bp.route('/examinations')
@login_required
@examiner_required
def examinations():
    """View examinations whose slot-creation window is currently open."""
    today = datetime.now(timezone.utc).replace(tzinfo=None)
    # Show any exam whose slot creation window covers today,
    # regardless of the manual status field (except truly Closed/Completed).
    all_exams = Examination.query.filter(
        ~Examination.status.in_(['Closed', 'Completed'])
    ).all()
    exams = [
        e for e in all_exams
        if e.slot_creation_start and e.slot_creation_end
        and e.slot_creation_start <= today <= e.slot_creation_end
    ]
    return render_template('examiner/examinations.html', examinations=exams)


@examiner_bp.route('/slots')
@login_required
@examiner_required
def my_slots():
    profile = get_examiner_profile()
    slots = profile.slots.order_by(ExaminationSlot.date, ExaminationSlot.start_time).all()
    return render_template('examiner/my_slots.html', slots=slots)


@examiner_bp.route('/examinations/<int:exam_id>/slots/new', methods=['GET', 'POST'])
@login_required
@examiner_required
def new_slot(exam_id):
    exam = Examination.query.get_or_404(exam_id)
    profile = get_examiner_profile()
    today = datetime.now(timezone.utc).replace(tzinfo=None)

    # Validate slot creation window (date-based, not status-string based)
    if not (exam.slot_creation_start and exam.slot_creation_end):
        flash('Slot creation dates have not been set by admin for this examination.', 'danger')
        return redirect(url_for('examiner.examinations'))
    if not (exam.slot_creation_start <= today <= exam.slot_creation_end):
        flash('The slot creation period for this examination is not currently active.', 'danger')
        return redirect(url_for('examiner.examinations'))
    if exam.status in ('Closed', 'Completed'):
        flash('This examination is closed and no longer accepts new slots.', 'danger')
        return redirect(url_for('examiner.examinations'))

    form = SlotForm()
    if form.validate_on_submit():
        # Validate times
        start_time = form.start_time.data
        end_time = form.end_time.data
        if start_time is None or end_time is None or start_time >= end_time:
            flash('End time must be after start time.', 'danger')
            return render_template('examiner/slot_form.html', form=form, exam=exam, title='New Slot')

        slot = ExaminationSlot(
            examination_id=exam_id,
            examiner_id=profile.id,
            date=form.date.data,
            start_time=start_time,
            end_time=end_time,
            max_capacity=form.max_capacity.data,
            available_seats=form.max_capacity.data,
            venue=form.venue.data,
            notes=form.notes.data,
            status='Available'
        )
        db.session.add(slot)
        db.session.commit()
        flash('Slot created successfully.', 'success')
        return redirect(url_for('examiner.my_slots'))
    return render_template('examiner/slot_form.html', form=form, exam=exam, title='New Slot')


@examiner_bp.route('/slots/<int:slot_id>/edit', methods=['GET', 'POST'])
@login_required
@examiner_required
def edit_slot(slot_id):
    slot = ExaminationSlot.query.get_or_404(slot_id)
    profile = get_examiner_profile()

    if slot.examiner_id != profile.id:
        abort(403)

    exam = slot.examination
    # Can only edit before booking starts
    today = datetime.now(timezone.utc).replace(tzinfo=None)
    if exam.slot_booking_start and today >= exam.slot_booking_start:
        flash('Cannot edit slots after booking has started.', 'danger')
        return redirect(url_for('examiner.my_slots'))

    form = SlotForm(obj=slot)
    if form.validate_on_submit():
        start_time = form.start_time.data
        end_time = form.end_time.data
        if start_time is None or end_time is None or start_time >= end_time:
            flash('End time must be after start time.', 'danger')
            return render_template('examiner/slot_form.html', form=form, exam=exam, title='Edit Slot')
        slot.date = form.date.data
        slot.start_time = start_time
        slot.end_time = end_time
        slot.max_capacity = form.max_capacity.data
        slot.venue = form.venue.data
        slot.notes = form.notes.data
        slot.available_seats = form.max_capacity.data - slot.bookings.filter(Booking.status.in_(['Booked', 'Completed'])).count()
        slot.update_availability()
        db.session.commit()
        flash('Slot updated.', 'success')
        return redirect(url_for('examiner.my_slots'))
    return render_template('examiner/slot_form.html', form=form, exam=exam, title='Edit Slot', slot=slot)


@examiner_bp.route('/slots/<int:slot_id>/cancel', methods=['POST'])
@login_required
@examiner_required
def cancel_slot(slot_id):
    slot = ExaminationSlot.query.get_or_404(slot_id)
    profile = get_examiner_profile()
    if slot.examiner_id != profile.id:
        abort(403)

    exam = slot.examination
    today = datetime.now(timezone.utc).replace(tzinfo=None)
    if exam.slot_booking_start and today >= exam.slot_booking_start:
        flash('Cannot cancel slot after booking has started.', 'danger')
        return redirect(url_for('examiner.my_slots'))

    slot.status = 'Cancelled'
    # Cancel associated bookings
    for booking in slot.bookings.filter_by(status='Booked').all():
        booking.status = 'Cancelled'
        booking.cancelled_at = datetime.now(timezone.utc).replace(tzinfo=None)
    db.session.commit()
    flash('Slot cancelled.', 'success')
    return redirect(url_for('examiner.my_slots'))


# ─── View Booked Students ─────────────────────────────────────────────────────

@examiner_bp.route('/slots/<int:slot_id>/students')
@login_required
@examiner_required
def slot_students(slot_id):
    slot = ExaminationSlot.query.get_or_404(slot_id)
    profile = get_examiner_profile()
    if slot.examiner_id != profile.id:
        abort(403)
    bookings = slot.bookings.filter(Booking.status.in_(['Booked', 'Completed'])).all()
    return render_template('examiner/slot_students.html', slot=slot, bookings=bookings)


# ─── Evaluation ───────────────────────────────────────────────────────────────

@examiner_bp.route('/evaluate/<int:booking_id>', methods=['GET', 'POST'])
@login_required
@examiner_required
def evaluate(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    profile = get_examiner_profile()

    # Ensure examiner owns this slot
    if booking.slot.examiner_id != profile.id:
        abort(403)

    exam = booking.slot.examination
    rubrics = exam.rubrics.all()

    # Get or create evaluation
    evaluation = booking.evaluation
    if not evaluation:
        evaluation = Evaluation(
            booking_id=booking_id,
            examiner_id=profile.id
        )
        db.session.add(evaluation)
        db.session.flush()
        # Create rubric score placeholders
        for rubric in rubrics:
            score = RubricScore(evaluation_id=evaluation.id, rubric_id=rubric.id, marks_obtained=0)
            db.session.add(score)
        db.session.commit()

    remarks_form = RemarksForm(obj=evaluation)

    if request.method == 'POST':
        # Collect rubric scores from form
        total = 0
        for rubric in rubrics:
            field_name = f'rubric_{rubric.id}'
            marks_val = request.form.get(field_name, 0)
            try:
                marks_val = float(marks_val)
                marks_val = min(marks_val, rubric.max_marks)
                marks_val = max(marks_val, 0)
            except (ValueError, TypeError):
                marks_val = 0

            # Update RubricScore
            rs = RubricScore.query.filter_by(
                evaluation_id=evaluation.id, rubric_id=rubric.id
            ).first()
            if rs:
                rs.marks_obtained = marks_val
            else:
                rs = RubricScore(evaluation_id=evaluation.id, rubric_id=rubric.id,
                                 marks_obtained=marks_val)
                db.session.add(rs)
            total += marks_val * rubric.weightage

        evaluation.total_marks = round(total, 2)
        evaluation.remarks = request.form.get('remarks', '')
        evaluation.evaluated_at = datetime.now(timezone.utc).replace(tzinfo=None)

        # Check if publishing is requested
        is_published = bool(request.form.get('is_published'))
        evaluation.is_published = is_published
        if is_published:
            evaluation.published_at = datetime.now(timezone.utc).replace(tzinfo=None)
            booking.status = 'Completed'

        db.session.commit()
        if is_published:
            flash('Evaluation submitted and results published to student successfully.', 'success')
        else:
            flash('Evaluation saved as draft. You can publish results when ready.', 'info')
        return redirect(url_for('examiner.slot_students', slot_id=booking.slot_id))

    # Pre-fill rubric scores
    scores = {rs.rubric_id: rs.marks_obtained for rs in evaluation.rubric_scores}
    return render_template('examiner/evaluate.html',
                           booking=booking,
                           evaluation=evaluation,
                           rubrics=rubrics,
                           scores=scores,
                           remarks_form=remarks_form)


@examiner_bp.route('/evaluations/<int:eval_id>/publish', methods=['POST'])
@login_required
@examiner_required
def publish_evaluation(eval_id):
    evaluation = Evaluation.query.get_or_404(eval_id)
    profile = get_examiner_profile()
    if evaluation.examiner_id != profile.id and evaluation.booking.slot.examiner_id != profile.id:
        abort(403)
    evaluation.is_published = True
    evaluation.published_at = datetime.now(timezone.utc).replace(tzinfo=None)
    evaluation.booking.status = 'Completed'
    db.session.commit()
    flash('Results published to student successfully.', 'success')
    return redirect(url_for('examiner.slot_students', slot_id=evaluation.booking.slot_id))
