import csv
import io
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, Response
from werkzeug.security import generate_password_hash, check_password_hash
from models import db, Admin, Student, Quiz, Questions, Options, Student_Answers, Results

app = Flask(__name__)
app.config['SECRET_KEY'] = 'quiz-system-secret-2026'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///quiz_system.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if session.get('role') != 'admin':
            flash('Admin login required.', 'danger')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated


def student_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if session.get('role') != 'student':
            flash('Student login required.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated


with app.app_context():
    db.create_all()
    if not Admin.query.filter_by(username='admin').first():
        db.session.add(Admin(
            username='admin',
            password_hash=generate_password_hash('admin123')
        ))
        db.session.commit()


@app.route('/')
def index():
    if session.get('role') == 'admin':
        return redirect(url_for('admin_dashboard'))
    if session.get('role') == 'student':
        return redirect(url_for('student_dashboard'))
    return redirect(url_for('login'))


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')

        if not full_name or not email or len(password) < 6:
            flash('All fields are required and password must be at least 6 characters.', 'danger')
            return redirect(url_for('register'))

        if Student.query.filter_by(email=email).first():
            flash('An account with that email already exists.', 'warning')
            return redirect(url_for('register'))

        student = Student(
            full_name=full_name,
            email=email,
            password_hash=generate_password_hash(password)
        )
        db.session.add(student)
        db.session.commit()
        flash('Registration complete. Please log in.', 'success')
        return redirect(url_for('login'))

    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        role = request.form.get('role')
        identifier = request.form.get('identifier', '').strip()
        password = request.form.get('password', '')

        if role == 'admin':
            admin = Admin.query.filter_by(username=identifier).first()
            if admin and check_password_hash(admin.password_hash, password):
                session.clear()
                session['role'] = 'admin'
                session['user_id'] = admin.admin_id
                session['username'] = admin.username
                return redirect(url_for('admin_dashboard'))
            flash('Invalid admin credentials.', 'danger')

        elif role == 'student':
            student = Student.query.filter_by(email=identifier.lower()).first()
            if student and check_password_hash(student.password_hash, password):
                session.clear()
                session['role'] = 'student'
                session['user_id'] = student.student_id
                session['username'] = student.full_name
                return redirect(url_for('student_dashboard'))
            flash('Invalid student email or password.', 'danger')

    return render_template('login.html')


@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully.', 'info')
    return redirect(url_for('login'))


@app.route('/admin/dashboard')
@admin_required
def admin_dashboard():
    quizzes = Quiz.query.order_by(Quiz.created_at.desc()).all()
    students = Student.query.order_by(Student.created_at.desc()).all()
    total_attempts = Results.query.count()
    return render_template(
        'admin_dashboard.html',
        quizzes=quizzes,
        students=students,
        total_attempts=total_attempts
    )


@app.route('/admin/quiz/create', methods=['POST'])
@admin_required
def create_quiz():
    title = request.form.get('title', '').strip()
    description = request.form.get('description', '').strip()
    duration = request.form.get('duration_minutes', type=int)
    total_marks = request.form.get('total_marks', type=int)

    if not title or not duration or duration <= 0 or not total_marks or total_marks <= 0:
        flash('Enter a valid quiz title, duration greater than 0, and total marks greater than 0.', 'danger')
        return redirect(url_for('admin_dashboard'))

    quiz = Quiz(
        title=title,
        description=description,
        duration_minutes=duration,
        total_marks=total_marks
    )
    db.session.add(quiz)
    db.session.commit()
    flash('Quiz created. Add questions below.', 'success')
    return redirect(url_for('manage_questions', quiz_id=quiz.quiz_id))


@app.route('/admin/quiz/<int:quiz_id>/delete', methods=['POST'])
@admin_required
def delete_quiz(quiz_id):
    quiz = Quiz.query.get_or_404(quiz_id)
    db.session.delete(quiz)
    db.session.commit()
    flash('Quiz deleted.', 'info')
    return redirect(url_for('admin_dashboard'))


@app.route('/admin/quiz/<int:quiz_id>/questions', methods=['GET', 'POST'])
@admin_required
def manage_questions(quiz_id):
    quiz = Quiz.query.get_or_404(quiz_id)

    if request.method == 'POST':
        q_text = request.form.get('question_text', '').strip()
        marks = request.form.get('marks', type=int) or 1
        opts = [request.form.get(f'option_{i}', '').strip() for i in range(1, 5)]
        correct_idx = request.form.get('correct_option')

        if not q_text or marks <= 0 or not all(opts) or not correct_idx:
            flash('Complete the question text, positive marks, all 4 options, and the correct answer.', 'danger')
            return redirect(url_for('manage_questions', quiz_id=quiz_id))

        question = Questions(quiz_id=quiz.quiz_id, question_text=q_text, marks=marks)
        db.session.add(question)
        db.session.flush()

        for idx, text in enumerate(opts, start=1):
            db.session.add(Options(
                question_id=question.question_id,
                option_text=text,
                is_correct=(str(idx) == correct_idx)
            ))

        db.session.commit()
        flash('Question added.', 'success')
        return redirect(url_for('manage_questions', quiz_id=quiz_id))

    return render_template('manage_questions.html', quiz=quiz)


@app.route('/admin/question/<int:question_id>/edit', methods=['GET', 'POST'])
@admin_required
def edit_question(question_id):
    question = Questions.query.get_or_404(question_id)

    if request.method == 'POST':
        q_text = request.form.get('question_text', '').strip()
        marks = request.form.get('marks', type=int)
        correct_option_id = request.form.get('correct_option_id', type=int)

        if not q_text or not marks or marks <= 0:
            flash('Question text and marks greater than 0 are required.', 'danger')
            return redirect(url_for('edit_question', question_id=question_id))

        question.question_text = q_text
        question.marks = marks
        for opt in question.options:
            updated_text = request.form.get(f'option_{opt.option_id}', '').strip()
            if updated_text:
                opt.option_text = updated_text
            opt.is_correct = (opt.option_id == correct_option_id)

        db.session.commit()
        flash('Question updated.', 'success')
        return redirect(url_for('manage_questions', quiz_id=question.quiz_id))

    return render_template('edit_question.html', question=question)


@app.route('/admin/question/<int:question_id>/delete', methods=['POST'])
@admin_required
def delete_question(question_id):
    question = Questions.query.get_or_404(question_id)
    quiz_id = question.quiz_id
    db.session.delete(question)
    db.session.commit()
    flash('Question deleted.', 'info')
    return redirect(url_for('manage_questions', quiz_id=quiz_id))


@app.route('/admin/results')
@admin_required
def admin_results():
    results = Results.query.order_by(Results.submitted_at.desc()).all()
    return render_template('admin_results.html', results=results)


@app.route('/admin/report/export')
@admin_required
def export_report():
    results = Results.query.order_by(Results.submitted_at.desc()).all()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        'Result ID', 'Student Name', 'Student Email', 'Quiz Title',
        'Score', 'Total Marks', 'Percentage', 'Submitted At'
    ])

    for r in results:
        pct = round((r.score / r.total_marks) * 100, 2) if r.total_marks > 0 else 0
        writer.writerow([
            r.result_id,
            r.student.full_name,
            r.student.email,
            r.quiz.title,
            r.score,
            r.total_marks,
            f"{pct}%",
            r.submitted_at.strftime('%Y-%m-%d %H:%M:%S')
        ])

    return Response(
        output.getvalue(),
        mimetype='text/csv',
        headers={'Content-Disposition': 'attachment; filename=student_performance_report.csv'}
    )


