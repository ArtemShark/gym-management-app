from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app
from flask_login import login_user, logout_user, login_required, current_user
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from sqlalchemy.exc import IntegrityError
from ..extensions import db
from ..models import User, RoleEnum, Client, Trainer
from ..forms import LoginForm, RegisterForm, RequestResetForm, ResetPasswordForm

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")

def _ts():
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"])

@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.index"))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.lower()).first()
        if user and user.check_password(form.password.data):
            login_user(user)
            flash("Welcome back!", "success")
            next_url = request.args.get("next") or url_for("main.index")
            return redirect(next_url)
        flash("Invalid credentials", "danger")
    return render_template("auth/login.html", form=form)

@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("main.index"))
    form = RegisterForm()
    if form.validate_on_submit():
        if User.query.filter_by(email=form.email.data.lower()).first():
            flash("This email is already registered.", "warning")
            return render_template("auth/register.html", form=form)
        user = User(
            name=form.name.data.strip(),
            email=form.email.data.lower(),
            role=RoleEnum(form.role.data),
        )
        user.set_password(form.password.data)
        db.session.add(user)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            flash("This email is already registered.", "warning")
            return render_template("auth/register.html", form=form)

        try:
            if user.role == RoleEnum.client and not Client.query.filter_by(email=user.email).first():
                c = Client(full_name=user.name, email=user.email)
                db.session.add(c)
            if user.role == RoleEnum.trainer and not Trainer.query.filter_by(email=user.email).first():
                t = Trainer(full_name=user.name, email=user.email, specialty=None)
                db.session.add(t)
            db.session.commit()
        except IntegrityError:
            db.session.rollback()

        login_user(user)
        flash("Account created. Welcome!", "success")
        return redirect(url_for("main.index"))
    return render_template("auth/register.html", form=form)

@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("Signed out.", "info")
    return redirect(url_for("auth.login"))

@auth_bp.route("/request-reset", methods=["GET", "POST"])
def request_reset():
    form = RequestResetForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.lower()).first()
        if user:
            token = _ts().dumps(user.email)
            reset_url = url_for("auth.reset_with_token", token=token, _external=True)
            
            print(f"""\n==== PASSWORD RESET LINK ===\n{reset_url}\n============================\n""")
            
            return render_template("auth/request_reset.html", form=form, sent=True, reset_url=reset_url)
        
        flash("If this email exists, a reset link will be generated.", "info")
        return render_template("auth/request_reset.html", form=form, sent=False)

    return render_template("auth/request_reset.html", form=form, sent=False)

@auth_bp.route("/reset/<token>", methods=["GET", "POST"])
def reset_with_token(token):
    try:
        email = _ts().loads(token, max_age=3600)
    except SignatureExpired:
        flash("Reset token expired. Please request a new one.", "danger")
        return redirect(url_for("auth.request_reset"))
    except BadSignature:
        flash("Invalid token.", "danger")
        return redirect(url_for("auth.request_reset"))
    user = User.query.filter_by(email=email).first_or_404()
    form = ResetPasswordForm()
    if form.validate_on_submit():
        user.set_password(form.password.data)
        db.session.commit()
        flash("Password has been reset. You can log in.", "success")
        return redirect(url_for("auth.login"))
    return render_template("auth/reset_password.html", form=form)
