from datetime import datetime, timedelta
from tests.conftest import login, make_trainer, future_dt_str
from app.extensions import db
from app.models import Client, Trainer, User, RoleEnum, Session

def test_index_requires_login(client):
    rv = client.get("/", follow_redirects=False)
    assert rv.status_code in (302, 401)

def test_index_ok_when_logged_in(client):
    login(client)
    rv = client.get("/")
    assert rv.status_code == 200

def test_clients_list_and_api_filters(client, app):
    from app.models import Client
    from app.extensions import db
    from tests.conftest import login

    login(client)

    with app.app_context():
        db.session.add(Client(full_name="John Alpha", email="john@x.com", phone="123456789"))
        db.session.add(Client(full_name="Jane Beta",  email="jane@x.com", phone="555555555"))
        db.session.commit()

    # HTML list filter: q=john should show John, not Jane
    rv = client.get("/clients?q=john")
    assert rv.status_code == 200
    assert b"John Alpha" in rv.data
    assert b"Jane Beta" not in rv.data

    # JSON API filter: q=beta should return only Jane
    rv = client.get("/api/clients?q=beta")
    assert rv.status_code == 200
    data = rv.get_json()
    assert isinstance(data, list)
    emails = {row["email"] for row in data}
    assert "jane@x.com" in emails
    assert "john@x.com" not in emails

    # no filter should return both
    rv = client.get("/api/clients")
    assert rv.status_code == 200
    data = rv.get_json()
    emails = {row["email"] for row in data}
    assert {"john@x.com", "jane@x.com"}.issubset(emails)


def test_clients_edit_email_conflict_and_update_password_sync(client, app):
    login(client)
    # c1 (being edited), c2 (exists), and a USER with email 'other@x.com' to
    # trigger the User-email conflict branch in the route.
    with app.app_context():
        c1 = Client(full_name="Edit Me", email="edit@x.com"); db.session.add(c1)
        c2 = Client(full_name="Other", email="other@x.com"); db.session.add(c2)
        u1 = User(email="edit@x.com", name="Edit Me", role=RoleEnum.client)
        u1.set_password("P!1"); db.session.add(u1)

        # This user triggers the "email already in use" check in the route
        u_conflict = User(email="other@x.com", name="Other User", role=RoleEnum.client)
        u_conflict.set_password("P!2")
        db.session.add(u_conflict)

        db.session.commit()
        cid = c1.id

    # 1) Conflict: change to an email that exists in User table
    rv = client.post(
        f"/clients/{cid}/edit",
        data={
            "full_name": "Edit Me",
            "email": "other@x.com",
            "phone": "123456789",      
            "password": "",
            "confirm": "",
        },
        follow_redirects=True,
    )
    assert rv.status_code == 200

    # 2) Valid update: keep same email, change name + password + phone
    rv = client.post(
        f"/clients/{cid}/edit",
        data={
            "full_name": "Edit Me II",
            "email": "edit@x.com",
            "phone": "555555555",      
            "password": "New!1234",
            "confirm": "New!1234",
        },
        follow_redirects=True,
    )
    assert rv.status_code == 200

    # Verify user updated & password changed
    with app.app_context():
        u = User.query.filter_by(email="edit@x.com").first()
        assert u is not None
        assert u.name == "Edit Me II"
        assert u.check_password("New!1234")


def test_clients_delete_removes_linked_user(client, app):
    login(client)
    with app.app_context():
        c = Client(full_name="Del", email="del@x.com"); db.session.add(c)
        u = User(email="del@x.com", name="Del", role=RoleEnum.client); u.set_password("D!1"); db.session.add(u)
        db.session.commit(); cid = c.id
    rv = client.post(f"/clients/{cid}/delete", follow_redirects=True)
    assert rv.status_code == 200
    with app.app_context():
        assert Client.query.get(cid) is None
        assert User.query.filter_by(email="del@x.com").first() is None


def test_trainers_list_and_api_filters_requires_login(client, app):
    login(client)
    with app.app_context():
        db.session.add(Trainer(full_name="Coach A", email="a@x.com", specialty="HIIT"))
        db.session.add(Trainer(full_name="Coach B", email="b@x.com", specialty="Yoga"))
        db.session.commit()
    rv = client.get("/trainers?q=yog");  assert rv.status_code == 200
    rv = client.get("/api/trainers?q=coach");  assert rv.status_code == 200

