from flask_wtf import FlaskForm
from wtforms import (StringField, PasswordField, SelectField, TextAreaField,
                     IntegerField, FloatField, DateField, TimeField, SubmitField,
                     BooleanField, HiddenField)
from wtforms.validators import (DataRequired, Email, Length, EqualTo, Optional,
                                NumberRange, ValidationError)
from models import User


# ─── Authentication Forms ──────────────────────────────────────────────────────

class LoginForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired(), Length(3, 80)])
    password = PasswordField('Password', validators=[DataRequired()])
    submit = SubmitField('Login')


class StudentRegistrationForm(FlaskForm):
    full_name = StringField('Full Name', validators=[DataRequired(), Length(2, 150)])
    username = StringField('Username', validators=[DataRequired(), Length(3, 80)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    phone = StringField('Phone', validators=[Optional(), Length(max=20)])
    student_id = StringField('Student ID', validators=[DataRequired(), Length(2, 50)])
    department = StringField('Department', validators=[Optional(), Length(max=100)])
    program = StringField('Program', validators=[Optional(), Length(max=100)])
    semester = IntegerField('Semester', validators=[Optional(), NumberRange(1, 12)])
    password = PasswordField('Password', validators=[DataRequired(), Length(6, 128)])
    confirm_password = PasswordField('Confirm Password',
                                     validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField('Register')

    def validate_username(self, field):
        if User.query.filter_by(username=field.data).first():
            raise ValidationError('Username already taken.')

    def validate_email(self, field):
        if User.query.filter_by(email=field.data).first():
            raise ValidationError('Email already registered.')


class ExaminerRegistrationForm(FlaskForm):
    full_name = StringField('Full Name', validators=[DataRequired(), Length(2, 150)])
    username = StringField('Username', validators=[DataRequired(), Length(3, 80)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    phone = StringField('Phone', validators=[Optional(), Length(max=20)])
    department = StringField('Department', validators=[Optional(), Length(max=100)])
    designation = StringField('Designation', validators=[Optional(), Length(max=100)])
    qualification = StringField('Qualification', validators=[Optional(), Length(max=200)])
    experience_years = IntegerField('Years of Experience', validators=[Optional(), NumberRange(0, 60)])
    password = PasswordField('Password', validators=[DataRequired(), Length(6, 128)])
    confirm_password = PasswordField('Confirm Password',
                                     validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField('Register')

    def validate_username(self, field):
        if User.query.filter_by(username=field.data).first():
            raise ValidationError('Username already taken.')

    def validate_email(self, field):
        if User.query.filter_by(email=field.data).first():
            raise ValidationError('Email already registered.')


# ─── Course Forms ──────────────────────────────────────────────────────────────

class CourseForm(FlaskForm):
    course_code = StringField('Course Code', validators=[DataRequired(), Length(2, 20)])
    course_name = StringField('Course Name', validators=[DataRequired(), Length(2, 200)])
    description = TextAreaField('Description', validators=[Optional()])
    status = SelectField('Status', choices=[('active', 'Active'), ('inactive', 'Inactive')])
    submit = SubmitField('Save Course')


# ─── Examination Forms ─────────────────────────────────────────────────────────

class ExaminationForm(FlaskForm):
    course_id = SelectField('Course', coerce=int, validators=[DataRequired()])
    exam_name = StringField('Examination Name', validators=[DataRequired(), Length(2, 200)])
    exam_type = SelectField('Type', choices=[
        ('Viva', 'Viva'),
        ('Practical', 'Practical'),
        ('Project Demo', 'Project Demo'),
        ('Assessment', 'Assessment')
    ])
    description = TextAreaField('Description', validators=[Optional()])
    duration_minutes = IntegerField('Duration (minutes)', validators=[DataRequired(), NumberRange(1, 480)])
    max_marks = FloatField('Maximum Marks', validators=[DataRequired(), NumberRange(1)])
    slot_creation_start = DateField('Slot Creation Start', validators=[Optional()])
    slot_creation_end = DateField('Slot Creation End', validators=[Optional()])
    slot_booking_start = DateField('Slot Booking Start', validators=[Optional()])
    slot_booking_end = DateField('Slot Booking End', validators=[Optional()])
    status = SelectField('Status', choices=[
        ('Draft', 'Draft'),
        ('Slot Creation', 'Slot Creation'),
        ('Booking Open', 'Booking Open'),
        ('Closed', 'Closed'),
        ('Completed', 'Completed')
    ])
    submit = SubmitField('Save Examination')


# ─── Rubric Forms ──────────────────────────────────────────────────────────────

class RubricForm(FlaskForm):
    criterion_name = StringField('Criterion Name', validators=[DataRequired(), Length(2, 200)])
    max_marks = FloatField('Maximum Marks', validators=[DataRequired(), NumberRange(0.1)])
    weightage = FloatField('Weightage', validators=[Optional(), NumberRange(0.1, 10.0)])
    description = TextAreaField('Description', validators=[Optional()])
    submit = SubmitField('Save Rubric')


# ─── Slot Forms ────────────────────────────────────────────────────────────────

class SlotForm(FlaskForm):
    date = DateField('Date', validators=[DataRequired()])
    start_time = TimeField('Start Time', validators=[DataRequired()])
    end_time = TimeField('End Time', validators=[DataRequired()])
    max_capacity = IntegerField('Max Students', validators=[DataRequired(), NumberRange(1, 100)])
    venue = StringField('Venue', validators=[Optional(), Length(max=200)])
    notes = TextAreaField('Notes', validators=[Optional()])
    submit = SubmitField('Save Slot')


# ─── Evaluation Forms ──────────────────────────────────────────────────────────

class RemarksForm(FlaskForm):
    remarks = TextAreaField('Overall Remarks', validators=[Optional()])
    submit = SubmitField('Submit Evaluation')


# ─── Admin Action Forms ────────────────────────────────────────────────────────

class RescheduleBookingForm(FlaskForm):
    new_slot_id = SelectField('New Slot', coerce=int, validators=[DataRequired()])
    submit = SubmitField('Reschedule')


class ChangeExaminerForm(FlaskForm):
    new_examiner_id = SelectField('New Examiner', coerce=int, validators=[DataRequired()])
    submit = SubmitField('Change Examiner')


class SearchForm(FlaskForm):
    query = StringField('Search', validators=[Optional()])
    submit = SubmitField('Search')


# ─── Profile Edit Forms ────────────────────────────────────────────────────────

class StudentProfileForm(FlaskForm):
    full_name = StringField('Full Name', validators=[DataRequired(), Length(2, 150)])
    phone = StringField('Phone', validators=[Optional(), Length(max=20)])
    department = StringField('Department', validators=[Optional(), Length(max=100)])
    program = StringField('Program', validators=[Optional(), Length(max=100)])
    semester = IntegerField('Semester', validators=[Optional(), NumberRange(1, 12)])
    submit = SubmitField('Update Profile')
