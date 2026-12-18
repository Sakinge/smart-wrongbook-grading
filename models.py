from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()


class User(UserMixin, db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, index=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    created_time = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    settings = db.relationship('UserSettings', backref='user', uselist=False, cascade='all, delete-orphan')
    upload_sessions = db.relationship('UploadSession', backref='user', lazy='dynamic', cascade='all, delete-orphan')
    questions = db.relationship('Question', backref='user', lazy='dynamic', cascade='all, delete-orphan')
    answer_records = db.relationship('AnswerRecord', backref='user', lazy='dynamic', cascade='all, delete-orphan')
    wrong_questions = db.relationship('WrongQuestion', backref='user', lazy='dynamic', cascade='all, delete-orphan')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f'<User {self.username}>'


class UserSettings(db.Model):
    __tablename__ = 'user_settings'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), unique=True, nullable=False)
    api_key_encrypted = db.Column(db.Text, nullable=True)
    updated_time = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f'<UserSettings user_id={self.user_id}>'


class UploadSession(db.Model):
    __tablename__ = 'upload_sessions'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), index=True, nullable=False)
    status = db.Column(db.String(20), default='uploading', nullable=False)  # uploading, extracted, grading, completed
    file_count = db.Column(db.Integer, default=0)
    created_time = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    questions = db.relationship('Question', backref='session', lazy='dynamic', cascade='all, delete-orphan')

    def __repr__(self):
        return f'<UploadSession {self.id} status={self.status}>'


class Question(db.Model):
    __tablename__ = 'questions'

    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey('upload_sessions.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    question_number = db.Column(db.Integer, default=0)
    title = db.Column(db.Text, nullable=True)
    subject = db.Column(db.String(50), default='General')
    student_answer = db.Column(db.Text, nullable=True)
    correct_answer = db.Column(db.Text, nullable=True)
    knowledge_point = db.Column(db.String(200), nullable=True)
    source = db.Column(db.String(20), default='upload')  # upload or manual
    created_time = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    answer_records = db.relationship('AnswerRecord', backref='question', lazy='dynamic', cascade='all, delete-orphan')
    wrong_questions = db.relationship('WrongQuestion', backref='question', lazy='dynamic', cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'session_id': self.session_id,
            'question_number': self.question_number,
            'title': self.title,
            'subject': self.subject,
            'student_answer': self.student_answer,
            'correct_answer': self.correct_answer,
            'knowledge_point': self.knowledge_point,
            'source': self.source,
            'created_time': self.created_time.isoformat() if self.created_time else None,
        }

    def __repr__(self):
        return f'<Question {self.id} subject={self.subject}>'


class AnswerRecord(db.Model):
    __tablename__ = 'answer_records'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), index=True, nullable=False)
    question_id = db.Column(db.Integer, db.ForeignKey('questions.id'), nullable=False)
    score = db.Column(db.Integer, default=0)
    is_correct = db.Column(db.Boolean, default=False)
    ai_feedback = db.Column(db.Text, nullable=True)
    error_reason = db.Column(db.Text, nullable=True)
    created_time = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'question_id': self.question_id,
            'score': self.score,
            'is_correct': self.is_correct,
            'ai_feedback': self.ai_feedback,
            'error_reason': self.error_reason,
            'created_time': self.created_time.isoformat() if self.created_time else None,
        }

    def __repr__(self):
        return f'<AnswerRecord {self.id} correct={self.is_correct}>'


class WrongQuestion(db.Model):
    __tablename__ = 'wrong_questions'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), index=True, nullable=False)
    question_id = db.Column(db.Integer, db.ForeignKey('questions.id'), nullable=False)
    error_reason = db.Column(db.Text, nullable=True)
    ai_tags = db.Column(db.String(500), nullable=True)
    review_suggestion = db.Column(db.Text, nullable=True)
    mastery_status = db.Column(db.String(20), default='Not Mastered')
    created_time = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        question = self.question
        return {
            'id': self.id,
            'question_id': self.question_id,
            'title': question.title if question else '',
            'subject': question.subject if question else '',
            'student_answer': question.student_answer if question else '',
            'correct_answer': question.correct_answer if question else '',
            'knowledge_point': question.knowledge_point if question else '',
            'error_reason': self.error_reason,
            'tags': self.ai_tags.split(',') if self.ai_tags else [],
            'review_suggestion': self.review_suggestion,
            'mastery_status': self.mastery_status,
            'created_time': self.created_time.isoformat() if self.created_time else None,
        }

    def __repr__(self):
        return f'<WrongQuestion {self.id} status={self.mastery_status}>'
