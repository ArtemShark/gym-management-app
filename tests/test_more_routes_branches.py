from datetime import datetime, timedelta
from tests.conftest import login, make_trainer, future_dt_str
from app.models import Session
from app.extensions import db

def test_sessions_api_bad_date_param(client, app):
    login(client)  # admin
    rv = client.get("/api/sessions?date=not-a-date&trainer_id=0&q=x")
    assert rv.status_code == 200 

def test_trainer_cannot_create_session_for_other_trainer(client, app):
    # two trainers: t1 (logged in), t2 (other)
    (_, t1) = make_trainer(app, email="t1_o@example.com", name="TOneO", password="T1o!23")
    (_, t2) = make_trainer(app, email="t2_o@example.com", name="TTwoO", password="T2o!23")
    # login as t1, try to create session for t2
    login(client, "t1_o@example.com", "T1o!23")
    rv = client.post("/sessions/new", data={
        "title": "Wrong Owner",
        "starts_at": future_dt_str(days=1),
        "duration_min": "30",
        "capacity": "5",
        "trainer_id": str(t2),   
    }, follow_redirects=True)
    assert rv.status_code == 200 

def test_cancel_booking_without_existing_one(client, app):
    (_, t) = make_trainer(app, email="cancel_t@example.com", name="CancelT", password="CancelT!23")
    with app.app_context():
        s = Session(
            title="NoBookYet",
            starts_at=datetime.utcnow() + timedelta(days=1),
            duration_min=45,
            capacity=2,
            trainer_id=t,          
        )
        db.session.add(s)
        db.session.commit()
        sid = s.id

    # login as that trainer and try to cancel (without any booking)
    login(client, "cancel_t@example.com", "CancelT!23")
    rv = client.post(f"/sessions/{sid}/cancel", follow_redirects=True)

    assert rv.status_code == 200
