import os
from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from config import Config
from models import db, UploadSession, Question
from services.file_service import allowed_file, save_upload, extract_text_from_file
from services.ai_service import extract_questions_from_text

upload_bp = Blueprint('upload', __name__, url_prefix='/api/upload')


@upload_bp.route('/files', methods=['POST'])
@login_required
def upload_files():
    """Upload files and create an upload session.

    Accepts multipart form data with 'files' field.
    Returns the session_id for subsequent operations.
    """
    files = request.files.getlist('files')
    if not files or len(files) == 0 or (len(files) == 1 and files[0].filename == ''):
        return jsonify({'success': False, 'message': 'Please select files to upload'}), 400

    # Check if session_id is provided (re-upload to existing session)
    session_id = request.form.get('session_id')
    if session_id:
        session = UploadSession.query.filter_by(id=session_id, user_id=current_user.id).first()
        if not session:
            return jsonify({'success': False, 'message': 'Session not found'}), 404
    else:
        session = UploadSession(user_id=current_user.id, status='uploading', file_count=0)
        db.session.add(session)
        db.session.flush()

    saved_files = []
    for file_storage in files:
        if not file_storage or not file_storage.filename:
            continue
        if not allowed_file(file_storage.filename):
            return jsonify({'success': False, 'message': f'Unsupported file format: {file_storage.filename}'}), 400

        try:
            filepath, filename, filetype = save_upload(file_storage)
            saved_files.append({
                'filepath': filepath,
                'filename': filename,
                'filetype': filetype,
            })
        except Exception as e:
            return jsonify({'success': False, 'message': f'Failed to save file: {str(e)}'}), 500

    if not saved_files:
        return jsonify({'success': False, 'message': 'No valid files were uploaded'}), 400

    # Update session
    session.file_count = session.file_count + len(saved_files)
    session.status = 'uploading'
    db.session.commit()

    # Store file info in session for extraction (in production, persist to a files table)
    session_files_key = f'_session_files_{session.id}'
    if not hasattr(upload_bp, '_session_files'):
        upload_bp._session_files = {}
    if session.id not in upload_bp._session_files:
        upload_bp._session_files[session.id] = []
    upload_bp._session_files[session.id].extend(saved_files)

    return jsonify({
        'success': True,
        'message': f'Successfully uploaded {len(saved_files)} file(s)',
        'session_id': session.id,
    })


@upload_bp.route('/extract', methods=['POST'])
@login_required
def extract_questions():
    """Extract questions from uploaded files in a session."""
    data = request.get_json()
    if not data:
        return jsonify({'success': False, 'message': 'Please provide a session ID'}), 400

    session_id = data.get('session_id')
    if not session_id:
        return jsonify({'success': False, 'message': 'Missing session ID'}), 400

    session = UploadSession.query.filter_by(id=session_id, user_id=current_user.id).first()
    if not session:
        return jsonify({'success': False, 'message': 'Session not found'}), 404

    # Get saved file info
    saved_files = []
    if hasattr(upload_bp, '_session_files') and session.id in upload_bp._session_files:
        saved_files = upload_bp._session_files[session.id]

    if not saved_files:
        return jsonify({'success': False, 'message': 'No files uploaded in this session'}), 400

    all_questions = []
    question_number = 0

    for file_info in saved_files:
        filepath = file_info['filepath']
        filetype = file_info['filetype']

        try:
            if filetype in ('pdf', 'docx'):
                # Extract text then use AI to structure questions
                text_content = extract_text_from_file(filepath, filetype)
                if text_content.strip():
                    questions = extract_questions_from_text(text_content)
                else:
                    questions = []
            else:
                questions = []
        except Exception as e:
            # Log error but continue with other files
            print(f"Error extracting from {file_info['filename']}: {e}")
            questions = []

        for q in questions:
            question_number += 1
            question = Question(
                session_id=session.id,
                user_id=current_user.id,
                question_number=q.get('question_number', question_number),
                title=q.get('title', ''),
                student_answer=q.get('student_answer', ''),
                correct_answer=q.get('reference_answer', ''),
                subject=q.get('subject', 'General'),
                knowledge_point='',
                source='upload',
            )
            db.session.add(question)
            all_questions.append(question)

    if all_questions:
        db.session.commit()
        # Refresh to get IDs
        for q in all_questions:
            db.session.refresh(q)
        session.status = 'extracted'

    # If no questions extracted but we had files, add a placeholder question
    if not all_questions and saved_files:
        question_number += 1
        question = Question(
            session_id=session.id,
            user_id=current_user.id,
            question_number=question_number,
            title='Failed to extract questions automatically, please add manually',
            student_answer='',
            correct_answer='',
            subject='General',
            knowledge_point='',
            source='upload',
        )
        db.session.add(question)
        db.session.commit()
        db.session.refresh(question)
        all_questions.append(question)
        session.status = 'extracted'

    db.session.commit()

    return jsonify({
        'success': True,
        'message': f'Successfully extracted {len(all_questions)} question(s)',
        'questions': [q.to_dict() for q in all_questions],
    })