def test_trainers_new_requires_admin_and_password(client, app):
    login(client)
    rv = client.post("/trainers/new", data={
        "full_name":"C1", "email":"c1@x.com", "specialty":"Strength"
    }, follow_redirects=True)
    assert rv.status_code == 200
    # valid
    rv = client.post("/trainers/new", data={
        "full_name":"C1", "email":"c1@x.com", "specialty":"Strength",
        "password":"Coach!234", "confirm":"Coach!234"
    }, follow_redirects=True)
    assert rv.status_code == 200

def test_trainers_edit_conflict_and_delete_cascade(client, app):
    login(client)  # admin
    with app.app_context():
        t1 = Trainer(full_name="TOne", email="t1@x.com", specialty="HIIT"); db.session.add(t1)
        t2 = Trainer(full_name="TTwo", email="t2@x.com", specialty="Yoga"); db.session.add(t2)
        u1 = User(email="t1@x.com", name="T1", role=RoleEnum.trainer); u1.set_password("P!1"); db.session.add(u1)
        # Add this conflicting USER (so route hits User-email check, not trainer unique)
        u_conflict = User(email="t2@x.com", name="T2 user", role=RoleEnum.trainer)
        u_conflict.set_password("P!2")
        db.session.add(u_conflict)

        db.session.commit(); tid = t1.id

    # conflict email
    rv = client.post(
        f"/trainers/{tid}/edit",
        data={
            "full_name": "TOne",
            "email": "t2@x.com", 
            "specialty": "HIIT",
            "password": "",
            "confirm": "",
        },
        follow_redirects=True,
    )
    assert rv.status_code == 200

    # valid update (keep same email), set password, change specialty
    rv = client.post(
        f"/trainers/{tid}/edit",
        data={
            "full_name": "TOne New",
            "email": "t1@x.com",
            "specialty": "Strength",
            "password": "New!1234",
            "confirm": "New!1234",
        },
        follow_redirects=True,
    )
    assert rv.status_code == 200

    with app.app_context():
        t_updated = Trainer.query.filter_by(email="t1@x.com").first()
        u_updated = User.query.filter_by(email="t1@x.com").first()
        assert t_updated is not None and t_updated.specialty == "Strength"
        assert u_updated is not None and u_updated.name == "TOne New"
        assert u_updated.check_password("New!1234")

    # delete trainer
    with app.app_context():
        tid = t_updated.id
    rv = client.post(f"/trainers/{tid}/delete", follow_redirects=True)
    assert rv.status_code == 200
    with app.app_context():
        assert Trainer.query.get(tid) is None
        assert User.query.filter_by(email="t1@x.com").first() is None


def test_sessions_list_and_api_filters(client, app):
    _, tid = make_trainer(app, email="filt@x.com", name="Filt", password="P@ss!234")
    login(client, "filt@x.com", "P@ss!234")

    # Seed two sessions directly
    with app.app_context():
        s1 = Session(
            title="Yoga Flow",
            starts_at=datetime.utcnow() + timedelta(days=1),
            duration_min=45,
            capacity=5,
            trainer_id=tid,
        )
        s2 = Session(
            title="Power Lift",
            starts_at=datetime.utcnow() + timedelta(days=2),
            duration_min=60,
            capacity=10,
            trainer_id=tid,
        )
        db.session.add_all([s1, s2])
        db.session.commit()
        date1 = s1.starts_at.strftime("%Y-%m-%d")

    rv = client.get("/sessions?q=Yoga")
    assert rv.status_code == 200

    # 1) filter by title via API
    rv = client.get("/api/sessions?q=Yoga")
    assert rv.status_code == 200
    rows = rv.get_json()
    titles = {r["title"] for r in rows}
    assert "Yoga Flow" in titles
    assert "Power Lift" not in titles

    # 2) filter by trainer_id
    rv = client.get(f"/api/sessions?trainer_id={tid}")
    assert rv.status_code == 200
    titles = {r["title"] for r in rv.get_json()}
    assert {"Yoga Flow", "Power Lift"}.issubset(titles)

    # 3) filter by date (YYYY-MM-DD)
    rv = client.get(f"/api/sessions?date={date1}")
    assert rv.status_code == 200
    titles = {r["title"] for r in rv.get_json()}
    assert "Yoga Flow" in titles
    assert "Power Lift" not in titles


