from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from sqlalchemy import or_
from models import db, WrongQuestion, Question, UploadSession
from services.file_service import save_upload, extract_text_from_file, allowed_file
from services.ai_service import analyze_wrong, extract_questions_from_text

wrongbook_bp = Blueprint('wrongbook', __name__, url_prefix='/api/wrongbook')


@wrongbook_bp.route('/list', methods=['GET'])
@login_required
def list_wrong():
    """Get paginated list of wrong questions with optional filters."""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    subject = request.args.get('subject', '').strip()
    status = request.args.get('status', '').strip()
    search = request.args.get('q', '').strip()

    # Base query
    query = WrongQuestion.query.filter_by(user_id=current_user.id)

    # Filter by mastery status
    if status == 'active' or status == '未掌握':
        query = query.filter(WrongQuestion.mastery_status == '未掌握')
    elif status == 'mastered' or status == '已掌握':
        query = query.filter(WrongQuestion.mastery_status == '已掌握')

    # Filter by subject (join with Question)
    if subject:
        query = query.join(Question, WrongQuestion.question_id == Question.id) \
            .filter(Question.subject == subject)

    # Search
    if search:
        query = query.join(Question, WrongQuestion.question_id == Question.id) \
            .filter(
                or_(
                    Question.title.ilike(f'%{search}%'),
                    WrongQuestion.ai_tags.ilike(f'%{search}%'),
                    WrongQuestion.error_reason.ilike(f'%{search}%'),
                )
            )

    # Order by most recent
    query = query.order_by(WrongQuestion.created_time.desc())

    # Paginate
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    items = pagination.items

    result_items = []
    for wq in items:
        q = wq.question
        result_items.append({
            'id': wq.id,
            'question_id': wq.question_id,
            'question_text': q.title if q else '',
            'title': q.title if q else '',
            'subject': q.subject if q else '',
            'student_answer': q.student_answer if q else '',
            'reference_answer': q.correct_answer if q else '',
            'knowledge_points': wq.ai_tags.split(',') if wq.ai_tags else [],
            'tags': wq.ai_tags.split(',') if wq.ai_tags else [],
            'error_analysis': wq.error_reason,
            'error_reason': wq.error_reason,
            'review_suggestion': wq.review_suggestion,
            'status': wq.mastery_status,
            'mastered': wq.mastery_status == '已掌握',
            'mastery_status': wq.mastery_status,
            'created_at': wq.created_time.isoformat() if wq.created_time else None,
        })

    return jsonify({
        'success': True,
        'items': result_items,
        'data': result_items,
        'total': pagination.total,
        'pages': pagination.pages,
        'page': page,
        'per_page': per_page,
    })


@wrongbook_bp.route('/search', methods=['GET'])
@login_required
def search_wrong():
    """Quick search for wrong questions."""
    q = request.args.get('q', '').strip()
    if not q:
        return jsonify({'success': True, 'items': [], 'data': [], 'total': 0})

    query = WrongQuestion.query.filter_by(user_id=current_user.id) \
        .join(Question, WrongQuestion.question_id == Question.id) \
        .filter(
            or_(
                Question.title.ilike(f'%{q}%'),
                WrongQuestion.ai_tags.ilike(f'%{q}%'),
                WrongQuestion.error_reason.ilike(f'%{q}%'),
            )
        ) \
        .order_by(WrongQuestion.created_time.desc()) \
        .limit(20)

    items = query.all()
    result_items = []
    for wq in items:
        question = wq.question
        result_items.append({
            'id': wq.id,
            'question_id': wq.question_id,
            'question_text': question.title if question else '',
            'title': question.title if question else '',
            'subject': question.subject if question else '',
            'student_answer': question.student_answer if question else '',
            'reference_answer': question.correct_answer if question else '',
            'knowledge_points': wq.ai_tags.split(',') if wq.ai_tags else [],
            'tags': wq.ai_tags.split(',') if wq.ai_tags else [],
            'error_analysis': wq.error_reason,
            'error_reason': wq.error_reason,
            'review_suggestion': wq.review_suggestion,
            'status': wq.mastery_status,
            'mastered': wq.mastery_status == '已掌握',
            'mastery_status': wq.mastery_status,
            'created_at': wq.created_time.isoformat() if wq.created_time else None,
        })

    return jsonify({
        'success': True,
        'items': result_items,
        'data': result_items,
        'total': len(result_items),
    })


@wrongbook_bp.route('/<int:wrong_id>', methods=['GET'])
@login_required
def get_wrong_detail(wrong_id):
    """Get full detail for a wrong question with associated question and answer record."""
    wq = WrongQuestion.query.filter_by(id=wrong_id, user_id=current_user.id).first()
    if not wq:
        return jsonify({'success': False, 'message': '错题记录不存在'}), 404

    question = wq.question
    from models import AnswerRecord
    record = AnswerRecord.query.filter_by(question_id=wq.question_id).first()

    detail = {
        'id': wq.id,
        'question_id': wq.question_id,
        'question_text': question.title if question else '',
        'title': question.title if question else '',
        'subject': question.subject if question else '',
        'student_answer': question.student_answer if question else '',
        'reference_answer': question.correct_answer if question else '',
        'knowledge_points': wq.ai_tags.split(',') if wq.ai_tags else [],
        'tags': wq.ai_tags.split(',') if wq.ai_tags else [],
        'error_analysis': wq.error_reason,
        'error_reason': wq.error_reason,
        'review_suggestion': wq.review_suggestion,
        'status': wq.mastery_status,
        'mastered': wq.mastery_status == '已掌握',
        'mastery_status': wq.mastery_status,
        'created_at': wq.created_time.isoformat() if wq.created_time else None,
        'score': record.score if record else None,
        'feedback': record.ai_feedback if record else '',
    }

    return jsonify({'success': True, 'data': detail})


