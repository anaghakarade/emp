from flask import Flask, redirect, url_for
from config import Config
from extensions import db, login_manager
from models import User
from datetime import datetime


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Initialize extensions
    db.init_app(app)
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # Make datetime.utcnow available as now() in all Jinja2 templates
    app.jinja_env.globals['now'] = datetime.utcnow

    @app.route('/')
    def root():
        return redirect(url_for('auth.login'))

    # Register blueprints
    from blueprints.auth import auth_bp
    from blueprints.admin import admin_bp
    from blueprints.examiner import examiner_bp
    from blueprints.student import student_bp
    from blueprints.api import api_bp

    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(admin_bp, url_prefix='/admin')
    app.register_blueprint(examiner_bp, url_prefix='/examiner')
    app.register_blueprint(student_bp, url_prefix='/student')
    app.register_blueprint(api_bp, url_prefix='/api')

    # Create tables and seed admin
    with app.app_context():
        db.create_all()
        seed_admin()
        # Auto-sync any evaluations that have marks
        from models import Evaluation
        for ev in Evaluation.query.filter(Evaluation.total_marks.isnot(None)).all():
            if not ev.is_published:
                ev.is_published = True
                ev.published_at = ev.evaluated_at or datetime.utcnow()
                if ev.booking:
                    ev.booking.status = 'Completed'
        db.session.commit()

    return app


def seed_admin():
    """Create the default admin user if none exists."""
    admin = User.query.filter_by(role='admin').first()
    if not admin:
        admin = User(
            username='admin',
            email='admin@emp.edu',
            full_name='System Administrator',
            role='admin',
            phone='0000000000',
            is_active=True
        )
        admin.set_password('Admin@123')
        db.session.add(admin)
        db.session.commit()
        print("✅ Default admin created: username=admin, password=Admin@123")
