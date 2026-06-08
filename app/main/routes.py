from flask import Blueprint, render_template, request, jsonify, redirect, url_for, flash
from flask_login import login_required, current_user
from ..extensions import db
from ..models import Client, Trainer, RoleEnum, Session, Booking, User
from ..forms import ClientForm, TrainerForm, SessionForm, ProfileForm
from ..utils import roles_required
from datetime import datetime
from sqlalchemy import func

main_bp = Blueprint("main", __name__)

@main_bp.route("/")
@login_required
def index():
    return render_template("main/index.html")

# CLIENTS 
@main_bp.route("/clients")
@login_required
@roles_required("trainer","admin")
def clients_list():
    q = request.args.get("q", "").strip().lower()
    query = Client.query
    if q:
        query = query.filter(
            (Client.full_name.ilike(f"%{q}%")) |
            (Client.email.ilike(f"%{q}%")) |
            (Client.phone.ilike(f"%{q}%"))
        )
    clients = query.order_by(Client.created_at.desc()).all()
    return render_template("main/clients/list.html", clients=clients, q=q)

@main_bp.route("/api/clients")
@login_required
@roles_required("trainer","admin")
def clients_api():
    q = request.args.get("q", "").strip().lower()
    query = Client.query
    if q:
        query = query.filter(
            (Client.full_name.ilike(f"%{q}%")) |
            (Client.email.ilike(f"%{q}%")) |
            (Client.phone.ilike(f"%{q}%"))
        )
    clients = query.order_by(Client.created_at.desc()).all()
    return jsonify([{
        "id": c.id, "full_name": c.full_name, "email": c.email, "phone": c.phone or ""
    } for c in clients])


@main_bp.route("/clients/new", methods=["GET","POST"])
@login_required
@roles_required("trainer","admin")
def clients_new():
    form = ClientForm()
    if form.validate_on_submit():
        email = form.email.data.lower()
        if Client.query.filter_by(email=email).first():
            flash("Client email already exists.", "warning")
            return render_template("main/clients/edit.html", form=form, is_new=True)
        if not form.password.data:
            flash("Password is required to create a login for this client.", "danger")
            return render_template("main/clients/edit.html", form=form, is_new=True)
        c = Client(full_name=form.full_name.data.strip(),
                   email=email,
                   phone=form.phone.data.strip() if form.phone.data else None)
        db.session.add(c)
        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            existing_user.role = RoleEnum.client
            existing_user.name = form.full_name.data.strip()
            existing_user.set_password(form.password.data)
        else:
            u = User(email=email, name=form.full_name.data.strip(), role=RoleEnum.client)
            u.set_password(form.password.data)
            db.session.add(u)
        db.session.commit()
        flash("Client created and login ready.", "success")
        return redirect(url_for("main.clients_list"))
    return render_template("main/clients/edit.html", form=form, is_new=True)


@main_bp.route("/clients/<int:client_id>/edit", methods=["GET", "POST"])
@login_required
@roles_required("trainer", "admin")
def clients_edit(client_id):
    c = Client.query.get_or_404(client_id)
    form = ClientForm(obj=c)

    if form.validate_on_submit():
        old_email = c.email
        new_name = (form.full_name.data or "").strip()
        new_email = (form.email.data or "").strip().lower()
        new_phone = (form.phone.data or "").strip() if form.phone.data else None

        if new_email != old_email:
            if User.query.filter_by(email=new_email).first():
                flash("Email already in use by another account.", "danger")
                return render_template("main/clients/edit.html", form=form, is_new=False)

            if Client.query.filter(Client.email == new_email, Client.id != c.id).first():
                flash("Another client is already using that email.", "danger")
                return render_template("main/clients/edit.html", form=form, is_new=False)

        c.full_name = new_name
        c.email = new_email
        c.phone = new_phone

        with db.session.no_autoflush:
            u = User.query.filter_by(email=old_email).first()
            if not u:
                u = User.query.filter_by(email=new_email).first()

        if u:
            u.email = new_email
            u.name = new_name
            u.role = RoleEnum.client
            if form.password.data:
                u.set_password(form.password.data)

        db.session.commit()
        flash("Client updated.", "success")
        return redirect(url_for("main.clients_list"))

    return render_template("main/clients/edit.html", form=form, is_new=False)