@app.route('/student/dashboard')
@student_required
def student_dashboard():
    quizzes = Quiz.query.order_by(Quiz.created_at.desc()).all()
    history = Results.query.filter_by(student_id=session['user_id']).order_by(Results.submitted_at.desc()).all()
    return render_template('student_dashboard.html', quizzes=quizzes, history=history)

@app.route('/student/quiz/<int:quiz_id>/start')
@student_required
def take_quiz(quiz_id):
    quiz = Quiz.query.get_or_404(quiz_id)
    question_count = len(quiz.questions)
    if question_count == 0:
        flash('This quiz has no questions yet. Ask the admin to add questions first.', 'warning')
        return redirect(url_for('student_dashboard'))
    return render_template('take_quiz.html', quiz=quiz, question_count=question_count)


@app.route('/student/quiz/<int:quiz_id>/submit', methods=['POST'])
@student_required
def submit_quiz(quiz_id):
    quiz = Quiz.query.get_or_404(quiz_id)
    student_id = session['user_id']

    earned_score = 0
    possible_question_marks = sum(q.marks for q in quiz.questions)

    for question in quiz.questions:
        selected_opt_id = request.form.get(f'question_{question.question_id}', type=int)

        db.session.add(Student_Answers(
            student_id=student_id,
            quiz_id=quiz.quiz_id,
            question_id=question.question_id,
            selected_option_id=selected_opt_id
        ))

        if selected_opt_id:
            selected_option = Options.query.get(selected_opt_id)
            if selected_option and selected_option.question_id == question.question_id and selected_option.is_correct:
                earned_score += question.marks

    if possible_question_marks > 0 and possible_question_marks != quiz.total_marks:
        final_score = round((earned_score / possible_question_marks) * quiz.total_marks)
    else:
        final_score = earned_score

    result = Results(
        student_id=student_id,
        quiz_id=quiz.quiz_id,
        score=final_score,
        total_marks=quiz.total_marks
    )
    db.session.add(result)
    db.session.commit()

    return redirect(url_for('view_result', result_id=result.result_id))


@app.route('/student/result/<int:result_id>')
@student_required
def view_result(result_id):
    result = Results.query.get_or_404(result_id)
    if result.student_id != session['user_id']:
        flash('Unauthorized access.', 'danger')
        return redirect(url_for('student_dashboard'))
    return render_template('quiz_result.html', result=result)


if __name__ == '__main__':
    app.run(debug=True)