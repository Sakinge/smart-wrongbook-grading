import os
from flask import Flask, render_template, send_from_directory
from flask_login import LoginManager
from config import Config
from models import db, User


def create_app():
    """Create and configure the Flask application."""
    app = Flask(__name__)
    app.config.from_object(Config)

    # Ensure instance and upload folders exist
    os.makedirs(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'instance'), exist_ok=True)
    os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)

    # Initialize extensions
    db.init_app(app)
    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = 'login_page'
    login_manager.login_message = 'Please log in first to access this page'
    login_manager.login_message_category = 'warning'

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # Register blueprints
    from routes.auth import auth_bp
    from routes.upload import upload_bp
    from routes.grading import grading_bp
    from routes.wrongbook import wrongbook_bp
    from routes.analysis import analysis_bp
    from routes.settings import settings_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(upload_bp)
    app.register_blueprint(grading_bp)
    app.register_blueprint(wrongbook_bp)
    app.register_blueprint(analysis_bp)
    app.register_blueprint(settings_bp)

    # ================================================================
    # Page Routes
    # ================================================================

    @app.route('/login')
    def login_page():
        """Login page."""
        from flask_login import current_user
        if current_user.is_authenticated:
            return render_template('dashboard.html')
        return render_template('login.html')

    @app.route('/')
    def dashboard():
        """Main dashboard page."""
        from flask_login import current_user
        if not current_user.is_authenticated:
            return render_template('login.html')
        return render_template('dashboard.html')

    @app.route('/grading')
    def grading_page():
        """Grading center page."""
        from flask_login import current_user
        if not current_user.is_authenticated:
            return render_template('login.html')
        return render_template('grading.html')

    @app.route('/wrongbook')
    def wrongbook_page():
        """Wrong question book page."""
        from flask_login import current_user
        if not current_user.is_authenticated:
            return render_template('login.html')
        return render_template('wrongbook.html')

    @app.route('/analysis')
    def analysis_page():
        """Learning analysis page."""
        from flask_login import current_user
        if not current_user.is_authenticated:
            return render_template('login.html')
        return render_template('analysis.html')

    @app.route('/settings')
    def settings_page():
        """Settings page."""
        from flask_login import current_user
        if not current_user.is_authenticated:
            return render_template('login.html')
        return render_template('settings.html')

    # Serve uploaded files (for image preview)
    @app.route('/uploads/<path:filename>')
    def uploaded_file(filename):
        from flask_login import current_user
        if not current_user.is_authenticated:
            return render_template('login.html')
        return send_from_directory(Config.UPLOAD_FOLDER, filename)

    # Handle unauthorized API access
    @login_manager.unauthorized_handler
    def unauthorized():
        from flask import request, jsonify
        if request.path.startswith('/api/'):
            return jsonify({'success': False, 'message': 'Please log in first'}), 401
        return render_template('login.html')

    # Create database tables
    with app.app_context():
        db.create_all()

    return app


if __name__ == '__main__':
    app = create_app()
    app.run(debug=True, host='0.0.0.0', port=5000)
