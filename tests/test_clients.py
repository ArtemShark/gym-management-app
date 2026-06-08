from tests.conftest import login, make_trainer,logout
from app.models import Client, User, RoleEnum
from app.extensions import db

def test_trainer_can_create_and_delete_client(client, app):
    _, t = make_trainer(app, email="tcc@example.com", name="Trainer CC", password="Tcc!23")
    login(client, "tcc@example.com", "Tcc!23")

    rv = client.post("/clients/new", data={
        "full_name": "John Doe",
        "email": "john@example.com",
        "phone": "123456789",
        "password": "Passw0rd!",
        "confirm": "Passw0rd!",
    }, follow_redirects=True)
    assert rv.status_code == 200

    rv = client.get("/clients")
    assert b"John Doe" in rv.data and b"john@example.com" in rv.data

    with app.app_context():
        c = Client.query.filter_by(email="john@example.com").first()
        cid = c.id
    rv = client.post(f"/clients/{cid}/delete", follow_redirects=True)
    assert rv.status_code == 200

    rv = client.get("/clients")
    assert b"john@example.com" not in rv.data

def test_deleted_client_user_cannot_login(client, app):
    # Create a client, then delete via admin
    with app.app_context():
        u = User(email="gone@example.com", name="Gone", role=RoleEnum.client)
        u.set_password("Gone!123")
        db.session.add(u)
        db.session.add(Client(full_name="Gone", email="gone@example.com", phone="111"))
        db.session.commit()
        cid = Client.query.filter_by(email="gone@example.com").first().id

    # Login as admin and delete the client
    login(client)  # admin 
    client.post(f"/clients/{cid}/delete", follow_redirects=True)

    logout(client)

    # Now attempt to login as the deleted client
    rv = client.post(
        "/auth/login",
        data={"email": "gone@example.com", "password": "Gone!123"},
        follow_redirects=True,
    )
    assert rv.status_code == 200  # returns login page again

    rv2 = client.get("/clients", follow_redirects=False)
    assert rv2.status_code in (302, 401)  # not logged in

