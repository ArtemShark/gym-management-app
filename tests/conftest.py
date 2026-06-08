import os, sys, tempfile, pytest
from datetime import datetime, timedelta

# Ensure project root on import path
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from app import create_app
from app.extensions import db as _db
from app.models import User, RoleEnum, Client, Trainer


@pytest.fixture(scope="session")
def app():
    db_fd, db_path = tempfile.mkstemp()
    try:
        app = create_app()
        app.config.update(
            TESTING=True,
            WTF_CSRF_ENABLED=False,
            SQLALCHEMY_DATABASE_URI=f"sqlite:///{db_path}",
            SERVER_NAME="localhost",
            SECRET_KEY="test-secret",
        )
        with app.app_context():
            _db.drop_all()
            _db.create_all()
            if not User.query.filter_by(email="admin@example.com").first():
                admin = User(email="admin@example.com", name="Admin", role=RoleEnum.admin)
                admin.set_password("admin123")
                _db.session.add(admin)
                _db.session.commit()
        yield app
    finally:
        os.close(db_fd)
        os.unlink(db_path)

@pytest.fixture
def client(app):
    return app.test_client()

@pytest.fixture
def runner(app):
    return app.test_cli_runner()


def login(client, email="admin@example.com", password="admin123"):
    return client.post("/auth/login", data={"email": email, "password": password}, follow_redirects=True)

def logout(client):
    return client.get("/auth/logout", follow_redirects=True)

def future_dt_str(days=1, hours=0, minutes=0):
    dt = datetime.utcnow() + timedelta(days=days, hours=hours, minutes=minutes)
    return dt.strftime("%Y-%m-%d %H:%M")

def make_client(app, email="client@example.com", name="Client", password="Client!23", phone="123"):
    
    with app.app_context():
        u = User.query.filter_by(email=email).first()
        if not u:
            u = User(email=email, name=name, role=RoleEnum.client)
            u.set_password(password)
            _db.session.add(u)
        else:
            u.role = RoleEnum.client
            u.name = name
            u.set_password(password)

        c = Client.query.filter_by(email=email).first()
        if not c:
            c = Client(full_name=name, email=email, phone=phone)
            _db.session.add(c)
        else:
            c.full_name = name
            c.phone = phone

        _db.session.commit()
        return u.id, c.id

def make_trainer(app, email="trainer@example.com", name="Trainer", password="Trainer!23", specialty="Strength"):
    
    with app.app_context():
        u = User.query.filter_by(email=email).first()
        if not u:
            u = User(email=email, name=name, role=RoleEnum.trainer)
            u.set_password(password)
            _db.session.add(u)
        else:
            u.role = RoleEnum.trainer
            u.name = name
            u.set_password(password)

        t = Trainer.query.filter_by(email=email).first()
        if not t:
            t = Trainer(full_name=name, email=email, specialty=specialty)
            _db.session.add(t)
        else:
            t.full_name = name
            t.specialty = specialty

        _db.session.commit()
        return u.id, t.id
