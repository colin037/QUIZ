from flask import Flask, render_template, request, redirect, url_for, abort
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from models import db, User, Quiz, Question, Result

from sqlalchemy import event
from sqlalchemy.engine import Engine
import sqlite3

@event.listens_for(Engine, "connect")
def enable_sqlite_fk(dbapi_connection, connection_record):
    if isinstance(dbapi_connection, sqlite3.Connection):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON;")
        cursor.close()

app = Flask(__name__)
app.secret_key = "secret123"

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

login_manager = LoginManager()
login_manager.login_view = "login"
login_manager.init_app(app)


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# ---------------- HOME ----------------
@app.route('/')
def home():
    return redirect('/login')


# ---------------- REGISTER ----------------
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        existing_user = User.query.filter_by(
            username=request.form['username']
        ).first()

        if existing_user:
            return render_template("user_exists.html")

        user = User(
            username=request.form['username'],
            password=request.form['password'],
            role=request.form['role']
        )

        db.session.add(user)
        db.session.commit()
        return redirect('/login')

    return render_template('register.html')
# ---------------- LOGIN ----------------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user = User.query.filter_by(
            username=request.form['username'],
            password=request.form['password']
        ).first()

        if user:
            login_user(user)
            return redirect('/dashboard')

    return render_template('login.html')


# ---------------- LOGOUT ----------------
@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect('/login')


# ---------------- DASHBOARD ----------------
@app.route('/dashboard')
@login_required
def dashboard():
    quizzes = Quiz.query.all()
    return render_template('dashboard.html', quizzes=quizzes)


# ---------------- CREATE QUIZ ----------------
@app.route('/create_quiz', methods=['GET', 'POST'])
@login_required
def create_quiz():
    if current_user.role != 'admin':
        abort(403)

    if request.method == 'POST':
        quiz = Quiz(
            title=request.form['title'],
            description=request.form['description']
        )
        db.session.add(quiz)
        db.session.commit()
        return redirect('/dashboard')

    return render_template('create_quiz.html')


# ---------------- DELETE QUIZ ----------------
@app.route('/delete_quiz/<int:id>')
@login_required
def delete_quiz(id):
    if current_user.role != 'admin':
        abort(403)

    quiz = Quiz.query.get(id)
    db.session.delete(quiz)
    db.session.commit()
    return redirect('/dashboard')


# ---------------- ADD QUESTION ----------------
@app.route('/add_question/<int:quiz_id>', methods=['GET', 'POST'])
@login_required
def add_question(quiz_id):
    if current_user.role != 'admin':
        abort(403)

    if request.method == 'POST':
        correct_key = request.form['correct']
        correct_value = request.form[correct_key]

        q = Question(
            quiz_id=quiz_id,
            question=request.form['question'],
            option1=request.form['option1'],
            option2=request.form['option2'],
            option3=request.form['option3'],
            option4=request.form['option4'],
            correct_answer=correct_value
        )
        db.session.add(q)
        db.session.commit()
        return redirect('/dashboard')

    return render_template('add_question.html', quiz_id=quiz_id)


# ---------------- ATTEMPT QUIZ ----------------
@app.route('/attempt/<int:quiz_id>', methods=['GET', 'POST'])
@login_required
def attempt_quiz(quiz_id):
    questions = Question.query.filter_by(quiz_id=quiz_id).all()

    if request.method == 'POST':
        score = 0

        for q in questions:
            if request.form.get(str(q.id)) == q.correct_answer:
                score += 1

        result = Result(
            user_id=current_user.id,
            quiz_id=quiz_id,
            score=score
        )
        db.session.add(result)
        db.session.commit()

        return render_template('result.html', score=score, total=len(questions))

    return render_template('attempt_quiz.html', questions=questions)



if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)