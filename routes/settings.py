import json
import io
from datetime import datetime
from flask import Blueprint, request, jsonify, Response
from flask_login import login_required, current_user
from models import db, User, UserSettings, UploadSession, Question, AnswerRecord, WrongQuestion
from services.ai_service import _encrypt_api_key

settings_bp = Blueprint('settings', __name__, url_prefix='/api/settings')


@settings_bp.route('', methods=['GET'], strict_slashes=False)
@login_required
def get_settings():
    """Get current user settings (returns masked API key presence)."""
    settings = UserSettings.query.filter_by(user_id=current_user.id).first()
    has_api_key = bool(settings and settings.api_key_encrypted)

    api_key_masked = ''
    if settings and settings.api_key_encrypted:
        # Show a masked version
        if len(settings.api_key_encrypted) > 8:
            api_key_masked = settings.api_key_encrypted[:4] + '****' + settings.api_key_encrypted[-4:]
        else:
            api_key_masked = '****'

    return jsonify({
        'success': True,
        'data': {
            'username': current_user.username,
            'has_api_key': has_api_key,
            'api_key_masked': api_key_masked if has_api_key else '',
        },
    })


@settings_bp.route('/api-key', methods=['PUT'])
@login_required
def save_api_key():
    """Save or update the user's API key."""
    data = request.get_json()
    if not data:
        return jsonify({'success': False, 'message': 'Please provide an API Key'}), 400

    api_key = (data.get('api_key') or '').strip()
    if not api_key:
        return jsonify({'success': False, 'message': 'API Key cannot be empty'}), 400

    # Get or create settings
    settings = UserSettings.query.filter_by(user_id=current_user.id).first()
    if not settings:
        settings = UserSettings(user_id=current_user.id)
        db.session.add(settings)

    # Encrypt and save
    settings.api_key_encrypted = _encrypt_api_key(api_key)
    settings.updated_time = datetime.utcnow()
    db.session.commit()

    # Clear cached API key
    from flask import g
    if hasattr(g, '_cached_api_key'):
        del g._cached_api_key

    return jsonify({'success': True, 'message': 'API Key saved'})


@settings_bp.route('/profile', methods=['PUT'])
@login_required
def update_profile():
    """Update username and/or password."""
    data = request.get_json()
    if not data:
        return jsonify({'success': False, 'message': 'Please provide update data'}), 400

    username = (data.get('username') or '').strip()
    password = (data.get('password') or '').strip()

    # Update username
    if username and username != current_user.username:
        if len(username) < 3:
            return jsonify({'success': False, 'message': 'Username must be at least 3 characters'}), 400
        if len(username) > 50:
            return jsonify({'success': False, 'message': 'Username cannot exceed 50 characters'}), 400

        existing = User.query.filter_by(username=username).first()
        if existing and existing.id != current_user.id:
            return jsonify({'success': False, 'message': 'Username is already taken'}), 409

        current_user.username = username

    # Update password
    if password:
        if len(password) < 6:
            return jsonify({'success': False, 'message': 'New password must be at least 6 characters'}), 400
        current_user.set_password(password)

    db.session.commit()

    return jsonify({
        'success': True,
        'message': 'Profile updated',
        'data': {'username': current_user.username},
    })


@settings_bp.route('/export', methods=['GET'])
@login_required
def export_data():
    """Export all user data as JSON."""
    user = current_user

    # Gather all data
    sessions = UploadSession.query.filter_by(user_id=user.id).order_by(UploadSession.created_time).all()
    questions = Question.query.filter_by(user_id=user.id).order_by(Question.created_time).all()
    answer_records = AnswerRecord.query.filter_by(user_id=user.id).order_by(AnswerRecord.created_time).all()
    wrong_questions = WrongQuestion.query.filter_by(user_id=user.id).order_by(WrongQuestion.created_time).all()

    export_data = {
        'export_time': datetime.utcnow().isoformat(),
        'user': {
            'id': user.id,
            'username': user.username,
            'created_time': user.created_time.isoformat() if user.created_time else None,
        },
        'sessions': [
            {
                'id': s.id,
                'status': s.status,
                'file_count': s.file_count,
                'created_time': s.created_time.isoformat() if s.created_time else None,
            }
            for s in sessions
        ],
        'questions': [q.to_dict() for q in questions],
        'answer_records': [r.to_dict() for r in answer_records],
        'wrong_questions': [
            {
                'id': wq.id,
                'question_id': wq.question_id,
                'error_reason': wq.error_reason,
                'ai_tags': wq.ai_tags,
                'review_suggestion': wq.review_suggestion,
                'mastery_status': wq.mastery_status,
                'created_time': wq.created_time.isoformat() if wq.created_time else None,
            }
            for wq in wrong_questions
        ],
    }

    # Return as downloadable JSON
    json_str = json.dumps(export_data, ensure_ascii=False, indent=2)
    return Response(
        json_str,
        mimetype='application/json',
        headers={
            'Content-Disposition': f'attachment; filename=zuoyepigai_export_{user.id}_{datetime.utcnow().strftime("%Y%m%d_%H%M%S")}.json'
        }
    )


@settings_bp.route('/clear', methods=['DELETE'])
@login_required
def clear_data():
    """Delete all user data (sessions, questions, answer records, wrong questions)."""
    user_id = current_user.id

    # Delete in order to respect foreign key constraints
    WrongQuestion.query.filter_by(user_id=user_id).delete()
    AnswerRecord.query.filter_by(user_id=user_id).delete()
    Question.query.filter_by(user_id=user_id).delete()
    UploadSession.query.filter_by(user_id=user_id).delete()

    # Keep user settings but clear API key
    settings = UserSettings.query.filter_by(user_id=user_id).first()
    if settings:
        settings.api_key_encrypted = None
        settings.updated_time = datetime.utcnow()

    db.session.commit()

    return jsonify({'success': True, 'message': 'All data has been cleared'})
