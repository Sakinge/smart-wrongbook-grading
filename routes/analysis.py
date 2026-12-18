import json
from flask import Blueprint, jsonify
from flask_login import login_required, current_user
from services.analysis_service import get_overview, get_knowledge_distribution, get_recent_sessions, get_subject_accuracy
from services.ai_service import generate_suggestion

analysis_bp = Blueprint('analysis', __name__, url_prefix='/api/analysis')


@analysis_bp.route('/overview', methods=['GET'])
@login_required
def overview():
    """Get dashboard overview: stats + recent sessions."""
    try:
        overview_data = get_overview(current_user.id)
        recent_sessions = get_recent_sessions(current_user.id, limit=5)

        return jsonify({
            'success': True,
            'data': overview_data,
            'recent_sessions': recent_sessions,
            'trend': overview_data.get('trend_30d', []),
        })
    except Exception as e:
        return jsonify({'success': False, 'message': f'Failed to fetch overview data: {str(e)}'}), 500


@analysis_bp.route('/subjects', methods=['GET'])
@login_required
def subjects():
    """Get accuracy breakdown by subject."""
    try:
        data = get_subject_accuracy(current_user.id)
        return jsonify({'success': True, 'subjects': data})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@analysis_bp.route('/knowledge', methods=['GET'])
@login_required
def knowledge():
    """Get knowledge point distribution from wrong questions."""
    try:
        distribution = get_knowledge_distribution(current_user.id)
        return jsonify({
            'success': True,
            'distribution': distribution,
        })
    except Exception as e:
        return jsonify({'success': False, 'message': f'Failed to fetch knowledge point distribution: {str(e)}'}), 500


@analysis_bp.route('/suggestion', methods=['GET'])
@login_required
def suggestion():
    """Generate AI learning suggestion based on user statistics."""
    try:
        # Gather stats for the suggestion
        overview_data = get_overview(current_user.id)
        distribution = get_knowledge_distribution(current_user.id)

        # Build stats JSON for AI
        weak_points = [d['tag'] for d in distribution[:5]] if distribution else []
        stats = {
            'total_graded': overview_data.get('total_graded', 0),
            'accuracy_rate': overview_data.get('accuracy_rate', 0),
            'wrong_count': overview_data.get('wrong_count', 0),
            'pending_review': overview_data.get('pending_review', 0),
            'weak_points': weak_points,
            'top_weak_areas': [{'tag': d['tag'], 'count': d['count']} for d in distribution[:3]],
        }

        # Try AI suggestion, fallback to static if AI fails
        suggestion_text = ''
        tags = []
        try:
            ai_result = generate_suggestion(stats)
            # AI may return 'suggestion'/'tags' or 'suggestion_text'/'weak_points'
            suggestion_text = ai_result.get('suggestion_text') or ai_result.get('suggestion', '')
            weak_points_result = ai_result.get('weak_points') or ai_result.get('tags', [])
            if weak_points_result:
                tags = weak_points_result
        except Exception as e:
            print(f"AI suggestion generation failed: {e}")

        # Fallback suggestion if AI didn't produce one
        if not suggestion_text:
            accuracy = overview_data.get('accuracy_rate', 0)
            wrong_count = overview_data.get('wrong_count', 0)
            if wrong_count == 0 and overview_data.get('total_graded', 0) > 0:
                suggestion_text = 'Awesome! You answered all questions correctly so far. Keep up the great work and challenge yourself with harder problems!'
                tags = ['Keep Going', 'Challenge']
            elif wrong_count > 0:
                suggestion_text = f'Your current accuracy is {accuracy}%, with {wrong_count} wrong questions to review.'
                if weak_points:
                    suggestion_text += f' Weak areas are mainly concentrated in: {", ".join(weak_points[:3])}. Focus on targeted practice for these topics to solidify your foundation.'
                else:
                    suggestion_text += ' Review the questions in your wrongbook, analyze the error reasons, and practice accordingly.'
                tags = weak_points[:5] if weak_points else ['Wrongbook Review', 'Consolidation']
            else:
                suggestion_text = 'Start your first homework grading! After uploading your homework, AI will generate personalized study advice based on your performance.'
                tags = ['Start Grading']

        return jsonify({
            'success': True,
            'suggestion_text': suggestion_text,
            'weak_points': tags,
        })
    except Exception as e:
        return jsonify({'success': False, 'message': f'Failed to generate suggestions: {str(e)}'}), 500
