from urllib.parse import urlsplit
from flask import Blueprint, render_template, redirect, url_for, flash, request, session
from flask_login import login_user, logout_user, login_required, current_user
from sqlalchemy.exc import IntegrityError
from extensions import db
from forms import LoginForm, RegisterForm
from models import User
bp = Blueprint("auth", __name__)

def home(user):
    return url_for("admin.dashboard" if user.role == "admin" else "customer.dashboard")

def safe_next(target):
    if not target or not target.startswith("/") or target.startswith("//") or "\\" in target:
        return None
    return None if urlsplit(target).netloc else target

@bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(home(current_user))
    form = RegisterForm()
    if form.validate_on_submit():
        user = User(full_name=form.full_name.data, email=form.email.data.lower(),
                    phone=form.phone.data, address=form.address.data)
        user.set_password(form.password.data)
        try:
            db.session.add(user)
            db.session.commit()
            flash("Account created. Log in to continue.", "success")
            return redirect(url_for("auth.login"))
        except IntegrityError:
            db.session.rollback()
            form.email.errors.append("This email is already registered.")
    return render_template("auth/register.html", form=form)

@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(home(current_user))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.lower()).first()
        if user and user.check_password(form.password.data):
            session.clear()
            session.permanent = True
            login_user(user)
            return redirect(safe_next(request.args.get("next")) or home(user))
        flash("Email or password is incorrect.", "danger")
    return render_template("auth/login.html", form=form)

@bp.post("/logout")
@login_required
def logout():
    logout_user()
    for key in [k for k in session if k != "_remember"]:
        session.pop(key)
    flash("You have logged out.", "success")
    return redirect(url_for("auth.login"))
