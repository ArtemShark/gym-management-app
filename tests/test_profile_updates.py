from tests.conftest import login, make_trainer, make_client
from app.models import Trainer, Client
from app.extensions import db

def test_trainer_can_update_specialty(client, app):
    _, t = make_trainer(app, email="prof_t@example.com", name="Prof T", password="ProfT!23", specialty="Strength")
    login(client, "prof_t@example.com", "ProfT!23")

    rv = client.get("/me")
    assert rv.status_code == 200

    rv = client.post("/me", data={"specialty": "Mobility"}, follow_redirects=True)
    assert rv.status_code == 200

    with app.app_context():
        t2 = Trainer.query.filter_by(email="prof_t@example.com").first()
        assert t2.specialty == "Mobility"

def test_client_can_update_phone(client, app):
    _, c = make_client(app, email="prof_c@example.com", name="Prof C", password="ProfC!23", phone="111")
    login(client, "prof_c@example.com", "ProfC!23")

    rv = client.get("/me")
    assert rv.status_code == 200

    rv = client.post("/me", data={"phone": "222333444"}, follow_redirects=True)
    assert rv.status_code == 200

    with app.app_context():
        c2 = Client.query.filter_by(email="prof_c@example.com").first()
        assert c2.phone == "222333444"