@main_bp.route("/clients/<int:client_id>/delete", methods=["POST"])
@login_required
@roles_required("trainer","admin")
def clients_delete(client_id):
    c = Client.query.get_or_404(client_id)
    u = User.query.filter_by(email=c.email).first()
    if u:
        db.session.delete(u)
    db.session.delete(c)
    db.session.commit()
    flash("Client deleted.", "success")
    return redirect(url_for("main.clients_list"))


# TRAINERS
@main_bp.route("/trainers")
@login_required
def trainers_list():
    q = request.args.get("q", "").strip().lower()
    query = Trainer.query
    if q:
        query = query.filter(
            (Trainer.full_name.ilike(f"%{q}%")) |
            (Trainer.email.ilike(f"%{q}%")) |
            (Trainer.specialty.ilike(f"%{q}%"))
        )
    trainers = query.order_by(Trainer.created_at.desc()).all()
    return render_template("main/trainers/list.html", trainers=trainers, q=q)

@main_bp.route("/api/trainers")
@login_required
def trainers_api():
    q = request.args.get("q", "").strip().lower()
    query = Trainer.query
    if q:
        query = query.filter(
            (Trainer.full_name.ilike(f"%{q}%")) |
            (Trainer.email.ilike(f"%{q}%")) |
            (Trainer.specialty.ilike(f"%{q}%"))
        )
    trainers = query.order_by(Trainer.created_at.desc()).all()
    return jsonify([{
        "id": t.id, "full_name": t.full_name, "email": t.email, "specialty": t.specialty or ""
    } for t in trainers])


@main_bp.route("/trainers/new", methods=["GET","POST"])
@login_required
@roles_required("admin")
def trainers_new():
    form = TrainerForm()
    if form.validate_on_submit():
        email = form.email.data.lower()
        if Trainer.query.filter_by(email=email).first():
            flash("Trainer email already exists.", "warning")
            return render_template("main/trainers/edit.html", form=form, is_new=True)
        if not form.password.data:
            flash("Password is required to create a login for this trainer.", "danger")
            return render_template("main/trainers/edit.html", form=form, is_new=True)
        t = Trainer(full_name=form.full_name.data.strip(),
                    email=email,
                    specialty=form.specialty.data.strip() if form.specialty.data else None)
        db.session.add(t)
        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            existing_user.role = RoleEnum.trainer
            existing_user.name = form.full_name.data.strip()
            existing_user.set_password(form.password.data)
        else:
            u = User(email=email, name=form.full_name.data.strip(), role=RoleEnum.trainer)
            u.set_password(form.password.data)
            db.session.add(u)
        db.session.commit()
        flash("Trainer created and login ready.", "success")
        return redirect(url_for("main.trainers_list"))
    return render_template("main/trainers/edit.html", form=form, is_new=True)


@main_bp.route("/trainers/<int:trainer_id>/edit", methods=["GET","POST"])
@login_required
@roles_required("admin")
def trainers_edit(trainer_id):
    t = Trainer.query.get_or_404(trainer_id)
    form = TrainerForm(obj=t)
    if form.validate_on_submit():
        new_email = form.email.data.lower()
        if new_email != t.email and User.query.filter_by(email=new_email).first():
            flash("Email already in use by another account.", "danger")
            return render_template("main/trainers/edit.html", form=form, is_new=False)
        t.full_name = form.full_name.data.strip()
        t.email = new_email
        t.specialty = form.specialty.data.strip() if form.specialty.data else None
        u = User.query.filter_by(email=t.email).first()
        if not u:
            u = User.query.filter_by(email=request.form.get("original_email", t.email)).first()
        if u:
            u.email = new_email
            u.name = t.full_name
            u.role = RoleEnum.trainer
            if form.password.data:
                u.set_password(form.password.data)
        db.session.commit()
        flash("Trainer updated.", "success")
        return redirect(url_for("main.trainers_list"))
    return render_template("main/trainers/edit.html", form=form, is_new=False)


@main_bp.route("/trainers/<int:trainer_id>/delete", methods=["POST"])
@login_required
@roles_required("admin")
def trainers_delete(trainer_id):
    t = Trainer.query.get_or_404(trainer_id)
    for s in list(t.sessions):
        for b in list(s.bookings):
            db.session.delete(b)
        db.session.delete(s)
    u = User.query.filter_by(email=t.email).first()
    if u:
        db.session.delete(u)
    db.session.delete(t)
    db.session.commit()
    flash("Trainer deleted.", "success")
    return redirect(url_for("main.trainers_list"))


