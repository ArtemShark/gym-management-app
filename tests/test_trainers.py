from tests.conftest import login
from app.models import Trainer, User, RoleEnum
from app.extensions import db

def test_admin_creates_trainer_with_password(client):
    login(client)  # admin
    rv = client.post("/trainers/new", data={
        "full_name": "Coach One",
        "email": "coach1@example.com",
        "specialty": "Strength",
        "password": "Coach!234",
        "confirm": "Coach!234",
    }, follow_redirects=True)
    assert rv.status_code == 200

    rv = client.get("/trainers")
    assert rv.status_code == 200
    assert b"Coach One" in rv.data

def test_delete_trainer_cascades_user(client, app):
    login(client)  # admin
    with app.app_context():
        t = Trainer(full_name="Coach Del", email="coachdel@example.com", specialty="HIIT")
        db.session.add(t)
        u = User(email="coachdel@example.com", name="Coach Del", role=RoleEnum.trainer)
        u.set_password("Del!234")
        db.session.add(u)
        db.session.commit()
        tid = t.id

    rv = client.post(f"/trainers/{tid}/delete", follow_redirects=True)
    assert rv.status_code == 200

    with app.app_context():
        assert Trainer.query.get(tid) is None
        assert User.query.filter_by(email="coachdel@example.com").first() is None
