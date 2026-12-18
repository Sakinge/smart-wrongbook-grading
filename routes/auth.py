from flask import Blueprint, request, jsonify
from flask_login import login_user, logout_user, login_required, current_user
from models import db, User, UserSettings

auth_bp = Blueprint('auth', __name__, url_prefix='/api/auth')


@auth_bp.route('/register', methods=['POST'])
def register():
    """Register a new user account."""
    data = request.get_json()
    if not data:
        return jsonify({'success': False, 'message': 'Please provide registration details'}), 400

    username = (data.get('username') or '').strip()
    password = (data.get('password') or '').strip()

    # Validation
    if not username or len(username) < 3:
        return jsonify({'success': False, 'message': 'Username must be at least 3 characters'}), 400
    if len(username) > 50:
        return jsonify({'success': False, 'message': 'Username cannot exceed 50 characters'}), 400
    if not password or len(password) < 6:
        return jsonify({'success': False, 'message': 'Password must be at least 6 characters'}), 400

    # Check if username already exists
    existing = User.query.filter_by(username=username).first()
    if existing:
        return jsonify({'success': False, 'message': 'Username already exists'}), 409

    # Create user
    user = User(username=username)
    user.set_password(password)
    db.session.add(user)
    db.session.flush()  # Get user.id

    # Create default settings
    settings = UserSettings(user_id=user.id)
    db.session.add(settings)

    db.session.commit()

    return jsonify({'success': True, 'message': 'Registration successful'})


@auth_bp.route('/login', methods=['POST'])
def login():
    """Log in an existing user."""
    data = request.get_json()
    if not data:
        return jsonify({'success': False, 'message': 'Please provide login credentials'}), 400

    username = (data.get('username') or '').strip()
    password = (data.get('password') or '').strip()
    remember = data.get('remember', True)

    if not username or not password:
        return jsonify({'success': False, 'message': 'Please enter username and password'}), 400

    user = User.query.filter_by(username=username).first()
    if not user or not user.check_password(password):
        return jsonify({'success': False, 'message': 'Invalid username or password'}), 401

    login_user(user, remember=remember)
    return jsonify({'success': True, 'message': 'Login successful', 'redirect': '/'})


@auth_bp.route('/logout', methods=['POST'])
@login_required
def logout():
    """Log out the current user."""
    logout_user()
    return jsonify({'success': True, 'message': 'Logged out'})


@auth_bp.route('/me', methods=['GET'])
def me():
    """Get current user authentication status."""
    if current_user.is_authenticated:
        return jsonify({
            'authenticated': True,
            'user': {
                'id': current_user.id,
                'username': current_user.username,
            }
        })
    return jsonify({'authenticated': False, 'user': None})
