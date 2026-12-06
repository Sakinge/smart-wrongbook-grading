from flask import Blueprint, request, jsonify
from flask_login import login_user, logout_user, login_required, current_user
from models import db, User, UserSettings

auth_bp = Blueprint('auth', __name__, url_prefix='/api/auth')


@auth_bp.route('/register', methods=['POST'])
def register():
    """Register a new user account."""
    data = request.get_json()
    if not data:
        return jsonify({'success': False, 'message': '请提供注册信息'}), 400

    username = (data.get('username') or '').strip()
    password = (data.get('password') or '').strip()

    # Validation
    if not username or len(username) < 3:
        return jsonify({'success': False, 'message': '用户名至少需要3个字符'}), 400
    if len(username) > 50:
        return jsonify({'success': False, 'message': '用户名不能超过50个字符'}), 400
    if not password or len(password) < 6:
        return jsonify({'success': False, 'message': '密码至少需要6位'}), 400

    # Check if username already exists
    existing = User.query.filter_by(username=username).first()
    if existing:
        return jsonify({'success': False, 'message': '用户名已存在'}), 409

    # Create user
    user = User(username=username)
    user.set_password(password)
    db.session.add(user)
    db.session.flush()  # Get user.id

    # Create default settings
    settings = UserSettings(user_id=user.id)
    db.session.add(settings)

    db.session.commit()

    return jsonify({'success': True, 'message': '注册成功'})


@auth_bp.route('/login', methods=['POST'])
def login():
    """Log in an existing user."""
    data = request.get_json()
    if not data:
        return jsonify({'success': False, 'message': '请提供登录信息'}), 400

    username = (data.get('username') or '').strip()
    password = (data.get('password') or '').strip()
    remember = data.get('remember', True)

    if not username or not password:
        return jsonify({'success': False, 'message': '请输入用户名和密码'}), 400

    user = User.query.filter_by(username=username).first()
    if not user or not user.check_password(password):
        return jsonify({'success': False, 'message': '用户名或密码错误'}), 401

    login_user(user, remember=remember)
    return jsonify({'success': True, 'message': '登录成功', 'redirect': '/'})


@auth_bp.route('/logout', methods=['POST'])
@login_required
def logout():
    """Log out the current user."""
    logout_user()
    return jsonify({'success': True, 'message': '已退出登录'})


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
