from datetime import datetime, timedelta
from sqlalchemy import func, case
from models import db, AnswerRecord, WrongQuestion, UploadSession, Question


def get_overview(user_id):
    """Get overview statistics for a user's dashboard.

    Returns:
        dict: {
            total_questions: int,
            correct_rate: float (percentage),
            total_wrong: int,
            unmastered: int,
            trend_30d: [{date, total, correct, rate}]
        }
    """
    # Total graded questions
    total_questions = AnswerRecord.query.filter_by(user_id=user_id).count()
    total_correct = AnswerRecord.query.filter_by(user_id=user_id, is_correct=True).count()
    total_wrong = WrongQuestion.query.filter_by(user_id=user_id).count()
    unmastered = WrongQuestion.query.filter_by(user_id=user_id, mastery_status='Not Mastered').count()

    correct_rate = round((total_correct / total_questions * 100), 1) if total_questions > 0 else 0.0

    # 30-day trend
    thirty_days_ago = datetime.utcnow() - timedelta(days=30)
    records = (
        db.session.query(
            func.date(AnswerRecord.created_time).label('date'),
            func.count(AnswerRecord.id).label('total'),
            func.sum(case((AnswerRecord.is_correct == True, 1), else_=0)).label('correct'),
        )
        .filter(AnswerRecord.user_id == user_id)
        .filter(AnswerRecord.created_time >= thirty_days_ago)
        .group_by(func.date(AnswerRecord.created_time))
        .order_by(func.date(AnswerRecord.created_time))
        .all()
    )

    trend_30d = []
    for r in records:
        rate = round((r.correct / r.total * 100), 1) if r.total > 0 else 0.0
        trend_30d.append({
            'date': str(r.date),
            'total': r.total,
            'correct': r.correct,
            'rate': rate,
        })

    return {
        'total_graded': total_questions,
        'accuracy_rate': correct_rate,
        'wrong_count': total_wrong,
        'pending_review': unmastered,
        'trend_30d': trend_30d,
    }


def get_knowledge_distribution(user_id):
    """Get knowledge point distribution from wrong questions.

    Returns:
        list: [{tag, count, rate}]
    """
    wrong_questions = WrongQuestion.query.filter_by(user_id=user_id).all()

    tag_counts = {}
    total_tags = 0
    for wq in wrong_questions:
        if wq.ai_tags:
            tags = [t.strip() for t in wq.ai_tags.split(',') if t.strip()]
            for tag in tags:
                tag_counts[tag] = tag_counts.get(tag, 0) + 1
                total_tags += 1

    distribution = []
    for tag, count in sorted(tag_counts.items(), key=lambda x: x[1], reverse=True):
        rate = round((count / total_tags * 100), 1) if total_tags > 0 else 0.0
        distribution.append({'tag': tag, 'count': count, 'rate': rate})

    # If no tags, try to use knowledge_point from questions linked to wrong questions
    if not distribution:
        knowledge_counts = {}
        for wq in wrong_questions:
            question = wq.question
            if question and question.knowledge_point:
                kp = question.knowledge_point.strip()
                if kp:
                    knowledge_counts[kp] = knowledge_counts.get(kp, 0) + 1
        total_kp = sum(knowledge_counts.values())
        for kp, count in sorted(knowledge_counts.items(), key=lambda x: x[1], reverse=True):
            rate = round((count / total_kp * 100), 1) if total_kp > 0 else 0.0
            distribution.append({'tag': kp, 'count': count, 'rate': rate})

    return distribution


def get_subject_accuracy(user_id):
    """Get accuracy breakdown by subject.

    Returns:
        list: [{subject, total, correct, accuracy}]
    """
    results = (
        db.session.query(
            Question.subject,
            func.count(AnswerRecord.id).label('total'),
            func.sum(case((AnswerRecord.is_correct == True, 1), else_=0)).label('correct'),
        )
        .join(AnswerRecord, AnswerRecord.question_id == Question.id)
        .filter(AnswerRecord.user_id == user_id)
        .group_by(Question.subject)
        .order_by(func.count(AnswerRecord.id).desc())
        .all()
    )

    return [
        {
            'subject': s or 'General',
            'total': t,
            'correct': c or 0,
            'accuracy': round((c or 0) / t * 100, 1) if t > 0 else 0
        }
        for s, t, c in results
    ]


def get_recent_sessions(user_id, limit=5):
    """Get recent upload sessions for the user.

    Returns:
        list: [{id, status, file_count, subject, created_time}]
    """
    sessions = (
        UploadSession.query
        .filter_by(user_id=user_id)
        .order_by(UploadSession.created_time.desc())
        .limit(limit)
        .all()
    )

    result = []
    for s in sessions:
        # Get average score for this session
        question_ids = [q.id for q in s.questions.all()]
        if question_ids:
            avg_record = (
                db.session.query(
                    func.avg(AnswerRecord.score).label('avg_score'),
                    func.count(AnswerRecord.id).label('count'),
                )
                .filter(AnswerRecord.question_id.in_(question_ids))
                .first()
            )
            avg_score = round(float(avg_record.avg_score), 1) if avg_record and avg_record.avg_score else None
        else:
            avg_score = None

        # Get subject from first question
        first_question = s.questions.first()
        subject = first_question.subject if first_question else 'General'

        result.append({
            'id': s.id,
            'status': s.status,
            'file_count': s.file_count,
            'subject': subject,
            'score': avg_score,
            'created_at': s.created_time.isoformat() if s.created_time else None,
        })

    return result