# SESSIONS
@main_bp.route("/sessions")
@login_required
def sessions_list():
    # Filters: q (title)
    q = (request.args.get("q") or "").strip()
    trainer_id = request.args.get("trainer_id", type=int)
    date_str = (request.args.get("date") or "").strip()

    query = Session.query
    if q:
        query = query.filter(Session.title.ilike(f"%{q}%"))
    if trainer_id:
        query = query.filter(Session.trainer_id == trainer_id)
    if date_str:
        try:
            date = datetime.strptime(date_str, "%Y-%m-%d").date()
            query = query.filter(func.date(Session.starts_at) == date)
        except ValueError:
            pass
    sessions = query.order_by(Session.starts_at.asc()).all()
    trainers = Trainer.query.order_by(Trainer.full_name.asc()).all()

    my_trainer_id = None
    if current_user.role == RoleEnum.trainer:
        me = Trainer.query.filter(Trainer.email.ilike(current_user.email)).first()
        if me:
            my_trainer_id = me.id

    return render_template(
        "main/sessions/list.html",
        sessions=sessions,
        trainers=trainers,
        q=q,
        trainer_id=trainer_id or 0,
        date_str=date_str,
        my_trainer_id=my_trainer_id,
    )

@main_bp.route("/api/sessions")
@login_required
def sessions_api():
    q = (request.args.get("q") or "").strip()
    trainer_id = request.args.get("trainer_id", type=int)
    date_str = (request.args.get("date") or "").strip()

    query = Session.query
    if q:
        query = query.filter(Session.title.ilike(f"%{q}%"))
    if trainer_id:
        query = query.filter(Session.trainer_id == trainer_id)
    if date_str:
        try:
            date = datetime.strptime(date_str, "%Y-%m-%d").date()
            query = query.filter(func.date(Session.starts_at) == date)
        except ValueError:
            pass
    sessions = query.order_by(Session.starts_at.asc()).all()

    return jsonify([{
        "id": s.id,
        "title": s.title,
        "starts_at": s.starts_at.strftime("%Y-%m-%d %H:%M"),
        "duration_min": s.duration_min,
        "capacity": s.capacity,
        "trainer": s.trainer.full_name,
        "trainer_id": s.trainer_id,
        "spots_left": max(0, s.capacity - len(s.bookings))
    } for s in sessions])

@main_bp.route("/sessions/new", methods=["GET","POST"])
@login_required
@roles_required("trainer","admin")
def sessions_new():
    form = SessionForm()
    form.trainer_id.choices = [(t.id, t.full_name) for t in Trainer.query.order_by(Trainer.full_name.asc()).all()]
    if current_user.role == RoleEnum.trainer:
        me = Trainer.query.filter(Trainer.email.ilike(current_user.email)).first()
        if me:
            form.trainer_id.data = me.id
    if form.validate_on_submit():
        starts_at = form.starts_at.data
        s = Session(
            title=form.title.data.strip(),
            starts_at=starts_at,
            duration_min=int(form.duration_min.data),
            capacity=int(form.capacity.data),
            trainer_id=form.trainer_id.data
        )
        if current_user.role == RoleEnum.trainer:
            me = Trainer.query.filter(Trainer.email.ilike(current_user.email)).first()
            if not me or s.trainer_id != me.id:
                flash("Trainers can only create sessions for themselves.", "danger")
                return render_template("main/sessions/edit.html", form=form, is_new=True)
        db.session.add(s)
        db.session.commit()
        flash("Session created", "success")
        return redirect(url_for("main.sessions_list"))
    return render_template("main/sessions/edit.html", form=form, is_new=True)

