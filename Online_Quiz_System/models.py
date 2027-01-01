from datetime import datetime
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class Admin(db.Model):
    __tablename__ = 'Admin'
    admin_id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)


class Student(db.Model):
    __tablename__ = 'Student'
    student_id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    answers = db.relationship('Student_Answers', backref='student', lazy=True, cascade="all, delete-orphan")
    results = db.relationship('Results', backref='student', lazy=True, cascade="all, delete-orphan")


class Quiz(db.Model):
    __tablename__ = 'Quiz'
    quiz_id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=True)
    duration_minutes = db.Column(db.Integer, nullable=False)
    total_marks = db.Column(db.Integer, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    questions = db.relationship('Questions', backref='quiz', lazy=True, cascade="all, delete-orphan")
    results = db.relationship('Results', backref='quiz', lazy=True, cascade="all, delete-orphan")


class Questions(db.Model):
    __tablename__ = 'Questions'
    question_id = db.Column(db.Integer, primary_key=True)
    quiz_id = db.Column(db.Integer, db.ForeignKey('Quiz.quiz_id'), nullable=False)
    question_text = db.Column(db.Text, nullable=False)
    marks = db.Column(db.Integer, default=1, nullable=False)

    options = db.relationship('Options', backref='question', lazy=True, cascade="all, delete-orphan")
    student_answers = db.relationship('Student_Answers', backref='question', lazy=True, cascade="all, delete-orphan")


class Options(db.Model):
    __tablename__ = 'Options'
    option_id = db.Column(db.Integer, primary_key=True)
    question_id = db.Column(db.Integer, db.ForeignKey('Questions.question_id'), nullable=False)
    option_text = db.Column(db.String(255), nullable=False)
    is_correct = db.Column(db.Boolean, default=False, nullable=False)


class Student_Answers(db.Model):
    __tablename__ = 'Student_Answers'
    answer_id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('Student.student_id'), nullable=False)
    quiz_id = db.Column(db.Integer, db.ForeignKey('Quiz.quiz_id'), nullable=False)
    question_id = db.Column(db.Integer, db.ForeignKey('Questions.question_id'), nullable=False)
    selected_option_id = db.Column(db.Integer, db.ForeignKey('Options.option_id'), nullable=True)
    attempt_timestamp = db.Column(db.DateTime, default=datetime.utcnow)


class Results(db.Model):
    __tablename__ = 'Results'
    result_id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('Student.student_id'), nullable=False)
    quiz_id = db.Column(db.Integer, db.ForeignKey('Quiz.quiz_id'), nullable=False)
    score = db.Column(db.Integer, nullable=False)
    total_marks = db.Column(db.Integer, nullable=False)
    submitted_at = db.Column(db.DateTime, default=datetime.utcnow)