@wrongbook_bp.route('/<int:wrong_id>/master', methods=['PUT'])
@login_required
def mark_mastered(wrong_id):
    """Mark a wrong question as mastered."""
    wq = WrongQuestion.query.filter_by(id=wrong_id, user_id=current_user.id).first()
    if not wq:
        return jsonify({'success': False, 'message': '错题记录不存在'}), 404

    wq.mastery_status = '已掌握'
    db.session.commit()

    return jsonify({'success': True, 'message': '已标记为掌握'})


@wrongbook_bp.route('/add', methods=['POST'])
@login_required
def add_wrong():
    """Manually add a wrong question with AI analysis."""
    data = request.get_json() or {}
    subject = data.get('subject', '通用').strip()
    title = data.get('title', '').strip()
    user_answer = data.get('user_answer', '').strip()
    correct_answer = data.get('correct_answer', '').strip()
    error_description = data.get('error_description', '').strip()

    if not title or not user_answer:
        return jsonify({'success': False, 'message': '题目内容和你的答案不能为空'}), 400

    # Check duplicate by title prefix
    title_key = title.strip()[:120]
    existing = WrongQuestion.query.filter_by(user_id=current_user.id).join(Question).filter(
        Question.title.like(title_key + '%')
    ).first()
    if existing:
        return jsonify({'success': False, 'message': '该题目已在错题本中，请勿重复录入', 'existing_id': existing.id}), 409

    try:
        analysis = analyze_wrong(subject, title, user_answer, correct_answer, error_description)
    except Exception as e:
        return jsonify({'success': False, 'message': f'AI分析失败: {str(e)}'}), 500

    question = Question(
        user_id=current_user.id, session_id=0,
        title=title, student_answer=user_answer,
        correct_answer=correct_answer or '(未提供)',
        subject=subject, source='manual'
    )
    db.session.add(question)
    db.session.flush()

    wrong = WrongQuestion(
        user_id=current_user.id, question_id=question.id,
        error_reason=analysis.get('error_reason', ''),
        ai_tags=analysis.get('ai_tags', ''),
        review_suggestion=analysis.get('review_suggestion', ''),
        mastery_status='未掌握'
    )
    db.session.add(wrong)
    db.session.commit()

    return jsonify({
        'success': True, 'id': wrong.id,
        'ai_tags': analysis.get('ai_tags', ''),
        'error_reason': analysis.get('error_reason', ''),
        'review_suggestion': analysis.get('review_suggestion', ''),
    }), 201


@wrongbook_bp.route('/add-doc', methods=['POST'])
@login_required
def add_from_doc():
    """Upload a document of wrong questions, AI extracts and analyzes each."""
    if 'file' not in request.files:
        return jsonify({'success': False, 'message': '请选择文件'}), 400
    f = request.files['file']
    if not f.filename or not allowed_file(f.filename):
        return jsonify({'success': False, 'message': '仅支持 PDF/Word 文档'}), 400

    filepath, _, filetype = save_upload(f)
    text = extract_text_from_file(filepath, filetype)
    if not text.strip():
        return jsonify({'success': False, 'message': '未能提取到文字'}), 400

    # Extract questions
    questions = extract_questions_from_text(text)
    count = 0
    for q in questions:
        title = q.get('title', '')
        student_answer = q.get('student_answer', '')
        if not title.strip():
            continue
        try:
            analysis = analyze_wrong(
                subject='通用', title=title, student_answer=student_answer,
                correct_answer=q.get('reference_answer', ''),
                error_desc=q.get('student_answer', '')
            )
        except Exception:
            analysis = {'ai_tags': '', 'error_reason': '请查看详情', 'review_suggestion': ''}

        question = Question(
            user_id=current_user.id, session_id=0,
            title=title, student_answer=student_answer,
            correct_answer=q.get('reference_answer', ''),
            subject='通用', source='manual'
        )
        db.session.add(question)
        db.session.flush()

        wrong = WrongQuestion(
            user_id=current_user.id, question_id=question.id,
            error_reason=analysis.get('error_reason', ''),
            ai_tags=analysis.get('ai_tags', ''),
            review_suggestion=analysis.get('review_suggestion', ''),
            mastery_status='未掌握'
        )
        db.session.add(wrong)
        count += 1

    db.session.commit()
    return jsonify({'success': True, 'count': count, 'summary': f'成功收录 {count} 道错题，AI 已自动分析归类'})