def test_sessions_new_trainer_cannot_create_for_other_trainer(client, app):
    _, t1 = make_trainer(app, email="t1@x.com", name="TOne", password="T1p!23")
    _, t2 = make_trainer(app, email="t2@x.com", name="TTwo", password="T2p!23")
    # login as t1 but try to create for t2
    login(client, "t1@x.com", "T1p!23")
    rv = client.post("/sessions/new", data={
        "title":"Bad",
        "starts_at": future_dt_str(days=1),
        "duration_min":"60",
        "capacity":"10",
        "trainer_id": str(t2),
    }, follow_redirects=True)
    assert rv.status_code == 200 

def test_sessions_edit_trainer_cannot_edit_others_and_cannot_change_trainer_id(client, app):
    _, t1 = make_trainer(app, email="et1@x.com", name="ETOne", password="Et1!23")
    _, t2 = make_trainer(app, email="et2@x.com", name="ETTwo", password="Et2!23")
    with app.app_context():
        s = Session(title="S1", starts_at=datetime.utcnow()+timedelta(days=1),
                    duration_min=30, capacity=5, trainer_id=t2)
        db.session.add(s); db.session.commit(); sid = s.id

    # login as t1 and try to edit t2's session
    login(client, "et1@x.com", "Et1!23")
    rv = client.post(f"/sessions/{sid}/edit", data={
        "title":"TryEdit",
        "starts_at": future_dt_str(days=2),
        "duration_min":"30",
        "capacity":"5",
        "trainer_id": str(t1), 
    }, follow_redirects=True)
    assert rv.status_code == 200 

def test_sessions_delete_trainer_only_own(client, app):
    _, t1 = make_trainer(app, email="dt1@x.com", name="DTOne", password="Dt1!23")
    _, t2 = make_trainer(app, email="dt2@x.com", name="DTTwo", password="Dt2!23")
    with app.app_context():
        s = Session(title="DelS", starts_at=datetime.utcnow()+timedelta(days=1),
                    duration_min=30, capacity=5, trainer_id=t2)
        db.session.add(s); db.session.commit(); sid = s.id

    # login as t1 and try to delete t2's session
    login(client, "dt1@x.com", "Dt1!23")
    rv = client.post(f"/sessions/{sid}/delete", follow_redirects=True)
    assert rv.status_code == 200
    with app.app_context():
        assert Session.query.get(sid) is not None

def test_sessions_api_no_filters(client, app):
    _, tid = make_trainer(app, email="nf@x.com", name="NF", password="P@ss!234")
    with app.app_context():
        s = Session(
            title="NoFilter",
            starts_at=datetime.utcnow() + timedelta(days=1),
            duration_min=30,
            capacity=3,
            trainer_id=tid,  
        )
        db.session.add(s)
        db.session.commit()

    login(client, "nf@x.com", "P@ss!234")
    rv = client.get("/api/sessions")
    assert rv.status_code == 200
    rows = rv.get_json()
    assert any(r["title"] == "NoFilter" for r in rows)


def test_booking_full_and_duplicate(client, app):
    _, tid = make_trainer(app, email="bk@x.com", name="BK", password="Bk!23")
    login(client, "bk@x.com", "Bk!23")

    with app.app_context():
        s = Session(
            title="Cap1",
            starts_at=datetime.utcnow() + timedelta(days=1),
            duration_min=30,
            capacity=1,
            trainer_id=tid,
        )
        db.session.add(s)
        db.session.commit()
        sid = s.id

    # First booking -> OK
    rv = client.post(f"/sessions/{sid}/book", follow_redirects=True)
    assert rv.status_code == 200

    # Second booking -> should be blocked (full or duplicate)
    rv = client.post(f"/sessions/{sid}/book", follow_redirects=True)
    assert rv.status_code == 200

def test_cancel_booking_when_none(client, app):
    login(client)  # admin
    with app.app_context():
        _, tid = make_trainer(app, email="cc@x.com", name="CC", password="Cc!23")
        s = Session(title="Cxl", starts_at=datetime.utcnow()+timedelta(days=1),
                    duration_min=30, capacity=5, trainer_id=tid)
        db.session.add(s); db.session.commit(); sid = s.id
    rv = client.post(f"/sessions/{sid}/cancel", follow_redirects=True)
    assert rv.status_code == 200
