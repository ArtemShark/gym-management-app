import types
import pytest
from werkzeug.datastructures import MultiDict
from werkzeug.exceptions import Forbidden

@pytest.fixture
def minimal_app_ctx():
    from flask import Flask
    app = Flask(__name__)
    app.config["SECRET_KEY"] = "test-secret"       
    app.config["WTF_CSRF_ENABLED"] = False
    app.config["WTF_I18N_ENABLED"] = False
    with app.app_context():
        yield

# User password hashing

def test_user_password_hashing_roundtrip_true():
    from app.models import User
    u = User(email="u1@example.com")
    u.set_password("Strong!123")
    assert u.check_password("Strong!123") is True

def test_user_password_hashing_wrong_password_false():
    from app.models import User
    u = User(email="u2@example.com")
    u.set_password("Strong!123")
    assert u.check_password("Wrong!123") is False

def test_user_password_hash_is_not_plaintext_and_is_salted():
    from app.models import User
    p = "SamePass!123"
    u1 = User(email="a@example.com"); u1.set_password(p)
    u2 = User(email="b@example.com"); u2.set_password(p)
    h1 = getattr(u1, "password_hash", None) or getattr(u1, "password", None)
    h2 = getattr(u2, "password_hash", None) or getattr(u2, "password", None)
    assert p not in (h1 or "")
    assert p not in (h2 or "")
    assert h1 != h2

# Role enum shape 

def test_role_enum_contains_expected_roles():
    from app.models import RoleEnum
    names = {name.lower() for name in getattr(RoleEnum, "__members__", {}).keys()}
    expected_any_user = {"client", "user"}
    assert len(names) >= 3
    assert "admin" in names
    assert ("trainer" in names) or ("manager" in names)
    assert bool(expected_any_user & names)


def _mk_role(role):
    try:
        from app.models import RoleEnum
        enum_members = getattr(RoleEnum, "__members__", {})
        if isinstance(role, str) and role.upper() in enum_members:
            return enum_members[role.upper()]
    except Exception:
        pass
    if hasattr(role, "value"):
        return role
    return types.SimpleNamespace(value=str(role))

def _stub_user(is_auth, role):
    return types.SimpleNamespace(is_authenticated=is_auth, role=_mk_role(role))


def test_roles_required_allows_matching_role(monkeypatch):
    from app import utils
    monkeypatch.setattr(utils, "current_user", _stub_user(True, "admin"))

    @utils.roles_required("admin", "trainer")
    def protected():
        return "ok"

    assert protected() == "ok"

def test_roles_required_blocks_wrong_role(monkeypatch):
    from app import utils
    monkeypatch.setattr(utils, "current_user", _stub_user(True, "client"))

    @utils.roles_required("admin", "trainer")
    def protected():
        return "ok"

    with pytest.raises(Forbidden):
        protected()

# Form validation

def test_login_form_invalid_email(minimal_app_ctx):
    from app.forms import LoginForm
    form = LoginForm(
        formdata=MultiDict({"email": "not-an-email", "password": "abc"}),
        meta={"csrf": False},
    )
    assert form.validate() is False
    assert any("email" in k.lower() for k in form.errors.keys())

def test_register_form_password_mismatch(minimal_app_ctx):
    from app.forms import RegisterForm
    form = RegisterForm(
        formdata=MultiDict({
            "email": "user@example.com",
            "name": "User",
            "password": "Strong!123",
            "confirm": "Mismatch!123",
        }),
        meta={"csrf": False},
    )
    assert form.validate() is False
    err_keys = {k.lower() for k in form.errors.keys()}
    assert ("confirm" in err_keys) or ("password" in err_keys)
