from tests.conftest import login, make_client, make_trainer

def test_api_clients_filter(client, app):
    login(client)  # admin
    make_client(app, email="alice@example.com", name="Alice", phone="111")
    make_client(app, email="bob@example.com", name="Bob", phone="222")
    rv = client.get("/api/clients?q=ali")
    assert rv.status_code == 200
    assert b"alice@example.com" in rv.data
    assert b"bob@example.com" not in rv.data

def test_api_trainers_filter(client, app):
    login(client) # admin
    make_trainer(app, email="coach1@example.com", name="Coach One", specialty="HIIT")
    make_trainer(app, email="coach2@example.com", name="Coach Two", specialty="Yoga")
    rv = client.get("/api/trainers?q=yoga")
    assert rv.status_code == 200
    assert b"Yoga" in rv.data
    assert b"HIIT" not in rv.data