@upload_bp.route('/question/<int:question_id>', methods=['PUT'])
@login_required
def update_question(question_id):
    """Update a question's fields."""
    question = Question.query.filter_by(id=question_id, user_id=current_user.id).first()
    if not question:
        return jsonify({'success': False, 'message': 'Question not found'}), 404

    data = request.get_json()
    if not data:
        return jsonify({'success': False, 'message': 'Please provide update data'}), 400

    if 'title' in data:
        question.title = data['title']
    if 'student_answer' in data:
        question.student_answer = data['student_answer']
    if 'correct_answer' in data:
        question.correct_answer = data['correct_answer']
    if 'subject' in data:
        question.subject = data['subject']
    if 'knowledge_point' in data:
        question.knowledge_point = data['knowledge_point']
    if 'question_number' in data:
        question.question_number = data['question_number']

    db.session.commit()

    return jsonify({
        'success': True,
        'message': 'Question updated',
        'question': question.to_dict(),
    })


@upload_bp.route('/question/<int:question_id>', methods=['DELETE'])
@login_required
def delete_question(question_id):
    """Delete a question."""
    question = Question.query.filter_by(id=question_id, user_id=current_user.id).first()
    if not question:
        return jsonify({'success': False, 'message': 'Question not found'}), 404

    session_id = question.session_id
    db.session.delete(question)
    db.session.commit()

    return jsonify({'success': True, 'message': 'Question deleted'})


@upload_bp.route('/question', methods=['POST'])
@login_required
def add_question():
    """Add a manual question to a session."""
    data = request.get_json()
    if not data:
        return jsonify({'success': False, 'message': 'Please provide question data'}), 400

    session_id = data.get('session_id')
    if not session_id:
        return jsonify({'success': False, 'message': 'Missing session ID'}), 400

    session = UploadSession.query.filter_by(id=session_id, user_id=current_user.id).first()
    if not session:
        return jsonify({'success': False, 'message': 'Session not found'}), 404

    # Get next question number
    max_num = db.session.query(db.func.max(Question.question_number)) \
        .filter_by(session_id=session_id).scalar() or 0

    question = Question(
        session_id=session_id,
        user_id=current_user.id,
        question_number=data.get('question_number', max_num + 1),
        title=data.get('title', ''),
        student_answer=data.get('student_answer', ''),
        correct_answer=data.get('correct_answer', ''),
        subject=data.get('subject', 'General'),
        knowledge_point=data.get('knowledge_point', ''),
        source='manual',
    )
    db.session.add(question)
    db.session.commit()
    db.session.refresh(question)

    return jsonify({
        'success': True,
        'message': 'Question added',
        'question': question.to_dict(),
    })
