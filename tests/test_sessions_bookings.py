from datetime import datetime, timedelta

from app.extensions import db
from app.models import Session, Booking
from tests.conftest import make_trainer, login


def test_booking_capacity_one_then_full(client, app):
    _, t = make_trainer(app, email="bk1@example.com", name="BKOne", password="Bk1!23")
    with app.app_context():
        s = Session(
            title="Cap-1",
            starts_at=datetime.utcnow() + timedelta(days=1),
            duration_min=45,
            capacity=1,
            trainer_id=t,  
        )
        db.session.add(s)
        db.session.commit()
        sid = s.id

    # Log in as that trainer and book
    login(client, "bk1@example.com", "Bk1!23")

    # first booking succeeds
    rv = client.post(f"/sessions/{sid}/book", follow_redirects=True)
    assert rv.status_code == 200

    # second booking should hit "full" branch and not create another Booking
    rv = client.post(f"/sessions/{sid}/book", follow_redirects=True)
    assert rv.status_code == 200

    with app.app_context():
        bcount = Booking.query.filter_by(session_id=sid).count()
        assert bcount == 1  


def test_duplicate_booking_same_user(client, app):
    # capacity > 1, but same user booking twice should hit duplicate
    _, t = make_trainer(app, email="dup@example.com", name="DUP", password="Dup!23")

    with app.app_context():
        s = Session(
            title="DupCheck",
            starts_at=datetime.utcnow() + timedelta(days=1),
            duration_min=30,
            capacity=5,
            trainer_id=t, 
        )
        db.session.add(s)
        db.session.commit()
        sid = s.id

    login(client, "dup@example.com", "Dup!23")

    # first booking succeeds
    rv = client.post(f"/sessions/{sid}/book", follow_redirects=True)
    assert rv.status_code == 200

    # duplicate booking by the same user should not increase count
    rv = client.post(f"/sessions/{sid}/book", follow_redirects=True)
    assert rv.status_code == 200

    with app.app_context():
        cnt = Booking.query.filter_by(session_id=sid).count()
        assert cnt == 1


def test_cancel_booking_flow(client, app):
    # create session directly, book, then cancel
    _, t = make_trainer(app, email="cancelbk@example.com", name="CBK", password="Cbk!23")
    with app.app_context():
        s = Session(
            title="CancelFlow",
            starts_at=datetime.utcnow() + timedelta(days=1),
            duration_min=30,
            capacity=3,
            trainer_id=t,  
        )
        db.session.add(s)
        db.session.commit()
        sid = s.id

    login(client, "cancelbk@example.com", "Cbk!23")
    rv = client.post(f"/sessions/{sid}/book", follow_redirects=True)
    assert rv.status_code == 200
    rv = client.post(f"/sessions/{sid}/cancel", follow_redirects=True)
    assert rv.status_code == 200

    with app.app_context():
        assert Booking.query.filter_by(session_id=sid).count() == 0
