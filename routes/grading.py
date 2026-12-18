from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
from models import db, UploadSession, Question, AnswerRecord, WrongQuestion
from services.ai_service import _call_chat, _extract_json
from services.file_service import save_upload, extract_text_from_file, allowed_file

grading_bp = Blueprint('grading', __name__, url_prefix='/api/grading')

ONE_SHOT_PROMPT = """You are a professional subject teacher. Below is a student's completed homework. Please grade it question by question.

Grading rules:
1. Determine the correct answer based on the question content (you are the teacher and know the correct answer for each question).
2. Compare the student's answer and determine whether it is correct.
3. If correct: score=100, is_correct=true.
4. If incorrect: score=0, is_correct=false, and provide detailed explanations:
   - error_analysis: analyze where the student went wrong (conceptual confusion? calculation error? logic issue?)
   - review_suggestion: specific review advice for this mistake
5. Tag each question with knowledge_point (knowledge point tags, comma-separated if multiple).

Return JSON (return ONLY JSON, no other text):
{"results":[{"number":1,"title":"question text","student_answer":"student answer","correct_answer":"correct answer","is_correct":true,"score":100,"explanation":"brief explanation","knowledge_point":"knowledge point","error_analysis":"","review_suggestion":""}],"summary":{"total":total_count,"correct":correct_count,"wrong":wrong_count,"accuracy":accuracy_number}}"""

# Note: accuracy should be a NUMBER like 75, not "75%"


@grading_bp.route('/one-shot', methods=['POST'])
@login_required
def one_shot_grade():
    """One-shot grading: upload file -> extract text -> AI grading -> save results -> return report."""
    if 'file' not in request.files:
        return jsonify({'success': False, 'message': 'Please select a file'}), 400

    f = request.files['file']
    if not f.filename:
        return jsonify({'success': False, 'message': 'Please select a file'}), 400
    if not allowed_file(f.filename):
        return jsonify({'success': False, 'message': 'Only PDF / Word (.docx) files are supported'}), 400

    # Save file
    filepath, filename, filetype = save_upload(f)

    # Extract text
    text = extract_text_from_file(filepath, filetype)
    if not text.strip():
        return jsonify({'success': False, 'message': 'Failed to extract text from the file. Please ensure it contains readable text.'}), 400

    # Create session
    session = UploadSession(user_id=current_user.id, status='grading', file_count=1)
    db.session.add(session)
    db.session.flush()

    # AI one-shot grading
    subject = request.form.get('subject', 'Math')
    try:
        result = _call_chat(
            "You are a professional subject teacher. Please grade this homework. Return pure JSON without markdown code blocks.",
            ONE_SHOT_PROMPT + f"\n\nSubject: {subject}\nHomework content:\n{text[:8000]}",
            max_tokens=4000
        )
        data = _extract_json(result)
    except Exception as e:
        return jsonify({'success': False, 'message': f'AI grading failed: {str(e)}'}), 500

    # Save results
    results = data.get('results', [])
    summary = data.get('summary', {})
    # Normalize accuracy: AI may return "75%", 75, or 0.75
    acc = summary.get('accuracy', 0)
    if isinstance(acc, str):
        acc = float(acc.replace('%', '').strip())
    if isinstance(acc, (int, float)) and acc <= 1:
        acc = round(acc * 100)
    summary['accuracy'] = int(acc)
    saved_results = []

    for r in results:
        q = Question(
            session_id=session.id, user_id=current_user.id,
            question_number=r.get('number', 0), title=r.get('title', '')[:500],
            student_answer=r.get('student_answer', ''), correct_answer=r.get('correct_answer', ''),
            subject=subject, knowledge_point=r.get('knowledge_point', ''), source='upload'
        )
        db.session.add(q)
        db.session.flush()

        is_correct = r.get('is_correct', False)
        score = r.get('score', 0)
        record = AnswerRecord(
            user_id=current_user.id, question_id=q.id,
            score=score, is_correct=is_correct,
            ai_feedback=r.get('explanation', ''), error_reason='' if is_correct else r.get('explanation', '')
        )
        db.session.add(record)

        if not is_correct:
            # Check duplicate by title prefix (AI may format slightly differently each time)
            title_key = q.title.strip()[:120]
            existing = WrongQuestion.query.filter_by(user_id=current_user.id).join(Question).filter(
                Question.title.like(title_key + '%')
            ).first()
            if not existing:
                wrong = WrongQuestion(
                    user_id=current_user.id, question_id=q.id,
                    error_reason=r.get('error_analysis', '') or r.get('explanation', ''),
                    ai_tags=r.get('knowledge_point', ''),
                    review_suggestion=r.get('review_suggestion', ''),
                    mastery_status='Not Mastered'
                )
                db.session.add(wrong)

        saved_results.append({
            'number': r.get('number', 0), 'title': r.get('title', '')[:200],
            'student_answer': r.get('student_answer', ''), 'correct_answer': r.get('correct_answer', ''),
            'is_correct': is_correct, 'score': score,
            'explanation': r.get('explanation', ''), 'knowledge_point': r.get('knowledge_point', '')
        })

    session.status = 'completed'
    db.session.commit()

    return jsonify({
        'success': True, 'session_id': session.id,
        'summary': summary, 'results': saved_results,
        'total_questions': len(saved_results)
    })


@grading_bp.route('/result/<int:session_id>', methods=['GET'])
@login_required
def get_result(session_id):
    session = UploadSession.query.filter_by(id=session_id, user_id=current_user.id).first()
    if not session:
        return jsonify({'success': False, 'message': 'Session not found'}), 404

    questions = Question.query.filter_by(session_id=session_id).order_by(Question.question_number).all()
    results = []
    total_correct = 0
    for q in questions:
        record = AnswerRecord.query.filter_by(question_id=q.id).first()
        is_correct = record.is_correct if record else False
        if is_correct: total_correct += 1
        wrong_q = WrongQuestion.query.filter_by(question_id=q.id).first()
        results.append({
            'number': q.question_number, 'title': q.title, 'student_answer': q.student_answer,
            'correct_answer': q.correct_answer, 'is_correct': is_correct,
            'score': record.score if record else None,
            'explanation': record.ai_feedback if record else '',
            'knowledge_point': q.knowledge_point,
            'wrong_book_id': wrong_q.id if wrong_q else None,
            'mastery_status': wrong_q.mastery_status if wrong_q else None
        })

    total = len(results)
    return jsonify({
        'success': True, 'session_id': session.id,
        'summary': {'total': total, 'correct': total_correct, 'wrong': total - total_correct,
                     'accuracy': round(total_correct/total*100,1) if total>0 else 0},
        'results': results
    })
