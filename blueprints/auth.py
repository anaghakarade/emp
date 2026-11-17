from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from extensions import db
from models import User, ExaminerProfile, StudentProfile
from forms import LoginForm, StudentRegistrationForm, ExaminerRegistrationForm

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for(f'{current_user.role}.dashboard'))
    return render_template('auth/index.html')


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for(f'{current_user.role}.dashboard'))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user and user.check_password(form.password.data):
            if not user.is_active:
                flash('Your account has been deactivated. Contact admin.', 'danger')
                return redirect(url_for('auth.login'))
            # Examiner must be approved
            if user.role == 'examiner':
                profile = user.examiner_profile
                if not profile or profile.status == 'pending':
                    flash('Your account is pending admin approval.', 'warning')
                    return redirect(url_for('auth.login'))
                if profile.status == 'deactivated':
                    flash('Your examiner account has been deactivated.', 'danger')
                    return redirect(url_for('auth.login'))
            login_user(user)
            flash(f'Welcome back, {user.full_name}!', 'success')
            next_page = request.args.get('next')
            if next_page:
                return redirect(next_page)
            return redirect(url_for(f'{user.role}.dashboard'))
        flash('Invalid username or password.', 'danger')
    return render_template('auth/login.html', form=form)


@auth_bp.route('/register/student', methods=['GET', 'POST'])
def register_student():
    if current_user.is_authenticated:
        return redirect(url_for(f'{current_user.role}.dashboard'))
    form = StudentRegistrationForm()
    if form.validate_on_submit():
        user = User(
            username=form.username.data,
            email=form.email.data,
            full_name=form.full_name.data,
            phone=form.phone.data,
            role='student',
            is_active=True
        )
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.flush()

        profile = StudentProfile(
            user_id=user.id,
            student_id=form.student_id.data,
            department=form.department.data,
            program=form.program.data,
            semester=form.semester.data
        )
        db.session.add(profile)
        db.session.commit()
        flash('Registration successful! Please log in.', 'success')
        return redirect(url_for('auth.login'))
    return render_template('auth/register_student.html', form=form)


@auth_bp.route('/register/examiner', methods=['GET', 'POST'])
def register_examiner():
    if current_user.is_authenticated:
        return redirect(url_for(f'{current_user.role}.dashboard'))
    form = ExaminerRegistrationForm()
    if form.validate_on_submit():
        user = User(
            username=form.username.data,
            email=form.email.data,
            full_name=form.full_name.data,
            phone=form.phone.data,
            role='examiner',
            is_active=True
        )
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.flush()

        profile = ExaminerProfile(
            user_id=user.id,
            department=form.department.data,
            designation=form.designation.data,
            qualification=form.qualification.data,
            experience_years=form.experience_years.data or 0,
            status='pending'
        )
        db.session.add(profile)
        db.session.commit()
        flash('Registration submitted! Please wait for admin approval.', 'info')
        return redirect(url_for('auth.login'))
    return render_template('auth/register_examiner.html', form=form)


@auth_bp.route('/logout', methods=['GET', 'POST'])
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('auth.login'))
