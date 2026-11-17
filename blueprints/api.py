from flask import Blueprint, jsonify, request
from models import (User, ExaminerProfile, StudentProfile, Course, Examination,
                    ExaminationSlot, Booking, Evaluation)
from extensions import db

api_bp = Blueprint('api', __name__)


def serialize_course(c):
    return {
        'id': c.id,
        'course_code': c.course_code,
        'course_name': c.course_name,
        'description': c.description,
        'status': c.status
    }


def serialize_examination(e):
    return {
        'id': e.id,
        'course_id': e.course_id,
        'course_name': e.course.course_name if e.course else None,
        'exam_name': e.exam_name,
        'exam_type': e.exam_type,
        'duration_minutes': e.duration_minutes,
        'max_marks': e.max_marks,
        'status': e.status,
        'slot_booking_start': e.slot_booking_start.isoformat() if e.slot_booking_start else None,
        'slot_booking_end': e.slot_booking_end.isoformat() if e.slot_booking_end else None,
    }


def serialize_slot(s):
    return {
        'id': s.id,
        'examination_id': s.examination_id,
        'examiner_name': s.examiner_profile.user.full_name,
        'date': s.date.isoformat(),
        'start_time': s.start_time.strftime('%H:%M'),
        'end_time': s.end_time.strftime('%H:%M'),
        'max_capacity': s.max_capacity,
        'available_seats': s.available_seats,
        'status': s.status,
        'venue': s.venue
    }


def serialize_booking(b):
    return {
        'id': b.id,
        'student_name': b.student_profile.user.full_name,
        'student_id': b.student_profile.student_id,
        'slot_id': b.slot_id,
        'exam_name': b.slot.examination.exam_name,
        'booking_date': b.booking_date.isoformat(),
        'status': b.status
    }


def serialize_examiner(ep):
    return {
        'id': ep.id,
        'name': ep.user.full_name,
        'email': ep.user.email,
        'department': ep.department,
        'designation': ep.designation,
        'status': ep.status
    }


def serialize_student(sp):
    return {
        'id': sp.id,
        'name': sp.user.full_name,
        'email': sp.user.email,
        'student_id': sp.student_id,
        'department': sp.department,
        'program': sp.program
    }


# ─── Courses ──────────────────────────────────────────────────────────────────

@api_bp.route('/courses', methods=['GET'])
def get_courses():
    courses = Course.query.all()
    return jsonify([serialize_course(c) for c in courses])


@api_bp.route('/courses/<int:course_id>', methods=['GET'])
def get_course(course_id):
    c = Course.query.get_or_404(course_id)
    return jsonify(serialize_course(c))


# ─── Examinations ─────────────────────────────────────────────────────────────

@api_bp.route('/examinations', methods=['GET'])
def get_examinations():
    status = request.args.get('status')
    query = Examination.query
    if status:
        query = query.filter_by(status=status)
    exams = query.all()
    return jsonify([serialize_examination(e) for e in exams])


@api_bp.route('/examinations/<int:exam_id>', methods=['GET'])
def get_examination(exam_id):
    e = Examination.query.get_or_404(exam_id)
    return jsonify(serialize_examination(e))


@api_bp.route('/examinations/<int:exam_id>/slots', methods=['GET'])
def get_exam_slots(exam_id):
    slots = ExaminationSlot.query.filter_by(examination_id=exam_id).all()
    return jsonify([serialize_slot(s) for s in slots])


# ─── Examiners ────────────────────────────────────────────────────────────────

@api_bp.route('/examiners', methods=['GET'])
def get_examiners():
    profiles = ExaminerProfile.query.filter_by(status='approved').all()
    return jsonify([serialize_examiner(ep) for ep in profiles])


@api_bp.route('/examiners/<int:profile_id>', methods=['GET'])
def get_examiner(profile_id):
    ep = ExaminerProfile.query.get_or_404(profile_id)
    return jsonify(serialize_examiner(ep))


# ─── Students ─────────────────────────────────────────────────────────────────

@api_bp.route('/students', methods=['GET'])
def get_students():
    profiles = StudentProfile.query.all()
    return jsonify([serialize_student(sp) for sp in profiles])


@api_bp.route('/students/<int:profile_id>', methods=['GET'])
def get_student(profile_id):
    sp = StudentProfile.query.get_or_404(profile_id)
    return jsonify(serialize_student(sp))


@api_bp.route('/students/<int:profile_id>/bookings', methods=['GET'])
def get_student_bookings(profile_id):
    sp = StudentProfile.query.get_or_404(profile_id)
    return jsonify([serialize_booking(b) for b in sp.bookings.all()])


# ─── Bookings ─────────────────────────────────────────────────────────────────

@api_bp.route('/bookings', methods=['GET'])
def get_bookings():
    status = request.args.get('status')
    query = Booking.query
    if status:
        query = query.filter_by(status=status)
    bookings = query.all()
    return jsonify([serialize_booking(b) for b in bookings])


@api_bp.route('/bookings/<int:booking_id>', methods=['GET'])
def get_booking(booking_id):
    b = Booking.query.get_or_404(booking_id)
    return jsonify(serialize_booking(b))


# ─── Stats ────────────────────────────────────────────────────────────────────

@api_bp.route('/stats', methods=['GET'])
def get_stats():
    return jsonify({
        'courses': Course.query.count(),
        'examinations': Examination.query.count(),
        'examiners': ExaminerProfile.query.filter_by(status='approved').count(),
        'students': StudentProfile.query.count(),
        'slots': ExaminationSlot.query.count(),
        'active_bookings': Booking.query.filter_by(status='Booked').count(),
    })