@main_bp.route("/sessions/<int:session_id>/edit", methods=["GET","POST"])
@login_required
@roles_required("trainer","admin")
def sessions_edit(session_id):
    s = Session.query.get_or_404(session_id)
    form = SessionForm(obj=s)
    form.trainer_id.choices = [(t.id, t.full_name) for t in Trainer.query.order_by(Trainer.full_name.asc()).all()]
    if form.validate_on_submit():
        starts_at = form.starts_at.data
        if current_user.role == RoleEnum.trainer:
            me = Trainer.query.filter(Trainer.email.ilike(current_user.email)).first()
            if not me or s.trainer_id != me.id or form.trainer_id.data != me.id:
                flash("Trainers can only edit their own sessions.", "danger")
                return render_template("main/sessions/edit.html", form=form, is_new=False)
        s.title = form.title.data.strip()
        s.starts_at = starts_at
        s.duration_min = int(form.duration_min.data)
        s.capacity = int(form.capacity.data)
        s.trainer_id = form.trainer_id.data
        db.session.commit()
        flash("Session updated", "success")
        return redirect(url_for("main.sessions_list"))
    return render_template("main/sessions/edit.html", form=form, is_new=False)

@main_bp.route("/sessions/<int:session_id>/delete", methods=["POST"])
@login_required
@roles_required("trainer","admin")
def sessions_delete(session_id):
    s = Session.query.get_or_404(session_id)
    if current_user.role == RoleEnum.trainer:
        me = Trainer.query.filter(Trainer.email.ilike(current_user.email)).first()
        if not me or s.trainer_id != me.id:
            flash("Trainers can only delete their own sessions.", "danger")
            return redirect(url_for("main.sessions_list"))
    db.session.delete(s)
    db.session.commit()
    flash("Session deleted", "success")
    return redirect(url_for("main.sessions_list"))

# BOOKINGS
@main_bp.route("/sessions/<int:session_id>/book", methods=["POST"])
@login_required
def book_session(session_id):
    s = Session.query.get_or_404(session_id)
    if len(s.bookings) >= s.capacity:
        flash("Session is full.", "warning")
        return redirect(url_for("main.sessions_list"))
    existing = Booking.query.filter_by(user_id=current_user.id, session_id=s.id).first()
    if existing:
        flash("You already booked this session.", "info")
        return redirect(url_for("main.sessions_list"))
    b = Booking(user_id=current_user.id, session_id=s.id)
    db.session.add(b)
    db.session.commit()
    flash("Booked!", "success")
    return redirect(url_for("main.sessions_list"))

@main_bp.route("/sessions/<int:session_id>/cancel", methods=["POST"])
@login_required
def cancel_booking(session_id):
    s = Session.query.get_or_404(session_id)
    existing = Booking.query.filter_by(user_id=current_user.id, session_id=s.id).first()
    if not existing:
        flash("No booking found to cancel.", "info")
        return redirect(url_for("main.sessions_list"))
    db.session.delete(existing)
    db.session.commit()
    flash("Booking canceled.", "success")
    return redirect(url_for("main.sessions_list"))

@main_bp.route("/my/bookings")
@login_required
def my_bookings():
    my = Booking.query.filter_by(user_id=current_user.id).all()
    return render_template("main/bookings/my.html", bookings=my)

# PROFILE
@main_bp.route("/me", methods=["GET", "POST"])
@login_required
def profile():
    from ..models import User as _User
    u = _User.query.get_or_404(current_user.id)
    form = ProfileForm(obj=u)
    if request.method == "POST":
        form.email.data = u.email
    if form.validate_on_submit():
        u.name = form.name.data.strip()
        # keep email readonly in UI, but still set to the same value to pass validation
        u.email = u.email
        if form.password.data:
            u.set_password(form.password.data)
        if current_user.role == RoleEnum.trainer:
            tr = Trainer.query.filter(Trainer.email.ilike(current_user.email)).first()
            if tr:
                tr.specialty = form.specialty.data.strip() if form.specialty.data else None
        if current_user.role == RoleEnum.client:
            cl = Client.query.filter(Client.email.ilike(current_user.email)).first()
            if cl:
                cl.phone = form.phone.data.strip() if form.phone.data else None
        db.session.commit()
        flash("Profile updated.", "success")
        return redirect(url_for("main.profile"))
    form.email.data = u.email
    if current_user.role == RoleEnum.trainer:
        tr = Trainer.query.filter(Trainer.email.ilike(current_user.email)).first()
        if tr:
            form.specialty.data = tr.specialty or ""
    if current_user.role == RoleEnum.client:
        cl = Client.query.filter(Client.email.ilike(current_user.email)).first()
        if cl:
            form.phone.data = cl.phone or ""
    return render_template("main/profile.html", form=form)
