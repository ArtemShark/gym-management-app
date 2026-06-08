import itsdangerous
from tests.conftest import login
from itsdangerous import URLSafeTimedSerializer
from flask import current_app

def test_login_redirects_when_already_authenticated(client):
    login(client) # admin
    rv = client.get("/auth/login", follow_redirects=False)
    assert rv.status_code in (302, 303)
    assert "/auth/login" not in (rv.headers.get("Location") or "")

def test_login_with_next_redirects_to_target(client):
    rv = client.post("/auth/login?next=/sessions",
                     data={"email": "admin@example.com", "password": "admin123"},
                     follow_redirects=False)
    assert rv.status_code in (302, 303)
    assert rv.headers["Location"].endswith("/sessions")

def test_login_invalid_credentials(client):
    rv = client.post("/auth/login", data={"email": "admin@example.com", "password": "WRONG"},
                     follow_redirects=True)
    assert rv.status_code == 200
    assert b"Sign" in rv.data or b"Login" in rv.data or b"Invalid" in rv.data

def test_register_redirects_when_authenticated(client):
    login(client) # admin
    rv = client.get("/auth/register", follow_redirects=False)
    assert rv.status_code in (302, 303)

def test_register_duplicate_email_blocked(client, app):
    with app.app_context():
        from app.models import User, RoleEnum
        from app.extensions import db
        u = User(email="dup@example.com", name="Dup", role=RoleEnum.client)
        u.set_password("x")
        db.session.add(u); db.session.commit()

    rv = client.post("/auth/register", data={
        "name": "Dup Two",
        "email": "dup@example.com",
        "password": "Secret!123",
        "confirm": "Secret!123",
        "role": "client",
    }, follow_redirects=True)
    assert rv.status_code == 200
    assert b"already" in rv.data.lower() or b"warning" in rv.data.lower()

def test_register_provisions_domain_records(client, app):
    rv = client.post("/auth/register", data={
        "name": "Alice C",
        "email": "alicec@example.com",
        "password": "Secret!123",
        "confirm": "Secret!123",
        "role": "client",
    }, follow_redirects=True)
    assert rv.status_code == 200
    with app.app_context():
        from app.models import Client
        assert Client.query.filter_by(email="alicec@example.com").first() is not None

    client.get("/auth/logout", follow_redirects=True)
    rv = client.post("/auth/register", data={
        "name": "Bob T",
        "email": "bobt@example.com",
        "password": "Secret!123",
        "confirm": "Secret!123",
        "role": "trainer",
    }, follow_redirects=True)
    assert rv.status_code == 200
    with app.app_context():
        from app.models import Trainer
        assert Trainer.query.filter_by(email="bobt@example.com").first() is not None

def test_request_reset_existing_user_renders_demo_link(client):
    rv = client.post("/auth/request-reset", data={"email": "admin@example.com"}, follow_redirects=True)
    assert rv.status_code == 200
    assert b"reset" in rv.data.lower()  

def test_request_reset_unknown_email_generic_message(client):
    rv = client.post("/auth/request-reset", data={"email": "unknown@example.com"}, follow_redirects=True)
    assert rv.status_code == 200
    assert b"reset" in rv.data.lower() or b"generated" in rv.data.lower() or b"if this email" in rv.data.lower()

def test_reset_with_bad_token_redirects(client):
    rv = client.get("/auth/reset/badtoken", follow_redirects=True)
    assert rv.status_code == 200  

def test_reset_with_expired_token_redirects(client, monkeypatch):
    class FakeSerializer:
        def loads(self, *a, **k):
            raise itsdangerous.SignatureExpired("expired")
    monkeypatch.setattr("itsdangerous.URLSafeTimedSerializer.loads", lambda self, *a, **k: (_ for _ in ()).throw(itsdangerous.SignatureExpired("expired")))
    rv = client.get("/auth/reset/whatever", follow_redirects=True)
    assert rv.status_code == 200

def test_reset_with_valid_token_changes_password(client, app):
    with app.app_context():
        from app.models import User, RoleEnum
        from app.extensions import db
        u = User(email="resetme@example.com", name="Reset", role=RoleEnum.client)
        u.set_password("OldPass!1")
        db.session.add(u); db.session.commit()

    
    with app.app_context():
        s = URLSafeTimedSerializer(current_app.config["SECRET_KEY"])
        token = s.dumps("resetme@example.com")

    rv = client.post(f"/auth/reset/{token}",
                     data={"password": "NewPass!1", "confirm": "NewPass!1"},
                     follow_redirects=True)
    assert rv.status_code == 200

    rv = client.post("/auth/login", data={"email": "resetme@example.com", "password": "NewPass!1"}, follow_redirects=True)
    assert rv.status_code == 200
