from flask import Blueprint, render_template
from flask_login import login_required
from ..utils import roles_required
from ..models import User

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")

@admin_bp.route("/")
@login_required
@roles_required("admin")
def dashboard():
    users = User.query.order_by(User.created_at.desc()).all()
    return render_template("admin/dashboard.html", users=users)
