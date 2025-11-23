from flask import Flask, render_template, redirect, url_for, request, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

app = Flask(__name__)
app.config['SECRET_KEY'] = "secret123"
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///todo.db'

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"


# ----------------- MODELS -----------------
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True)
    password = db.Column(db.String(200))


class Task(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200))
    category = db.Column(db.String(50))
    status = db.Column(db.String(20), default="Pending")
    due_date = db.Column(db.String(20))
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# ----------------- AUTH ROUTES -----------------
@app.route('/')
def home():
    return redirect(url_for('dashboard'))


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        u = request.form['username']
        p = request.form['password']

        hashed = generate_password_hash(p)
        user = User(username=u, password=hashed)

        db.session.add(user)
        db.session.commit()
        flash("Account created successfully!")
        return redirect(url_for('login'))

    return render_template("register.html")


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        u = request.form['username']
        p = request.form['password']

        user = User.query.filter_by(username=u).first()

        if user and check_password_hash(user.password, p):
            login_user(user, remember=True)
            return redirect(url_for('dashboard'))
        else:
            flash("Invalid credentials!")

    return render_template("login.html")


@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))


# ----------------- TASK ROUTES -----------------
@app.route('/dashboard')
@login_required
def dashboard():

    search = request.args.get("search")
    filter_status = request.args.get("status")
    filter_cat = request.args.get("category")

    tasks = Task.query.filter_by(user_id=current_user.id)

    if search:
        tasks = tasks.filter(Task.title.contains(search))

    if filter_status:
        tasks = tasks.filter(Task.status == filter_status)

    if filter_cat:
        tasks = tasks.filter(Task.category == filter_cat)

    tasks = tasks.all()

    return render_template("dashboard.html", tasks=tasks)


@app.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    if request.method == 'POST':
        title = request.form['title']
        category = request.form['category']
        due_date = request.form['due_date']

        t = Task(title=title, category=category,
                 due_date=due_date, user_id=current_user.id)

        db.session.add(t)
        db.session.commit()
        return redirect(url_for('dashboard'))

    return render_template("add_task.html")


@app.route('/complete/<int:id>')
@login_required
def complete(id):
    task = Task.query.get(id)
    task.status = "Completed"
    db.session.commit()
    return redirect(url_for('dashboard'))


@app.route('/delete/<int:id>')
@login_required
def delete(id):
    task = Task.query.get(id)
    db.session.delete(task)
    db.session.commit()
    return redirect(url_for('dashboard'))


# ----------------- REST API -----------------
@app.route('/api/tasks')
def api_tasks():
    tasks = Task.query.all()
    data = [{"id": t.id, "title": t.title, "status": t.status} for t in tasks]
    return jsonify(data)


# ----------------- MAIN -----------------
if __name__ == "__main__":
    with app.app_context():
        db.create_all()

    app.run(debug=True)
