from datetime import datetime, timedelta
from app.extensions import db
from app.models import Session
from tests.conftest import login, make_client, make_trainer, future_dt_str

def test_clients_requires_login_redirect(client):
    rv = client.get("/clients", follow_redirects=False)
    assert rv.status_code in (302, 401)

def test_trainers_page_requires_login(client):
    rv = client.get("/trainers", follow_redirects=False)
    assert rv.status_code in (302, 401)

def test_trainers_new_requires_admin(client, app):
    _, c = make_client(app, email="plain@example.com", name="Plain", password="Plain!23")
    login(client, "plain@example.com", "Plain!23")

    rv = client.post("/trainers/new", data={
        "full_name": "Nope",
        "email": "nope@example.com",
        "specialty": "HIIT",
        "password": "Nope!23",
        "confirm": "Nope!23",
    }, follow_redirects=False)
    assert rv.status_code in (302, 401, 403)

def test_trainer_cannot_edit_others_session(client, app):
    (_, tid1) = make_trainer(app, email="own1@x.com", name="OwnOne", password="Own1!23")
    (_, tid2) = make_trainer(app, email="own2@x.com", name="OwnTwo", password="Own2!23")

    with app.app_context():
        s = Session(
            title="Mine",
            starts_at=datetime.utcnow() + timedelta(days=1),
            duration_min=30,
            capacity=5,
            trainer_id=tid1,
        )
        db.session.add(s)
        db.session.commit()
        sid = s.id

    login(client, "own2@x.com", "Own2!23")
    rv = client.post(
        f"/sessions/{sid}/edit",
        data={
            "title": "Hack Edit",
            "starts_at": future_dt_str(days=2),
            "duration_min": "45",
            "capacity": "6",
            "trainer_id": str(tid1),  
        },
        follow_redirects=True,
    )
    assert rv.status_code == 200

    with app.app_context():
        refreshed = Session.query.get(sid)
        assert refreshed is not None
        assert refreshed.title == "Mine"
        assert refreshed.duration_min == 30
        assert refreshed.capacity == 5
        assert refreshed.trainer_id == tid1
